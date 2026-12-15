"""DeepSeek Director. One new brief or one existing session, through to a signed review."""
import argparse, json, os, re, shlex, shutil, subprocess, sys, time
from pathlib import Path
import native
import catalog
from direction import HERE, LANES, PROJECTS, brief, foundry
from library_index import search
from receipts import boundary, digest, gate, need, norm, read, sign, stamp, write
from receipts import checked_gate, check_review, require_repair
from telemetry import summary
import workspace_inputs

BASE = Path(os.getenv("DIRECTOR_STATE",HERE/".state")).resolve()
LESSON_BASE = None  # Only the isolated Eve handoff sets a parent vault.
MDL = Path(os.getenv("LCI_MDL","/workspace/model-delegate/bin/mdl")).resolve()
RUNS = Path(os.getenv("LCI_RUNS","/workspace/model-delegate/runs")).resolve()

def ident(key):
    need(re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]{0,79}",key),"Unsafe or empty job / gate ID")
    return key

def emit(x):
    print(json.dumps(x,ensure_ascii=True,indent=2))

def mdl(*args):
    need(MDL.is_file(),"Run on the mdl host or select native for a new job")
    subprocess.run([str(MDL),*map(str,args)],check=True)

def run_dir(folder,j):
    return RUNS/j["id"] if j["engine"]=="mdl" else folder/j["engine"]

def init(a,folder):
    need(not folder.exists(),"ID already prepared. Use status, steer or resume.")
    root=None if a.focus else foundry(a.foundry)
    target=a.url or (PROJECTS[a.project]["alias"] if a.project else None)
    preset=LANES[a.lane][0]
    if preset=="web":
        need(target,"Supply --project or --url for the actual page")
        norm(target)
    gates={}
    for v in a.require:
        name,_,cmd=v.partition("=")
        ident(name)
        need(name not in gates,"Duplicate gate")
        argv=json.loads(cmd) if cmd.lstrip().startswith("[") else shlex.split(cmd)
        need(isinstance(argv,list) and argv and all(isinstance(x,str) and x.strip() for x in argv),
             'Use NAME=["tool","argument"]')
        gates[name]=argv
    cuts=({"web":[],"diff":[],"one-turn":["wide","tall","square"],"free":["free"]}).get(preset,["wide"])
    need(not a.repeat or bool(cuts),"--repeat is for films")
    need(not a.selfmod or (a.lane=="improve" and a.engine=="mdl"),"Self-edit only in a dedicated mdl improve job")
    attached=a.command=="attach"
    engine="mdl" if attached else a.engine
    existing=RUNS/a.job
    if attached:
        meta=read(existing/"meta.json")
        need(meta.get("harness")=="dsh","Only attach a dsh run")
        cwd=Path(meta["cwd"]).resolve(strict=True)
    else:
        need(not existing.exists(),"Job exists. Use attach.")
        cwd=Path(a.cwd).resolve(strict=True)
    need(cwd.is_dir(),"--cwd must be a directory")
    context=a.context.read_text(encoding="utf-8-sig") if a.context else ""
    refs=[]
    seen_refs=set()
    for raw_ref in getattr(a,"refs",[]) or []:
        given=Path(raw_ref)
        need(not given.is_symlink() and given.is_file(),"--refs must point to an ordinary file")
        rp=given.resolve(strict=True)
        if str(rp) not in seen_refs:
            seen_refs.add(str(rp))
            refs.append({"path":str(rp),"sha256":digest(rp),"bytes":rp.stat().st_size})
    j=dict(id=a.job,created=stamp(),lane=a.lane,preset=preset,engine=engine,cwd=str(cwd),attached=attached,
           task=a.task,cause=a.cause,context=context,refs=refs,url=target,cuts=cuts,gates=gates,selfmod=a.selfmod,
           repeat=a.repeat or preset=="demo04",foundry=str(root) if root else None,
           matches=search(root,a.find or a.task,6) if root and (a.find or cuts) else [])
    j["auto_memory"]=not a.no_memory
    if engine=="handoff":
        need(a.worker and a.focus,"A handoff needs --worker NAME and --focus FILE")
        j["worker"]=a.worker
    else:
        need(not a.worker,"--worker only applies to handoffs")
    if a.focus:
        from focus import prepare
        text=prepare(a,j)
        if engine=="handoff":
            text=f"Worker {j['worker']}. Edit only {j['focus']} in {cwd}. Read the current STEER.md before editing. Leave all gates and acceptance to the supervisor.\n\n"+text
        return save_brief(folder,j,text)
    j["studio"]=catalog.resolve(a.lane,a.task+" "+a.cause,a.workflow)
    j["eve"]=a.eve or j["studio"]["eve_default"]
    j["team_plan"]=[
        {"id":"contract","owner":"lead","blockedBy":[],"writeScopes":[]},
        {"id":"visual","owner":j["studio"]["roles"][1],"blockedBy":["contract"],"writeScopes":a.visual_scope or []},
        {"id":"behaviour","owner":j["studio"]["roles"][2],"blockedBy":["contract"],"writeScopes":a.behaviour_scope or []},
        {"id":"integrate","owner":"lead","blockedBy":["visual","behaviour"],"writeScopes":[]},
        {"id":"critique","owner":j["studio"]["roles"][-1],"blockedBy":["integrate"],"writeScopes":[],"readOnly":True}]
    left,right=[row["writeScopes"] for row in j["team_plan"][1:3]]
    for scope in [*left,*right]:
        need(scope.strip("/") and not scope.startswith("/") and ":" not in scope and "\\" not in scope and
             all(s not in (".","..","") for s in scope.rstrip("/").split("/")),"Use relative forward-slash team scopes")
    for x in left:
        for y in right:
            p=x.casefold().rstrip("/")+"/"
            q=y.casefold().rstrip("/")+"/"
            need(not p.startswith(q) and not q.startswith(p),"Builder write scopes overlap")
    text=brief(j)+catalog.instructions(j["studio"])
    text+="\nMap these local labels to actual native task IDs. Fill unspecified scopes before editing. The critic is read-only.\n"+json.dumps(j["team_plan"])+"\n"
    if a.cue:
        j["cue"]=catalog.cue(a.cue)
        text+="\nApproved skill selection and 30 fps playback contract. Load the selected document and preserve the specified order and timing.\n"+json.dumps(j["cue"])+"\n"
    if a.eve:
        text+="\nEve handoff folder — "+str(folder/"eve")+"\nEve template — "+a.eve+". Open the supervisor's assembled eve/project.json and eve/assembly.json if supplied. Use the recorded parts, ordered steps and review gates.\n"
    if root and engine=="mdl":
        text+=f"\nOn-demand catalogue lookup — python3 -B {shlex.quote(str(HERE/'library_index.py'))} --root {shlex.quote(str(root))} QUERY\n"
    if attached: text="# Supervisor supplement only. Existing prompt unchanged.\n\n"+text
    return save_brief(folder,j,text)

def save_brief(folder,j,text):
    import brief_memory
    text+=brief_memory.freeze(j,LESSON_BASE or folder.parent,j["auto_memory"])
    folder.mkdir(parents=True)
    (folder/"brief.md").write_bytes(text.encode())
    j["brief_hash"]=digest(folder/"brief.md")
    write(folder/"job.json",j)
    return dict(job=j["id"],brief=str(folder/"brief.md"),engine=j["engine"],attached=j["attached"],
                matches=[x["id"] for x in j["matches"]],gates=j["gates"],
                memory_bytes=j["memory"]["bytes"],lesson_count=len(j["memory"]["lessons"]))

def cmd_start(folder,j,run):
    need(not j["attached"] and not run.exists(),"Existing job. Use steer or resume.")
    need(digest(folder/"brief.md")==j["brief_hash"],"Brief changed since preparation")
    if j["engine"]=="handoff":
        import handoff
        return emit(handoff.begin(folder,j,run))
    if j["engine"]=="native":
        return native.invoke(BASE/"native-home",j,run)
    patch=MDL.parent.parent/"config"
    need((patch/"dsh-team.patch.yml").exists() and (patch/"dsh-max.patch.yml").exists(),
         "Missing mdl team or max patch")
    effort="max"
    overlay=patch/"dsh-director-max.patch.yml"
    if overlay.is_file() and overlay.read_text(encoding="utf8").startswith("# DeepSeek Director overlay"):
        effort="director-max"
    args=["start","dsh",j["id"],"--cwd",j["cwd"],"--brief",folder/"brief.md","--model",
          "deepseek-flash","--team","--effort",effort]
    if j["selfmod"]: args.append("--selfmod")
    mdl(*args)
    return 0

def answer(folder,j,run,n,src):
    need(n.isascii() and n.isdigit() and int(n)>0,"Use a positive request number")
    req=read(run/"requests"/(n+".json"))
    dst=run/"responses"/(n+".json")
    payload=read(src)
    need(isinstance(payload,dict) and payload and not dst.exists(),"Response exists or invalid response object")
    if req.get("kind")=="approval":
        need(payload.get("answer") in ("yes","no"),"An approval response requires yes or no")
    lock=folder/("answer-"+n+".lock")
    with lock.open("x"): pass
    try:
        need(not dst.exists(),"Request already answered")
        if j["engine"]=="mdl": mdl("answer",j["id"],n,src.resolve())
        else:
            tmp=lock.with_suffix(".tmp")
            write(tmp,payload)
            os.replace(tmp,dst)
    finally: lock.unlink(missing_ok=True)

def guide(folder,j,run,action,msg,hard=False):
    s=summary(run)
    if action=="resume" or hard:
        need(s["session"] and "Session identity changed." not in s["reasons"],"No consistent session. Inspect metadata.")
    if action=="resume":
        need(s["state"] not in ("running","queued"),"Job live. Use steer, or reconcile a stale PID first.")
    else: need(s["state"]=="running","Job inactive. Use resume.")
    if j["engine"]=="mdl":
        mdl(action,*(["--hard"] if hard else []),j["id"],msg)
    elif action=="resume" and j["engine"]=="handoff":
        import handoff
        return emit(handoff.begin(folder,j,run,msg))
    elif action=="resume": return native.invoke(BASE/"native-home",j,run,msg,s["session"])
    else:
        need(not hard,"Native job runs in foreground. Interrupt that process and resume by ID.")
        from steering import replace
        emit(replace(run,msg))
    return 0

INVALID=(OSError,ValueError,KeyError,TypeError,AttributeError)

def stale_acceptance(folder,j,path,current):
    """Return why the latest acceptance no longer holds, or None while it still does."""
    try:
        check_review(folder,j,read(path),current)
    except INVALID as exc:
        return f"Acceptance {path.name} no longer holds: {exc}. Review the current output again."
    return None

def dispatch(folder,j,run,*,snapshot=None,stall_seconds=300):
    """One screen for a supervising bot. Inspection only. Never spend, approve or launch."""
    job=j["id"]
    if not run.exists():
        return {"action":"read_brief","path":str(folder/"brief.md"),"launch":"start "+job}
    s=snapshot if snapshot is not None else summary(run)
    choice={"job":job,"state":s["state"],"cycle":s["cycles"],"usage":s["usage"],
            "recent":s["recent_tools"],"context":s["context"]}
    if s["pending"]:
        return dict(choice,action="relay",ids=s["pending"],path=str(run/"requests"),
                    instruction="Resolve each ID once. Reuse an existing connector receipt before retrying.")
    if s["state"] in ("running","queued"):
        signals=[]
        if s["context"]["warning"]:
            from telemetry import CONTEXT_WARNING
            signals.append(CONTEXT_WARNING)
        if s["repeats"]>=3: signals.append("Repeated tool arguments")
        if s["inspection_steps"]>=10: signals.append("Ten steps of reading, bookkeeping or no tool calls")
        if s["state"]=="running":
            try:
                age=max(0,int(time.time()-(run/"events.jsonl").stat().st_mtime))
                if age>=stall_seconds: signals.append(f"No event for {age} seconds")
            except OSError:
                signals.append("Cannot inspect the event log")
        if signals:
            return dict(choice,action="inspect_progress",signals=signals,
                        instruction="Check the target diff, active renders and requests. If stalled, steer this session to the exact file and next edit.")
        return dict(choice,action="wait",instruction="Keep the existing watcher armed. Check render progress before intervening.")
    if not s["eligible"]:
        return dict(choice,action="investigate",reasons=s["reasons"],can_resume=bool(s["session"]))
    docs=sorted((folder/"reviews").glob("*.json"))
    last=read(docs[-1]) if docs else {}
    if last.get("decision")=="revise" and last.get("cycle")==s["cycles"]:
        return dict(choice,action="repair",instruction=last["note"],route="resume "+job)
    if j.get("focus"):
        from focus import changed
        try: changed(j)
        except (ValueError,OSError) as exc:
            return dict(choice,action="investigate",reasons=[str(exc)],can_resume=bool(s["session"]))
    current=boundary(j,run)
    if last.get("decision")=="accept":
        stale=stale_acceptance(folder,j,docs[-1],current)
        if not stale:
            return dict(choice,action="review_recorded",receipt=str(docs[-1]),
                        instruction="Historical acceptance. Recheck the artifact before external use.")
        choice["stale_acceptance"]=stale
    outstanding=[]
    for name,argv in j["gates"].items():
        try:
            checked_gate(folder,name,argv,current)
        except INVALID:
            outstanding.append(["gate",job,name,"--",*argv])
    return dict(choice,action="run_checks" if outstanding else "open_for_review",
                commands=outstanding,preset=j["preset"],target=j.get("url") or j["cuts"],
                report=str(run/"result.md"),instruction="Open the real output before accepting.")

def parser():
    app=argparse.ArgumentParser(description=__doc__)
    sub=app.add_subparsers(dest="command",required=True)
    sub.add_parser("projects")
    doctor=sub.add_parser("doctor")
    doctor.add_argument("--native",action="store_true")
    doctor.add_argument("--foundry")
    sub.add_parser("inspect").add_argument("run",type=Path)
    w=sub.add_parser("watch")
    w.add_argument("jobs",nargs="+",type=ident)
    w.add_argument("--stall",type=int,default=5,help="Idle threshold in minutes")
    w.add_argument("--timeout",type=int,help="Native wait in seconds, default 900. Zero samples once.")
    for verb in ("init","attach","start","status","next","memory","steer","resume","stop","answer","diff","gate","review","lesson","deliver"):
        p=sub.add_parser(verb)
        p.add_argument("job",type=ident)
        if verb in ("init","attach"):
            if verb=="init": p.add_argument("--cwd",required=True)
            p.add_argument("--no-memory",action="store_true",help="Omit automatic lesson recall when preparing the brief")
            p.add_argument("--focus",metavar="FILE",help="Native lead writes a single project-root file. Supervisor runs the checks.")
            p.add_argument("--engine",choices=["mdl","native","handoff"],default="mdl")
            p.add_argument("--worker",type=ident,help="Named external worker for a single-file handoff")
            p.add_argument("--lane",choices=LANES,required=True)
            p.add_argument("--task",required=True)
            p.add_argument("--workflow",choices=["auto","code","interface","film","dual","reverse","fframes","remotion","hyperframes"],default="auto")
            p.add_argument("--eve",type=ident,help="Use a template ID from node eve.mjs templates")
            p.add_argument("--visual-scope",action="append")
            p.add_argument("--behaviour-scope",action="append")
            p.add_argument("--cue",type=Path,help="Saved UI SDK cue, validated against the installed skill")
            p.add_argument("--context",type=Path)
            p.add_argument("--refs",action="append",type=Path,default=[],help="Attach read-only reference pack path to brief and packet metadata")
            p.add_argument("--cause",default="")
            p.add_argument("--find")
            p.add_argument("--foundry")
            g=p.add_mutually_exclusive_group()
            g.add_argument("--project",choices=PROJECTS)
            g.add_argument("--url")
            p.add_argument("--require",action="append",required=True,help='name=["program","arg"]')
            p.add_argument("--repeat",action="store_true")
            p.add_argument("--selfmod",action="store_true")
        if verb in ("steer","resume"):
            p.add_argument("message", nargs="*")
            p.add_argument("--file",type=Path,help="Attach a longer correction note by file path (bypasses inline 1024-byte cap)")
            p.add_argument("--notes",nargs=2,metavar=("NOTES_JSON","MOVIE"),type=Path,
                           help="Use reviewed frame notes bound to this exact film")
            if verb=="steer": p.add_argument("--hard",action="store_true")
        if verb=="deliver":
            p.add_argument("--worker",type=ident,required=True)
            p.add_argument("--note",required=True)
        if verb=="answer":
            p.add_argument("number")
            p.add_argument("file",type=Path)
        if verb=="gate":
            p.add_argument("name",type=ident)
            p.add_argument("argv",nargs=argparse.REMAINDER)
        if verb=="review":
            p.add_argument("decision",choices=["revise","accept"])
            p.add_argument("--reviewer",required=True)
            p.add_argument("--note",required=True)
            p.add_argument("--opened",action="store_true")
            p.add_argument("--web",type=Path)
            p.add_argument("--film",type=Path,nargs=2,action="append",metavar=("REPORT","MOVIE"))
        if verb=="lesson":
            for k in ("cause","fix","rule","counterexample"): p.add_argument("--"+k,required=True)
    return app

def signins():
    """Which account sign-ins this machine holds. Presence only; no credential is read."""
    out={"dsh_account":(Path.home()/".dsh"/".credentials.yaml").is_file(),
         "codex":False,"chatgpt":False,"claude_cli":bool(shutil.which("claude"))}
    codex=shutil.which("codex")
    if codex:
        try:
            r=subprocess.run([codex,"login","status"],capture_output=True,text=True,timeout=10)
            text=(r.stdout or "")+(r.stderr or "")
            out["codex"]="Logged in" in text
            out["chatgpt"]="ChatGPT" in text
        except (OSError,subprocess.SubprocessError):
            pass
    return out

def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv)
    if len(argv)>2 and argv[0] in ("steer","resume"):
        # argparse cannot intermix these optionals with the message positional;
        # hoist the known optionals after the message words so both orders parse.
        flags,words,i=[],[],2
        while i<len(argv):
            t=argv[i]
            if t=="--hard": flags.append(t); i+=1
            elif t=="--file": flags.extend(argv[i:i+2]); i+=2
            elif t=="--notes": flags.extend(argv[i:i+3]); i+=3
            else: words.append(t); i+=1
        argv=[*argv[:2],*words,*flags]
    a=parser().parse_args(argv)
    c=a.command
    if c in ("resume","steer") and isinstance(getattr(a,"message",None),list):
        a.message=" ".join(a.message) or None
    if c=="projects": return emit(PROJECTS)
    if c=="doctor":
        root=foundry(a.foundry)
        info={"state":str(BASE),"mdl":MDL.is_file(),"foundry":str(root) if root else None,
              "tools":{x:bool(shutil.which(x)) for x in ("node","git","ffmpeg","ffprobe")},
              "signins":signins(),
              "inputs":workspace_inputs.summary()}
        if a.native: info["native"]=native.validate(BASE,root)
        return emit(info)
    if c=="inspect": return emit(summary(a.run))
    if c=="watch":
        need(a.stall>0,"Positive stall interval required")
        jobs={key:read(BASE/key/"job.json") for key in a.jobs}
        need(all(key==j["id"] for key,j in jobs.items()),"Job identity mismatch")
        backends={j["engine"] for j in jobs.values()}
        if backends=={"mdl"}:
            need(a.timeout is None,"--timeout applies only to native jobs")
            return mdl("watch","--stall",a.stall,*a.jobs)
        need(backends<={"native","handoff"},"Watch native and mdl jobs in separate terminals")
        from native_watch import watch
        return emit(watch(BASE,jobs,dispatch,a.stall*60,a.timeout))
    folder=BASE/a.job
    if c in ("init","attach"): return emit(init(a,folder))
    j=read(folder/"job.json")
    need(a.job==j["id"],"Job identity mismatch")
    run=run_dir(folder,j)
    if c=="memory":
        from brief_memory import describe
        return emit(describe(folder,j))
    if c in ("resume","steer"):
        has_input=bool(a.message is not None or a.file is not None)
        need(has_input != (a.notes is not None),"Supply one correction, --file PATH, or --notes NOTES_JSON MOVIE")
        if a.notes:
            from screening import import_notes
            a.message=import_notes(*a.notes)
        elif a.file:
            need(run.is_dir(),"Job has not started")
            from steering import build_file_pointer
            a._file_info=build_file_pointer(run,a.file,a.message)
            a.message=a._file_info["message"]
        need(a.message.strip(),"Empty correction")
    if c in ("start","resume","deliver") or (c=="steer" and a.hard) or (c=="stop" and j["engine"]=="handoff"):
        lock=folder/"start.lock"
        try:
            write(lock,dict(pid=os.getpid(),action=c,at=stamp()))
        except FileExistsError as exc:
            raise ValueError("Session operation in progress. Check status and start.lock before retrying.") from exc
        try:
            if c=="start": return cmd_start(folder,j,run)
            need(run.is_dir(),"Job has not started")
            if c in ("deliver","stop"):
                import handoff
                need(j["engine"]=="handoff","Delivery is only for handoff jobs")
                return emit(handoff.finish(run,j,a.worker,a.note) if c=="deliver" else handoff.stop(run))
            need(a.message.strip(),"Empty steer")
            return guide(folder,j,run,c,a.message,c=="steer")
        finally: lock.unlink(missing_ok=True)
    if c=="next": return emit(dispatch(folder,j,run))
    if c=="status":
        if not run.exists(): return emit({"state":"prepared","brief":str(folder/"brief.md")})
        s=summary(run)
        reviews=sorted((folder/"reviews").glob("*.json"))
        if reviews:
            latest=read(reviews[-1])
            s["last_historical_decision"]=latest["decision"]
            s["review_file"]=str(reviews[-1])
            if latest["decision"]=="accept":
                try: stale=stale_acceptance(folder,j,reviews[-1],boundary(j,run))
                except INVALID as exc: stale=f"Acceptance {reviews[-1].name} cannot be rechecked: {exc}"
                s["last_review_holds"]=not stale
                if stale: s["stale_acceptance"]=stale
        return emit(s)
    need(run.is_dir(),"Job has not started")
    if c in ("stop","diff"):
        need(j["engine"]=="mdl","Use foreground process controls or Git for native")
        return mdl(c,a.job)
    if c=="answer":
        need(j["engine"]!="handoff","Resolve external dependencies with the worker directly")
        return answer(folder,j,run,a.number,a.file)
    if c=="steer":
        need(a.message.strip(),"Empty steer")
        return guide(folder,j,run,c,a.message,getattr(a,"hard",False))
    if c=="gate":
        args=a.argv[1:] if a.argv[:1]==["--"] else a.argv
        return emit(gate(folder,j,run,a.name,args))
    if c=="review":
        items=([(a.web,None)] if a.web else [])+(a.film or [])
        return emit(sign(folder,j,run,a.reviewer,a.note,items,a.opened,a.decision=="revise"))
    if c=="lesson":
        rows=[(p,read(p)) for p in sorted((folder/"reviews").glob("*.json"))]
        need(rows and rows[-1][1]["decision"]=="accept","Record acceptance after repair first")
        rejects=[(p,x) for p,x in rows if x["decision"]=="revise"]
        need(rejects,"Need a revision and subsequent acceptance")
        require_repair(rejects[-1][1], rows[-1][1])
        check_review(folder,j,rows[-1][1],boundary(j,run))
        now=stamp()
        lesson=dict(id=f"director-{a.job}-{time.time_ns()}",date=now[:10],project=j["lane"],
            symptom=rejects[-1][1]["note"],cause=a.cause,fix=a.fix,rule=a.rule,
            evidence=[digest(rejects[-1][0]),digest(rows[-1][0])],confidence="candidate",
            counterexample=a.counterexample)
        path=folder/(lesson["id"]+".json")
        write(path,lesson)
        return emit({"candidate":str(path),"applied":False})

if __name__=="__main__":
    try: sys.exit(main())
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as err:
        print(f"Director stopped: {err}",file=sys.stderr)
        sys.exit(2)
