import io, json, os, tempfile, unittest, subprocess, sys
from pathlib import Path
from unittest.mock import patch
import agent, director, codex_worker as cw

class TestPort(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        for obj,key,v in ((agent,'ROOT',self.root/'jobs'),(director,'BASE',self.root/'state')):
            p=patch.object(obj,key,v)
            p.start();self.addCleanup(p.stop)
        self.job=dict(id="type-study",worker="astra",lane="code",target="letters.json",task="Arrange the wordmark.")
        self.key=dict(id=self.job['id'])
    def submit(self,token,**kwargs):
        return agent.call("director_deliver",dict(**self.key,worker="astra",token=token,note="Adjusted.",**kwargs))
    def test_lifecycle(self):
        a=agent.call("director_start",self.job)
        self.assertEqual(a,agent.call("director_start",dict(self.job,schema="director.job/1")))
        with self.assertRaisesRegex(ValueError,"Nothing delivered for cycle 1. Call director_deliver"):
            agent.call("director_check",self.key)
        with self.assertRaises(ValueError): agent.call("director_start",dict(self.job,task="Other"))
        agent.invoke("steer",self.job["id"],"Reduce the spacing")
        with self.assertRaises(ValueError): self.submit(a["token"],source="[0]")
        t=agent.call("director_next",self.key)
        self.assertNotIn("brief",t)
        self.assertIn("spacing",t["correction"])
        self.submit(t["token"],source="[1]")
        with self.assertRaises(ValueError): self.submit(t["token"],source="[2]")
        self.assertEqual(agent.call("director_check",self.key)["action"],"open_for_review")
        self.assertEqual(agent.call("director_check",self.key)["action"],"open_for_review")
        agent.invoke("review",self.job["id"],"revise","--reviewer","critic","--note","Tighten spacing.")
        agent.invoke("resume",self.job["id"],"Set spacing to zero")
        with self.assertRaises(ValueError): self.submit(t["token"],source="[2]")
        Path(a["target"]).write_text("[0]")
        self.submit(agent.call("director_next",self.key)["token"])
        self.assertEqual(agent.call("director_check",self.key)["cycle"],2)
        agent.invoke("review",self.job["id"],"accept","--reviewer","critic","--note","Inspected the change.","--opened")
        self.assertEqual(agent.call("director_next",self.key)["action"],"review_recorded")
    def test_invalid_packet(self):
        for args in [dict(id="../a"),dict(id="nul"),dict(worker="con"),dict(target="Com2.svg"),dict(target="foo.bat"),
                     dict(task="Я"*3001),dict(task=""),dict(lane="site"),dict(command="exit"),dict(schema="unknown")]:
            with self.assertRaises(ValueError):agent.call("director_start",dict(self.job,**args))
        self.assertFalse(agent.ROOT.exists())
    def test_broken_delivery(self):
        a=agent.call("director_start",self.job)
        self.submit(a["token"],source="{")
        with self.assertRaises(ValueError): agent.call("director_check",self.key)
        self.assertEqual(agent.call("director_next",self.key)["action"],"run_checks")
    def test_foreign_job(self):
        agent.ROOT.mkdir()
        (agent.ROOT/self.job["id"]).mkdir()
        with self.assertRaises(ValueError):agent.call("director_start",self.job)
    def test_static(self):
        import source_check
        for suffix,body in dict(py="raise RuntimeError",js="throw Error()",html="<html><title>x</title><body>x</body></html>",svg='<svg xmlns="http://www.w3.org/2000/svg"/>').items():
            path=self.root/("a."+suffix)
            path.write_text(body)
            source_check.check(path)
    def test_stdio(self):
        lines=[{"jsonrpc":"2.0","id":i,"method":m,"params":p} for i,(m,p) in enumerate([
            ("initialize",{"protocolVersion":"2025-06-18"}),("tools/list",{}),("tools/call",{"name":"director_review"}),
            ("tools/call",{"name":"director_start","arguments":self.job})])]
        result=subprocess.check_output([sys.executable,"-B",str(agent.HERE/"agent.py"),"serve"],input="\n".join(map(json.dumps,lines)),
            env={**os.environ,"DIRECTOR_STATE":str(director.BASE),"DIRECTOR_AGENT_ROOT":str(agent.ROOT)},text=True)
        a,b,c,d=[json.loads(s)["result"] for s in result.splitlines()]
        self.assertEqual(a["protocolVersion"],"2025-06-18")
        self.assertEqual(len(b["tools"]),4)
        self.assertTrue(c["isError"])
        self.assertEqual(json.loads(d["content"][0]["text"])["action"],"edit")

class TestDriver(unittest.TestCase):
    def test_thread(self):
        sid="be692d50-1cfb-4c15-aea7-2d6af674bd65"
        header=dict(type="thread.started",thread_id=sid)
        done=dict(type="turn.completed",usage=dict(input_tokens=421,other="ignore"))
        rows=[header,dict(type="turn.started"),dict(type="item.completed",item=dict(type="agent_message",text="Sent.")),done]
        def stream(seq): return io.BytesIO(("\n".join(map(json.dumps,seq))+"\n").encode())
        def stats():return dict(events=0,bytes=0)
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"thread.json"
            rec=stats()
            self.assertEqual(cw.events(stream(rows),log,{},None,rec),"Sent.")
            self.assertEqual(rec["usage"],{"input_tokens":421})
            prior=json.loads(log.read_text())
            self.assertEqual(cw.events(stream(rows),log,{},prior,stats()),"Sent.")
            for seq in [rows[:-1],rows[:2]+[done],rows+[done],rows[:2]+[dict(type="error")]]:
                with self.assertRaises(ValueError):cw.events(stream(seq),log,{},prior,stats())
            with self.assertRaises(ValueError):cw.events(stream(rows),log,{},dict(thread_id="other"),stats())
    def test_driver(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(director,"BASE",Path(tmp).resolve()/"state"),patch.object(agent,"ROOT",Path(tmp).resolve()/"jobs"):
            j=dict(id="tone",worker="codex",target="tone.py",lane="code",task="Define tones.")
            target=Path(agent.call("director_start",j)["target"])
            def invoke(argv,cwd,prompt,session,identity,prior,receipt):
                if prior:
                    self.assertIn("resume",argv)
                    self.assertIn("Brighter",prompt)
                    self.assertNotIn("Define tones.",prompt)
                else:
                    self.assertNotIn("resume",argv)
                    cw.write(session,dict(**identity,thread_id="be692d50-1cfb-4c15-aea7-2d6af674bd65"))
                target.write_text("tone=2" if prior else "tone=1")
                return "Updated."
            with patch.object(cw,"executable",return_value=["fake"]),patch.object(cw,"invoke",side_effect=invoke):
                self.assertEqual(cw.run("tone")["action"],"run_checks")
                agent.invoke("resume","tone","Brighter")
                with self.assertRaises(ValueError):cw.run("tone","other")
                self.assertEqual(cw.run("tone")["action"],"run_checks")
