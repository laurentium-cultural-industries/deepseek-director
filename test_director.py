"""No network, API keys or live jobs needed. Uses an isolated repository and synthetic dsh runs."""
import io, json, os, subprocess, sys, tempfile, unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import director as d
import native
from receipts import read, digest, evidence, inspect_web
from test_telemetry import OPEN, FINAL, EXIT, RESUME

ROUTE_ENV=("DIRECTOR_MODEL","DIRECTOR_MODEL_BASE_URL","DIRECTOR_MODEL_API","DIRECTOR_MODEL_KEY_ENV")
@contextmanager
def deepseek_defaults():
    """No ambient DIRECTOR_MODEL* route: the defaults a plain DeepSeek install sees."""
    with patch.dict(os.environ):
        for name in ROUTE_ENV: os.environ.pop(name,None)
        yield

class Workflow(unittest.TestCase):
    def setUp(self):
        p=patch.dict(os.environ)
        p.start()
        self.addCleanup(p.stop)
        for name in ROUTE_ENV: os.environ.pop(name,None)
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        self.cwd=self.root/"work"
        self.cwd.mkdir()
        def git(*args):
            subprocess.run(["git",*args],cwd=self.cwd,capture_output=True,check=True)
        git("init")
        (self.cwd/"piece").write_text("first")
        git("add","piece")
        git("-c","user.email=local@example.invalid","-c","user.name=Test","commit","-m","initial")
        mdl=self.root/"delegate/bin/mdl"
        cfg=mdl.parent.parent/"config"
        cfg.mkdir(parents=True)
        for mode in ["max","team"]: (cfg/f"dsh-{mode}.patch.yml").touch()
        props=patch.multiple(d,BASE=self.root/"state",RUNS=self.root/"runs",MDL=mdl)
        props.start()
        self.addCleanup(props.stop)
        self.init=["init","cut","--lane","code","--task","repair the selector","--cwd",str(self.cwd),
                   "--require","diff=git diff --check"]
        self.job=d.BASE/"cut"
        self.run=d.RUNS/"cut"
        self.go(*self.init)
        self.accept=["review","cut","accept","--reviewer","Grok","--note","Opened the diff and replayed the selector"]
        self.check=["gate","cut","diff","--","git","diff","--check"]

    def go(self,*args):
        with redirect_stdout(io.StringIO()) as out: d.main(args)
        return json.loads(out.getvalue()) if out.getvalue().strip() else None

    def fake(self):
        r=self.run
        (r/"requests").mkdir(parents=True)
        (r/"responses").mkdir()
        (r/"result.md").write_text("Changed the selector")
        (r/"brief.md").write_bytes((self.job/"brief.md").read_bytes())
        (r/"meta.json").write_text(json.dumps(dict(harness="dsh",session="lead",cwd=str(self.cwd))))
        (r/"events.jsonl").write_text("".join(json.dumps(x)+"\n" for x in [*OPEN,FINAL,EXIT]))
        (r/"status").write_text("done")

    def test_next(self):
        self.assertEqual(self.go("next","cut")["action"],"read_brief")
        self.fake()
        self.assertEqual(self.go("next","cut")["commands"],[self.check])
        self.go(*self.check)
        self.assertEqual(self.go("next","cut")["action"],"open_for_review")
        self.go("review","cut","revise","--reviewer","Grok","--note","Hold the mark")
        self.assertEqual(self.go("next","cut")["action"],"repair")

    def test_same_job(self):
        with self.assertRaises(ValueError): self.go(*self.init)
        with patch.object(d,"mdl") as m:
            self.go("start","cut")
            self.assertEqual(m.call_args.args,("start","dsh","cut","--cwd",str(self.cwd),
                "--brief",self.job/"brief.md","--model","deepseek-flash","--team","--effort","max"))
            self.fake()
            with self.assertRaises(ValueError): self.go("start","cut")
            self.go("resume","cut","repair")
            m.assert_called_with("resume","cut","repair")
            (self.run/"status").write_text("running")
            self.go("steer","cut","hold the point")
            m.assert_called_with("steer","cut","hold the point")
            self.go("steer","cut","hold","--hard")
            m.assert_called_with("steer","--hard","cut","hold")

    def test_drift_and_idle_are_advisory_per_invocation(self):
        self.fake()
        (self.run/"status").write_text("running")
        path=self.run/"events.jsonl"
        def write_events(events):
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
        end=dict(type="status",phase="step_end")
        calls=[e for i in range(10) for e in
               (dict(type="tool_call",tool="read",input={"path":str(i)}),end)]
        write_events([*OPEN,*calls[:-2]])
        self.assertEqual(self.go("next","cut")["action"],"wait")
        write_events([*OPEN,*calls])
        report=self.go("next","cut")
        self.assertEqual(report["action"],"inspect_progress")
        self.assertIn("Ten steps",report["signals"][0])
        write_events([*OPEN,*calls,dict(type="tool_call",tool="apply_patch",input={}),end])
        self.assertEqual(self.go("next","cut")["action"],"wait")
        write_events([*OPEN,*calls,EXIT,*RESUME])
        self.assertEqual(self.go("next","cut")["recent"],[])
        self.assertEqual(self.go("next","cut")["action"],"wait")
        os.utime(path,(1,1))
        self.assertIn("No event",self.go("next","cut")["signals"][0])
        (self.run/"requests/1.json").write_text('{"kind":"approval"}')
        self.assertEqual(self.go("next","cut")["action"],"relay")

    def test_accept_repair_and_learn(self):
        self.fake()
        with self.assertRaises(ValueError): self.go(*self.accept,"--opened")
        self.go("review","cut","revise","--reviewer","Grok","--note","Selector lost focus")
        (self.cwd/"piece").write_text("fixed")
        self.go(*self.check)
        with self.assertRaises(ValueError): self.go(*self.accept)
        self.assertEqual(self.go(*self.accept,"--opened")["decision"],"accept")
        out=self.go("lesson","cut","--cause","Remount","--fix","stable ID","--rule","retain focus",
                    "--counterexample","deleted item")
        self.assertFalse(out["applied"])
        self.assertEqual(read(Path(out["candidate"]))["symptom"],"Selector lost focus")

    def test_bad_gate_and_changed_source(self):
        self.fake()
        with self.assertRaises(ValueError): self.go(*self.check[:-1],"--stat")
        self.go(*self.check)
        (self.cwd/"piece").write_text("late")
        with self.assertRaises(ValueError): self.go(*self.accept,"--opened")

    def test_stale_cycle(self):
        self.fake()
        self.go(*self.check)
        with (self.run/"events.jsonl").open("a") as f:
            for x in [*RESUME,FINAL,EXIT]: print(json.dumps(x),file=f)
        with self.assertRaises(ValueError): self.go(*self.accept,"--opened")

    def test_acceptance_after_later_gate(self):
        self.fake()
        self.go(*self.check)
        self.go(*self.accept,"--opened")
        self.assertEqual(self.go("next","cut")["action"],"review_recorded")
        self.assertTrue(self.go("status","cut")["last_review_holds"])
        latest=self.job/"checks"/"diff"/"9999999999999999999"
        latest.mkdir()
        report=self.go("next","cut")
        self.assertEqual(report["commands"],[self.check])
        self.assertRegex(report["stale_acceptance"],r"^Acceptance \d+\.json no longer holds: .*9999999999999999999")
        status=self.go("status","cut")
        self.assertEqual(status["last_historical_decision"],"accept")
        self.assertFalse(status["last_review_holds"])
        self.assertEqual(status["stale_acceptance"],report["stale_acceptance"])
        old=next(latest.parent.glob("*/receipt.json"))
        rec=read(old)
        (latest/"output.log").write_bytes(old.with_name("output.log").read_bytes())
        (latest/"receipt.json").write_text(json.dumps(dict(rec,code=1)))
        self.assertEqual(self.go("next","cut")["action"],"run_checks")
        (latest/"receipt.json").write_text(json.dumps(dict(rec,at="later")))
        self.assertEqual(self.go("next","cut")["action"],"open_for_review")

    def test_movie_rechecked_after_review(self):
        self.fake()
        j=read(self.job/"job.json")
        j.update(preset="free",cuts=["free"])
        (self.job/"job.json").write_text(json.dumps(j))
        self.go(*self.check)
        clip=self.root/"film.mp4"
        clip.write_bytes(b"first")
        (self.root/"overview.png").write_bytes(b"proof")
        report=self.root/"proof.json"
        report.write_text(json.dumps(dict(ok=True,failures=[],preset="free",source_sha256=digest(clip),
            decoded_frames=2,inspected_at="2026-04-01T00:00:00Z")))
        self.go(*self.accept,"--opened","--film",str(report),str(clip))
        self.assertEqual(self.go("next","cut")["action"],"review_recorded")
        clip.write_bytes(b"replacement")
        self.assertEqual(self.go("next","cut")["action"],"open_for_review")

    def test_session_writer_lock(self):
        self.fake()
        lock=self.job/"start.lock"
        lock.touch()
        with patch.object(d,"mdl") as m:
            with self.assertRaisesRegex(ValueError,"operation in progress"):
                self.go("resume","cut","repair")
            (self.run/"status").write_text("running")
            with self.assertRaisesRegex(ValueError,"operation in progress"):
                self.go("steer","cut","--hard","stop duplicate")
            m.assert_not_called()
            self.go("steer","cut","leave existing render running")
            m.assert_called_once()
            self.assertTrue(lock.exists())

    def test_relay(self):
        self.fake()
        (self.run/"requests/1.json").write_text('{"kind":"approval"}')
        src=self.root/"answer.json"
        src.write_text('{"answer":"no"}')
        j=read(self.job/"job.json")
        j["engine"]="native"
        d.answer(self.job,j,self.run,"1",src)
        with self.assertRaises(ValueError): d.answer(self.job,j,self.run,"1",src)
        self.assertEqual(read(self.run/"responses/1.json"),{"answer":"no"})

    def test_evidence(self):
        report=self.root/"proof.json"
        clip=self.root/"movie.mp4"
        clip.write_bytes(b"test")
        (self.root/"overview.png").touch()
        rec=dict(ok=True,failures=[],cut="wide",source_sha256=digest(clip),decoded_frames=900,
                 preset="demo04",inspected_at="2026-12-14T00:00:00Z",comparison_requested=True,compare=dict(mismatch_frames=0))
        report.write_text(json.dumps(rec))
        j=dict(preset="demo04",cuts=["wide"],repeat=True)
        def check(t="2026-12-01"): return evidence(j,[(report,clip)],dict(started=t+"T00:00:00Z"))
        self.assertIn("wide",check())
        with self.assertRaises(ValueError): check("2026-12-15")
        clip.write_bytes(b"late change")
        with self.assertRaises(ValueError): check()

    def test_web_auth_and_screenshot(self):
        f=self.root/"view.png"
        f.write_bytes(b"synthetic")
        url="https://example.org/"
        matrix=[dict(width=w,theme=c,status=200,auth=False,empty=False,landed=url) for w in
                [390,768,1024,1280,1440,1920] for c in ("light","dark")]
        r=dict(url=url,checks=matrix,captures=[dict(**a,state="initial",file=f.name,sha256=digest(f)) for a in matrix])
        def check(): inspect_web(r,self.root/"web.json",url)
        check()
        matrix[1]["auth"]=True
        with self.assertRaises(ValueError): check()
        matrix[1]["auth"]=False
        f.write_bytes(b"different")
        with self.assertRaises(ValueError): check()

    def test_native_lifecycle_with_local_emulator(self):
        runner=self.root/"offline.py"
        runner.write_text("""import json, sys
from pathlib import Path
p=Path(sys.argv[sys.argv.index('--add-dir')+1])
if (p/'result.md').exists():
    assert sys.argv[sys.argv.index('--session-id')+1]=='stable'
assert sys.stdin.buffer.read()
print(json.dumps({'type':'session','sessionId':'stable'}))
(p/'result.md').write_text('review the current file')
print(json.dumps({'type':'final','sessionId':'stable','reason':{'kind':'completed'}}))
""")
        a=list(self.init)
        a[1]="native-case"
        self.go(*a,"--engine","native")
        env=dict(os.environ,DEEPSEEK_API_KEY="offline-fixture")
        fake=([sys.executable,str(runner)],env)
        with patch.object(native,"runtime",side_effect=lambda home: (fake[0].copy(),fake[1])):
            self.go("start",a[1])
            self.assertTrue(self.go("status",a[1])["eligible"])
            self.go("resume",a[1],"fix the tracking")
            s=self.go("status",a[1])
            self.assertTrue(s["eligible"])
            self.assertEqual(s["cycles"],2)
            self.assertEqual(s["session"],"stable")
        self.assertEqual(self.go("next",a[1])["action"],"run_checks")

    def test_no_key_no_run(self):
        with deepseek_defaults(), patch.dict(os.environ,DIRECTOR_DSH_AUTH="environment"), patch.object(native,"runtime",return_value=([],{})):
            with self.assertRaises(ValueError): native.invoke(self.root,{},self.run)
            self.assertFalse(self.run.exists())

    def test_account_auth_is_explicit_and_never_embeds_credentials(self):
        with deepseek_defaults(), patch.dict(os.environ,DIRECTOR_DSH_AUTH="account"), patch.object(Path,"home",return_value=self.root):
            with self.assertRaises(ValueError):native.config()
            path=self.root/".dsh"/".credentials.yaml"
            path.parent.mkdir()
            path.write_text("credential-sentinel")
            data=native.config()
            self.assertNotIn("credential-sentinel",data)
            self.assertIn(json.dumps(str(path)),data)
            self.assertIn("provider: deepseek-account",data)
            self.assertIn("- id: authorization\n  disabled: false",data)
        with deepseek_defaults(), patch.dict(os.environ,DIRECTOR_DSH_AUTH="unknown"):
            with self.assertRaises(ValueError):native.config()
        with deepseek_defaults(), patch.dict(os.environ,DIRECTOR_DSH_AUTH="environment"):
            self.assertNotIn(".credentials.yaml",native.config())

    def test_gateway_route_omits_effort_and_defaults_are_isolated(self):
        gateway=dict(DIRECTOR_MODEL="gateway:deepseek-chat",DIRECTOR_MODEL_BASE_URL="http://127.0.0.1:8917/v1",DIRECTOR_MODEL_API="openai-completions")
        with patch.dict(os.environ,gateway), patch.object(Path,"home",return_value=self.root):
            for focused in (False,True):
                text=native.config(focused=focused)
                self.assertIn("provider: director-gateway",text)
                self.assertIn('model: "deepseek-chat"',text)
                default=text.split("- id: agent-default-model")[1].split("- id: ")[0]
                self.assertNotIn("reasoningEffort",default)
                self.assertIn("reasoningEffort: "+("high" if focused else "max"),text.split("- id: llm-deepseek")[1].split("- id: ")[0])
            self.assertEqual(native.route()["provider"],"director-gateway")
            with patch.dict(os.environ,DIRECTOR_DSH_AUTH="account"):
                self.assertIn("provider: director-gateway",native.config())
        self.assertIsNone(native.route())
        self.assertIn("provider: deepseek-official",native.config())

    def test_stdio(self):
        messages=[dict(id=1,method="initialize",params={"protocolVersion":"2025-06-18"}),
                  dict(method="notifications/initialized"),dict(id=2,method="tools/list"),
                  dict(id=3,method="tools/call",params=dict(name="project_target",arguments=dict(project="verstak-studio"))),
                  dict(id=4,method="tools/call",params=dict(name="shell",arguments={})) ]
        lines="".join(json.dumps({"jsonrpc":"2.0",**m})+"\n" for m in messages)
        r=subprocess.run([sys.executable,"-B",str(d.HERE/"bridge.py")],input=lines,capture_output=True,text=True,check=True)
        data=[json.loads(x)["result"] for x in r.stdout.splitlines()]
        self.assertEqual(len(data),4)
        self.assertTrue({"foundry_search","studio_read","studio_search","eve_parts","lesson_recall"} <= {x["name"] for x in data[1]["tools"]})
        self.assertIn("studio-teal",data[2]["content"][0]["text"])
        self.assertTrue(data[3]["isError"])

if __name__=="__main__": unittest.main()
