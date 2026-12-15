"""Local watch checks. No live model, repository, remote connector or external process needed."""
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import director
import native_watch as w
from test_telemetry import OPEN, STEP, EXIT, FINAL


class Watch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        p = patch.object(director, "BASE", self.base)
        p.start()
        self.addCleanup(p.stop)
        p = patch.dict(os.environ, DIRECTOR_CONTEXT_WARN_TOKENS="120000")
        p.start()
        self.addCleanup(p.stop)
        self.run = self.fixture("frame")

    def fixture(self, name, engine="native"):
        path = self.base/name
        run = path/"native"
        for sub in ("requests","responses"):
            (run/sub).mkdir(parents=True)
        sid = "hidden-session"
        (path/"job.json").write_text(json.dumps({"engine":engine, "id":name}))
        (path/"start.lock").write_text(json.dumps({"pid":os.getpid()}))
        (run/"meta.json").write_text(json.dumps({"session":sid,"harness":"dsh"}))
        (run/"status").write_text("running")
        parts = [OPEN[0],dict(OPEN[1],sessionId=sid),
                 dict(type="thinking", text="hidden-reasoning"),
                 dict(type="tool_call",tool="hidden-name",input={"path":"hidden-path"}),STEP]
        (run/"events.jsonl").write_text("".join(json.dumps(x)+"\n" for x in parts))
        return run

    def go(self, *args):
        with redirect_stdout(io.StringIO()) as out:
            director.main(["watch", *args])
        result=out.getvalue()
        self.assertNotIn("hidden",result)
        return json.loads(result) if result else None

    def test_sample(self):
        result=self.go("frame","--timeout","0")
        self.assertTrue(result["timed_out"])
        row=result["jobs"][0]
        self.assertEqual(row["action"],"wait")
        self.assertEqual(row["steps"],1)
        self.assertEqual(len(row["session_ref"]),12)

    def test_context_warning_and_relay_precedence(self):
        with patch.dict(os.environ, DIRECTOR_CONTEXT_WARN_TOKENS="100"):
            row = self.go("frame","--timeout","0")["jobs"][0]
            self.assertEqual(row["action"],"inspect_progress")
            self.assertEqual(row["context"],dict(input_tokens=100,warn_tokens=100,warning=True))
            self.assertIn("Keep this session",row["signals"][0])
            for verb in ("status", "next"):
                with redirect_stdout(io.StringIO()) as out:
                    director.main([verb,"frame"])
                self.assertEqual(json.loads(out.getvalue())["context"],row["context"])
            (self.run/"requests/1.json").write_text('{"kind":"approval","why":"hidden"}')
            relay = self.go("frame","--timeout","0")["jobs"][0]
            self.assertEqual(relay["action"],"relay")
            self.assertEqual(relay["approval_ids"],["1"])
            self.assertTrue(relay["context"]["warning"])

    def test_relay_wakes_group(self):
        second = self.fixture("motion")
        def write_request(_):
            (second/"requests/1.json").write_text('{"kind":"approval","why":"hidden"}')
        with patch.object(w, "summary", wraps=w.summary) as summary, \
             patch.object(w.time, "sleep", side_effect=write_request) as sleep:
            result=self.go("frame","motion","--timeout","10")
            sleep.assert_called_once()
            self.assertEqual(summary.call_count,3)
        self.assertFalse(result["timed_out"])
        self.assertEqual([r["action"] for r in result["jobs"]],["wait","relay"])
        self.assertEqual(result["jobs"][1]["approval_ids"],["1"])

    def test_repeats_and_idle(self):
        os.utime(self.run/"events.jsonl", (w.time.time()-340,)*2)
        self.assertEqual(self.go("frame","--timeout","0")["jobs"][0]["action"],"inspect_progress")
        self.assertTrue(self.go("frame","--timeout","0","--stall","6")["timed_out"])
        with (self.run/"events.jsonl").open("a") as log:
            for i in range(3):
                print(json.dumps(dict(type="tool_call",tool="read",input={"x":"hidden"})),file=log)
        self.assertEqual(self.go("frame")["jobs"][0]["action"],"inspect_progress")

    def test_missing_writer(self):
        self.assertTrue(w._alive(os.getpid()))
        self.assertIsNone(w._alive(-1))
        with patch.object(w, "_alive", return_value=False):
            self.assertEqual(self.go("frame")["jobs"][0]["issue"],"controller_exited")
        (self.run.parent/"start.lock").unlink()
        self.assertEqual(self.go("frame")["jobs"][0]["issue"],"missing_controller_lock")
        self.assertEqual((self.run/"status").read_text(),"running")

    def test_inconsistent_session_and_missing_final(self):
        (self.run/"status").write_text("done")
        with (self.run/"events.jsonl").open("a") as f:
            print(json.dumps(EXIT),file=f)
        self.assertEqual(self.go("frame")["jobs"][0]["action"],"investigate")
        (self.run/"meta.json").write_text('{"harness":"dsh","session":"hidden2"}')
        self.assertEqual(self.go("frame")["jobs"][0]["issue"],"session_mismatch")

    def test_readiness_does_not_leak_gate_or_notes(self):
        with patch.object(director,"dispatch",return_value=dict(
                action="run_checks",commands=["hidden"],instruction="hidden")):
            self.assertEqual(self.go("frame")["jobs"][0]["action"],"run_checks")

    def test_mdl_and_invalid_timeout(self):
        self.fixture("other","mdl")
        with patch.object(director,"mdl") as mdl:
            self.go("other","--stall","7")
            mdl.assert_called_once_with("watch","--stall",7,"other")
            for args in [("other","frame"),("other","--timeout","1"),
                         ("frame","--timeout","-1"),("frame","--stall","0")]:
                with self.assertRaises(ValueError):
                    self.go(*args)
