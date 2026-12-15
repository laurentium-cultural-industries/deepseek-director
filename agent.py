"""Director worker port. Local CLI and newline-delimited MCP stdio share one dispatcher."""
import argparse, contextlib, hashlib, io, json, os, re, subprocess, sys, tempfile
from pathlib import Path
import director, focus, handoff, steering
from receipts import need, read, write, digest

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("DIRECTOR_AGENT_ROOT", Path.home()/"Director-work")).resolve()
SCHEMA = "director.job/1"
SLUG = "^[a-z][a-z0-9-]{0,47}$"
FILE = "^[A-Za-z][A-Za-z0-9_-]{0,60}[.](js|mjs|cjs|py|html|json|svg)$"
RESERVED = re.compile(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])$", re.I)
MAX = 524288
def string(n, pattern=None):
    return dict(type="string",minLength=1,maxLength=n,**({"pattern":pattern} if pattern else {}))
ID = {"id":string(48, SLUG)}
JOB = dict(**ID,worker=ID["id"],lane={"type":"string","enum":["code","motion"]},target=string(66,FILE),task=string(6000))
ACTIONS = {
 "director_start":("Start or recover a scoped job. Use this agent as worker. No model is called.",JOB,{"schema":{"type":"string","enum":[SCHEMA]}}),
 "director_next":("Read current action, cycle, edit token and correction. Optional includeBrief returns the assignment.",ID,{"includeBrief":{"type":"boolean"}}),
 "director_deliver":("Deliver a local edit, or supply source for the assigned file. Use the latest token. A supervisor decides acceptance.",dict(**ID,worker=ID["id"],token=string(64,"^[a-f0-9]{64}$"),note=string(1024)),{"source":string(MAX)}),
 "director_check":("Run the fixed static file check and record its receipt on a delivery. No submitted code runs.",ID,{}),
}
def tool_list():
    return [dict(name=k,description=d,inputSchema=dict(type="object",properties={**r,**o},required=list(r),additionalProperties=False),
                 annotations=dict(readOnlyHint=k=="director_next",destructiveHint=False,openWorldHint=False))
            for k,(d,r,o) in ACTIONS.items()]

def validate(name,a):
    need(name in ACTIONS and isinstance(a,dict),"Unknown tool or malformed arguments")
    _,req,opt = ACTIONS[name]
    need(req.keys()<=a.keys()<= (req.keys()|opt.keys()),"Missing or extra fields")
    for k,v in a.items():
        spec=(req|opt)[k]
        if spec["type"]=="boolean":
            need(type(v) is bool,"Expected boolean")
            continue
        need(isinstance(v,str) and v.strip() and "\0" not in v and len(v.encode())<=spec.get("maxLength",64),"Invalid or oversized "+k)
        if "pattern" in spec: need(re.fullmatch(spec["pattern"],v),"Invalid "+k)
        if "enum" in spec: need(v in spec["enum"],"Unknown "+k)
        if k in ("id","worker","target"): need(not RESERVED.fullmatch(v.split(".")[0]),"Reserved name")

def invoke(*args):
    out=io.StringIO()
    with contextlib.redirect_stdout(out):
        director.main(list(args))
    return json.loads(out.getvalue())

def gate_args(filename):
    return [sys.executable,"-I","-B",str(HERE/"source_check.py"),filename]

def valid_structure_gate(gates,filename):
    expected=gate_args(filename)
    if not isinstance(gates,dict) or list(gates.keys())!=["structure"]: return False
    cmd=gates["structure"]
    if cmd==expected: return True
    if not (isinstance(cmd,list) and len(cmd)==5 and Path(cmd[0]).resolve()==Path(expected[0]).resolve()
            and cmd[1:3]==["-I","-B"] and cmd[4]==filename):
        return False
    sc=Path(cmd[3])
    return sc.name=="source_check.py" and sc.is_file() and not sc.is_symlink() and digest(sc)==digest(HERE/"source_check.py")

def new(a,folder,cwd):
    need(not cwd.exists() and not cwd.is_symlink(),"Workspace exists. Choose a new ID.")
    cwd.mkdir(parents=True)
    for command in (["init","-q"],["-c","user.name=Director","-c","user.email=director@localhost","-c","commit.gpgsign=false","commit","--no-verify","--allow-empty","-qm","Empty Director job"]):
        subprocess.run(["git",*command],cwd=cwd,check=True,capture_output=True,timeout=20)
    invoke("init",a["id"],"--engine","handoff","--worker",a["worker"],"--lane",a["lane"],"--focus",a["target"],
          "--task="+a["task"],"--cwd",str(cwd),"--require","structure="+json.dumps(gate_args(a["target"])))
    write(folder/"packet.json",a)
    invoke("start",a["id"])

def load(folder,cwd):
    need(folder.resolve()==folder and cwd.resolve()==cwd and (cwd/".git").is_dir() and
         (cwd/".git").resolve()==cwd/".git","Managed workspace required")
    p=read(folder/"packet.json")
    validate("director_start",p)
    j=read(folder/"job.json")
    need(p["id"]==folder.name==j["id"] and j["cwd"]==str(cwd) and j["engine"]=="handoff" and j["focus"]==p["target"]
         and valid_structure_gate(j.get("gates"),p["target"]) and all(p[k]==j[k] for k in ("lane","task","worker")),
         "Packet or gate changed")
    path=focus.target(cwd,p["target"])
    need(not path.exists() or path.stat().st_size<=MAX,"Target over 512 KiB")
    return p,path

def state(folder,p,path,brief=False):
    key=p["id"]
    run=folder/"handoff"
    s=handoff.summary(run)
    steer=(run/"STEER.md").read_text(encoding="utf8")
    sha=focus.checksum(path)
    token=hashlib.sha256(json.dumps([s["session"],s["cycles"],steer,sha]).encode()).hexdigest()
    action="edit" if s["state"]=="running" else invoke("next",key)["action"]
    r=dict(id=key,worker=p["worker"],action=action,cycle=s["cycles"],target=str(path),sha256=sha)
    if action=="edit":
        r.update(token=token,correction="" if steer.strip()=="# Supervisor" else steer)
    if brief:
        r["brief"]=(folder/"brief.md").read_text(encoding="utf8")
        j=read(folder/"job.json")
        if j.get("refs"): r["refs"]=j["refs"]
    return r

def call(name,a):
    validate(name,a)
    key=a["id"]
    folder=director.BASE/key
    cwd=ROOT/key
    start=name=="director_start"
    packet=dict(a,schema=SCHEMA)
    if start and not folder.exists(): new(packet,folder,cwd)
    p,path=load(folder,cwd)
    if start: need(p==packet,"ID already has a different assignment")
    if start or name=="director_next":
        return state(folder,p,path,start or a.get("includeBrief",False))
    if name=="director_check":
        current=state(folder,p,path)
        need(current["action"] in ("run_checks","open_for_review"),"No pending submission")
        if current["action"]=="run_checks":
            gates=read(folder/"job.json")["gates"]
            need(valid_structure_gate(gates,p["target"]),"Packet or gate changed")
            invoke("gate",key,"structure","--",*gates["structure"])
        return state(folder,p,path)
    need(a["worker"]==p["worker"],"Wrong worker")
    steering.pack(a["note"])
    # Serialise submit against resume, stop, steer and other submissions.
    with contextlib.ExitStack() as locks:
        for filename in ("start.lock","steer.lock"):
            lock=folder/filename
            lock.touch(exist_ok=False)
            locks.callback(lock.unlink,missing_ok=True)
        old=state(folder,p,path)
        need(old["action"]=="edit" and old["token"]==a["token"],"Stale token. Read director_next.")
        if "source" in a:
            data=a["source"].encode()
            need(hashlib.sha256(data).hexdigest()!=old["sha256"],"Source unchanged")
            with tempfile.NamedTemporaryFile(dir=cwd,delete=False) as staged:
                tmp=Path(staged.name)
                locks.callback(tmp.unlink,missing_ok=True)
                staged.write(data)
            need(focus.checksum(focus.target(cwd,path.name))==old["sha256"],"Target moved")
            os.replace(tmp,path)
        return handoff.finish(folder/"handoff",read(folder/"job.json"),p["worker"],a["note"])

def rpc(q):
    rid=q.get("id") if isinstance(q,dict) else None
    def error(code,message): return dict(jsonrpc="2.0",id=rid,error=dict(code=code,message=message))
    if not isinstance(q,dict) or q.get("jsonrpc")!="2.0" or not isinstance(q.get("method"),str):
        return error(-32600,"Invalid request")
    if "id" not in q: return
    m=q["method"]; params=q.get("params",{})
    if not isinstance(params,dict): return error(-32602,"Expected object")
    versions=["2026-07-28","2025-11-25","2025-06-18","2025-03-26","2024-11-05"]
    info=dict(serverInfo=dict(name="director-local",version="3.3.0"),capabilities={"tools":{}})
    if m=="server/discover": result=dict(**info,supportedVersions=versions)
    elif m=="initialize":
        version=params.get("protocolVersion")
        result=dict(**info,protocolVersion=version if version in versions else versions[0])
    elif m=="ping": result={}
    elif m=="tools/list": result={"tools":tool_list()}
    elif m=="tools/call":
        try:
            val=call(params.get("name"),params.get("arguments",{}))
            result=dict(content=[dict(type="text",text=json.dumps(val,ensure_ascii=False))])
        except Exception as e:
            result=dict(isError=True,content=[dict(type="text",text=str(e)[:400])])
    else: return error(-32601,"Unknown method")
    return dict(jsonrpc="2.0",id=rid,result=result)

def serve():
    stream=sys.stdin.buffer
    while True:
        line=stream.readline(4194305)
        if not line: break
        try:
            if len(line)>4194304:
                while line and not line.endswith(b"\n"): line=stream.readline(4194305)
                raise ValueError("Message too large")
            reply=rpc(json.loads(line))
        except (ValueError,RecursionError):
            reply=dict(jsonrpc="2.0",id=None,error=dict(code=-32700,message="Invalid JSON or packet over 4 MiB"))
        if reply is not None: print(json.dumps(reply),flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="op",required=True)
    sub.add_parser("serve")
    sub.add_parser("config")
    sub.add_parser("codex").add_argument("--check",action="store_true")
    ap_setup=sub.add_parser("agy-setup")
    ap_setup.add_argument("--name",default="director")
    ap_setup.add_argument("--state",type=Path,default=director.BASE)
    ap_setup.add_argument("--root",type=Path,default=ROOT)
    ap_setup.add_argument("--dry-run",action="store_true")
    ap_tear=sub.add_parser("agy-teardown")
    ap_tear.add_argument("--name",default="director")
    ap_tear.add_argument("--dry-run",action="store_true")
    sub.add_parser("start").add_argument("packet",type=Path)
    sub.add_parser("call").add_argument("tool",choices=ACTIONS)
    a=parser.parse_args()
    if a.op=="serve": return serve()
    if a.op=="agy-setup":
        state=str(a.state.resolve()); root=str(a.root.resolve())
        cmd=["agy","mcp","add","--env",f"DIRECTOR_STATE={state}","--env",f"DIRECTOR_AGENT_ROOT={root}",
             a.name,"--",sys.executable,"-B",str(HERE/"agent.py"),"serve"]
        if not a.dry_run: subprocess.run(cmd,check=True)
        print(json.dumps({"ok":True,"action":"agy-setup","name":a.name,"state":state,"root":root,"command":cmd,"dry_run":a.dry_run},indent=2))
        return 0
    if a.op=="agy-teardown":
        cmd=["agy","mcp","remove",a.name]
        if not a.dry_run: subprocess.run(cmd,check=True)
        print(json.dumps({"ok":True,"action":"agy-teardown","name":a.name,"command":cmd,"dry_run":a.dry_run},indent=2))
        return 0
    if a.op in ("config","codex"):
        val={"mcpServers":{"director":{"command":sys.executable,"args":["-B",str(HERE/"agent.py"),"serve"],
             "env":{"DIRECTOR_STATE":str(director.BASE),"DIRECTOR_AGENT_ROOT":str(ROOT)}}}}
        if a.op=="codex":
            from codex_worker import executable
            settings=val["mcpServers"]["director"]
            # Per-invocation config. No writes to the user's other Codex profiles.
            argv=executable()
            for key in ("command","args"):
                argv.extend(["-c","mcp_servers.director_local."+key+"="+json.dumps(settings[key],ensure_ascii=False)])
            for key,v in settings["env"].items():
                argv.extend(["-c","mcp_servers.director_local.env."+key+"="+json.dumps(v,ensure_ascii=False)])
            if a.check:
                result=json.loads(subprocess.check_output(argv+["mcp","get","director_local","--json"],timeout=30))
                need(result["enabled"] and result["transport"]["args"]==settings["args"] and
                     result["transport"]["command"]==sys.executable, "Codex settings mismatch")
                val={"configured_for_launcher":True,"server":"director_local"}
            else:
                ROOT.mkdir(parents=True,exist_ok=True)
                sys.exit(subprocess.call(argv,cwd=ROOT))
    elif a.op=="start": val=call("director_start",read(a.packet))
    else: val=call(a.tool,json.loads(sys.stdin.buffer.read(4194304)))
    print(json.dumps(val,indent=2))
if __name__=="__main__":
    try: main()
    except Exception as exc: sys.exit(str(exc)[:500])
