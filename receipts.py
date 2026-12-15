"""Independent supervisor receipts. No commands from worker messages or evidence."""
import contextlib, hashlib, json, os, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from telemetry import summary

def need(ok,msg):
    if not ok: raise ValueError(msg)

def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def write(p,obj):
    with p.open("x",encoding="utf8") as f: json.dump(obj,f,indent=2,ensure_ascii=False)

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def stamp():
    return datetime.now(timezone.utc).isoformat()

def fingerprint(cwd):
    """Bind to HEAD plus tracked modifications and new source files, including dirty worktrees."""
    def git(*args):
        return subprocess.check_output(["git","-C",str(cwd),*args],stderr=subprocess.PIPE)
    head=git("rev-parse","HEAD").decode().strip()
    h=hashlib.sha256(head.encode())
    root=Path(os.fsdecode(git("rev-parse","--show-toplevel").strip()))
    gitpaths=subprocess.check_output(["git","-C",str(root),"ls-files","--modified","--others",
                                      "--exclude-standard","-z"])
    staged=subprocess.check_output(["git","-C",str(root),"diff","--cached","--name-only","-z","HEAD"])
    h.update(staged)
    for rel in sorted(set((gitpaths+staged).split(b"\0"))-{b""}):
        p=root/os.fsdecode(rel)
        h.update(rel+b"\0")
        if p.is_symlink(): h.update(os.fsencode(os.readlink(p)))
        elif p.is_file(): h.update(digest(p).encode())
        elif p.is_dir(): raise ValueError("Resolve dirty nested repository before acceptance")
        else: h.update(b"missing")
    return dict(head=head,tree=h.hexdigest())

def boundary(j,run):
    if j.get("focus"):
        from focus import changed
        focus_digest=changed(j)
    r=summary(run)
    need(r["eligible"],"Review blocked. "+" ".join(r["reasons"]))
    need(Path(read(run/"meta.json")["cwd"]).resolve()==Path(j["cwd"]).resolve(),"Job worktree mismatch")
    if j["engine"]=="mdl" and not j.get("attached"):
        need(digest(run/"brief.md")==j["brief_hash"],"Launched brief differs")
    with (run/"events.jsonl").open("rb") as stream:
        started=None
        for line in stream:
            if not line.strip(): continue
            event=json.loads(line)
            if event.get("type") in ("mdl","handoff") and event.get("event") in ("start","resume"): started=event.get("at")
    need(started,"Missing invocation time")
    record=dict(started=started,session=r["session"],cycle=r["cycles"],events=digest(run/"events.jsonl"),
                result=digest(run/"result.md"),**fingerprint(j["cwd"]))
    if r.get("relay_sha256"): record["relay_sha256"]=r["relay_sha256"]
    if j.get("focus") and j.get("bind_focus"):record["focus_sha256"]=focus_digest
    return record

def last_rejection(folder):
    for p in sorted((folder/"reviews").glob("*.json"), reverse=True):
        if read(p)["decision"]=="revise":
            return p
    return None

def _try_lock(f):
    try:
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return True
    except OSError:
        return False

def _claim(root,slots):
    for n in range(slots):
        f=(root/f"slot-{n}.lock").open("a+b")
        f.seek(0)
        if _try_lock(f): return f
        f.close()
    return None

@contextlib.contextmanager
def gate_slot(root):
    """Hold one of DIRECTOR_GATE_SLOTS slots while a gate runs. Unset or 0 leaves gates unlimited.
    The lock belongs to the open file, so a crashed gate frees its slot."""
    raw=os.environ.get("DIRECTOR_GATE_SLOTS","").strip()
    need(raw.isdecimal() or not raw,"DIRECTOR_GATE_SLOTS must be a whole number of concurrent gates, 0 for no limit")
    slots=int(raw or 0)
    if not slots:
        yield
        return
    root.mkdir(parents=True,exist_ok=True)
    f=_claim(root,slots)
    if f is None:
        print(f"waiting for a gate slot ({slots} of {slots} busy)",file=sys.stderr,flush=True)
        while (f:=_claim(root,slots)) is None: time.sleep(0.25)
    with f:
        try: yield
        finally:
            if os.name=="nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def gate(folder,j,run,key,argv):
    need(key in j["gates"] and argv and j["gates"][key]==argv,"Gate differs from the recorded argument list")
    before=boundary(j,run)
    rejected=last_rejection(folder)
    out=folder/"checks"/key
    out.mkdir(parents=True,exist_ok=True)
    item=out/str(time.time_ns())
    item.mkdir()
    with gate_slot(folder.parent/".gate-slots"),(item/"output.log").open("xb") as f:
        proc=subprocess.run(argv,cwd=j["cwd"],stdout=f,stderr=subprocess.STDOUT,shell=False)
    rec=dict(at=stamp(),scope=before,argv=argv,code=proc.returncode,
             sha256=digest(item/"output.log"),stable=before==boundary(j,run))
    if rejected: rec["after_rejection"]=digest(rejected)
    rec["stable"]=rec["stable"] and last_rejection(folder)==rejected
    write(item/"receipt.json",rec)
    need(rec["code"]==0 and rec["stable"],f"Gate failed or worktree moved. See {item}")
    return rec

def norm(url):
    p=urlsplit(url)
    need(p.scheme in ("http","https") and p.hostname and not (p.username or p.password),"Supply an HTTP(S) route without credentials")
    return (p.scheme,p.hostname,p.port,p.path or "/",p.query,p.fragment)

def inspect_web(report,path,url):
    route=report.get("routeSha256")
    if route:
        need(hashlib.sha256(url.encode("utf-8")).hexdigest()==route,"Wrong page")
        need(norm(report["url"])[:3]==norm(url)[:3],"Wrong origin")
    else:
        need(norm(report["url"])==norm(url),"Wrong page")
    widths=(390,768,1024,1280,1440,1920)
    expected={(w,c) for w in widths for c in ("light","dark")}
    checks=report["checks"]
    need({(c["width"],c["theme"]) for c in checks}==expected,"Incomplete web matrix")
    for c in checks:
        need(200<=c["status"]<300 and not c["auth"] and not c["empty"] and
             c.get("routeSha256")==route and norm(c["landed"])==norm(report["url"]),
             "Page unavailable, empty, redirected or behind auth")
    need({(c["width"],c["theme"]) for c in report["captures"] if c["state"]=="initial"}==expected,
         "Missing viewport")
    for c in report["captures"]:
        p=(path.parent/c["file"]).resolve()
        need(p.parent==path.parent.resolve() and digest(p)==c["sha256"],"Missing or changed screenshot")

def evidence(j,items,scope):
    preset=j["preset"]
    required=set(j["cuts"] or ([] if preset=="diff" else ["web"]))
    found={}
    for path,source in items:
        r=read(path)
        ts=r.get("started") if preset=="web" else r.get("inspected_at")
        need(ts and datetime.fromisoformat(ts.replace("Z","+00:00"))>=datetime.fromisoformat(scope["started"].replace("Z","+00:00")),
             "Capture predates latest launch or lacks timestamp. Recheck in a new directory.")
        need(r["ok"] is True and r["failures"]==[],"Technical proof failed")
        if preset=="web":
            inspect_web(r,path,j["url"])
            key="web"
        else:
            key=r.get("cut") or "free"
            need(r["preset"]==preset and source and digest(source)==r["source_sha256"],"Wrong cut or changed film")
            need(r["decoded_frames"]>0 and (path.parent/"overview.png").is_file(),"Incomplete film proof")
            if j.get("repeat"):
                need(r["comparison_requested"] and r["compare"]["mismatch_frames"]==0,"Independent repeat render required")
        need(key in required and key not in found,"Unexpected or duplicate proof")
        found[key]={"report":str(path.resolve()),"sha256":digest(path),"artifact":r.get("source_sha256")}
        if preset!="web":
            found[key].update(movie=str(source.resolve()),overview=digest(path.parent/"overview.png"))
    need(set(found)==required,"Missing proof for "+str(sorted(required-set(found))))
    return found

def checked_gate(folder,name,argv,scope):
    dirs=sorted((folder/"checks"/name).glob("*"))
    need(dirs,"Missing gate "+name)
    latest=dirs[-1]
    receipt=latest/"receipt.json"
    data=receipt.read_bytes()
    g=json.loads(data)
    need(g["argv"]==argv and g["scope"]==scope and g["stable"] is True and g["code"]==0 and
         digest(latest/"output.log")==g["sha256"],"Failed, stale or edited gate "+name)
    rejected=last_rejection(folder)
    if "after_rejection" in g:
        need(rejected and g["after_rejection"]==digest(rejected),"Rerun after revision: "+name)
    elif rejected:
        # Old gates predate explicit rejection binding. Their directory and the
        # review filename are both time.time_ns(), before any command executes.
        need(int(latest.name)>int(rejected.stem),"Rerun after revision: "+name)
    return hashlib.sha256(data).hexdigest()

def check_review(folder,j,review,scope):
    """Re-open the latest gate logs, screenshots and original exports before reuse."""
    need(review["decision"]=="accept" and review["opened"] is True and review["scope"]==scope,
         "Review no longer applies")
    gates={name:checked_gate(folder,name,argv,scope) for name,argv in j["gates"].items()}
    need(gates==review["gates"],"Gate superseded since review")
    items=[]
    for proof in review["proofs"].values():
        report=Path(proof["report"])
        need(digest(report)==proof["sha256"],"Proof changed")
        items.append((report,Path(proof["movie"]) if proof.get("movie") else None))
    need(evidence(j,items,scope)==review["proofs"],"Evidence changed since review")

def rejected_work(j,items):
    """Capture the failed work even if the agent, proof or gates failed."""
    if j.get("focus"):
        from focus import target,checksum
        return {"focus_sha256":checksum(target(j["cwd"],j["focus"]))}
    movies=sorted(digest(source) for _,source in items if source)
    if movies: return {"movies":movies}
    return {"tree":fingerprint(j["cwd"])["tree"]}

def require_repair(rejected,accepted):
    """A retry or an overturned review alone is insufficient to teach a rule."""
    before=rejected.get("rejected_work") or {}
    scope=accepted["scope"]
    if "focus_sha256" in before:
        changed=bool(scope.get("focus_sha256")) and before["focus_sha256"]!=scope["focus_sha256"]
    elif before.get("movies"):
        after={proof["artifact"] for proof in accepted["proofs"].values()}
        changed=bool(after) and not set(before["movies"]).issubset(after)
    else:
        changed=bool(before.get("tree")) and before["tree"]!=scope["tree"]
    need(changed,"Learning needs a changed target, rejected film or worktree after revision")

def sign(folder,j,run,reviewer,note,items,observed,revise=False):
    need(reviewer.strip() and note.strip(),"Name reviewer and describe the observation")
    rec=dict(at=stamp(),reviewer=reviewer,note=note,decision="revise" if revise else "accept")
    rec["cycle"]=summary(run)["cycles"]
    if revise:
        try:
            rec["rejected_work"]=rejected_work(j,items)
        except (OSError,ValueError,subprocess.SubprocessError):
            # A failed deliverable may legitimately have no readable work.
            # Keep the review, but never treat it as a learning baseline.
            rec["rejected_work"]=None
    else:
        need(observed,"Open the final artifact or diff, then attest with --opened")
        scope=boundary(j,run)
        gates={name:checked_gate(folder,name,argv,scope) for name,argv in j["gates"].items()}
        proofs=evidence(j,items,scope)
        need(scope==boundary(j,run),"Changed during review")
        rec.update(scope=scope,proofs=proofs,gates=gates,opened=True)
    d=folder/"reviews"
    d.mkdir(exist_ok=True)
    write(d/(str(time.time_ns())+".json"),rec)
    return rec
