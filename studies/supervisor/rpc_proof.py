"""Live proof of the supervisor port. Starts `agent.py serve --supervisor` over stdio and calls one allowed and one refused action.

python -B studies/supervisor/rpc_proof.py
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
tmp = Path(tempfile.mkdtemp(prefix="director-supervisor-")).resolve()
work = tmp/"work"
work.mkdir()
for argv in (["init","-q"],["-c","user.name=t","-c","user.email=t@t","commit","-q","--allow-empty","-m","init"]):
    subprocess.run(["git",*argv],cwd=work,check=True)
(tmp/"gates.json").write_text(json.dumps({"syntax":[sys.executable,"-B","-c","import ast;ast.parse(open('hello.py').read())"]}))
env = dict(os.environ,DIRECTOR_STATE=str(tmp/"state"),DIRECTOR_ROOTS=str(tmp),DIRECTOR_GATE_FILE=str(tmp/"gates.json"))
job = dict(id="hello",cwd=str(work),lane="code",task="Write hello.py.",worker="astra",focus="hello.py")
calls = [("initialize",{"protocolVersion":"2025-06-18"}),("tools/list",{}),
         ("tools/call",{"name":"director_init","arguments":dict(job,gates="syntax")}),
         ("tools/call",{"name":"director_init","arguments":dict(job,id="rogue",gates="shell")}),
         ("tools/call",{"name":"director_deliver","arguments":{"id":"hello","worker":"astra","token":"0"*64,"note":"x"}})]
lines = "\n".join(json.dumps({"jsonrpc":"2.0","id":i,"method":m,"params":p}) for i,(m,p) in enumerate(calls))
out = subprocess.run([sys.executable,"-B",str(HERE/"agent.py"),"serve","--supervisor"],input=lines,env=env,
                     capture_output=True,text=True,timeout=120,check=True).stdout.splitlines()
hello,listing,allowed,refused,worker = [json.loads(x)["result"] for x in out]
report = dict(server=hello["serverInfo"],tools=[t["name"] for t in listing["tools"]],
              allowed=dict(isError=allowed.get("isError",False),result=json.loads(allowed["content"][0]["text"])),
              refused=dict(isError=refused["isError"],message=refused["content"][0]["text"]),
              worker_tool=dict(isError=worker["isError"],message=worker["content"][0]["text"]))
print(json.dumps(report,indent=2))
assert not report["allowed"]["isError"] and report["refused"]["isError"] and report["worker_tool"]["isError"]
assert not (tmp/"state"/"rogue").exists()
