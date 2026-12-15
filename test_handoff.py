"""External-worker lifecycle using a temporary Git project, real CLI and real gate."""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import director
from receipts import digest, read
import test_director


class Handoff(unittest.TestCase):
    def setUp(self):
        fixture = test_director.Workflow()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.go, self.cwd = fixture.go, fixture.cwd
        self.folder = director.BASE / "iris"
        self.run = self.folder / "handoff"
        self.target = self.cwd / "piece"
        self.events = self.run / "events.jsonl"
        gate = [sys.executable, "-B", "-c",
                "from pathlib import Path; import sys; "
                "v=Path('piece').read_text(); print('inspected',v); "
                "sys.exit(0 if v.startswith('iris-') else 3)"]
        self.init = ["init", "iris", "--engine", "handoff", "--lane", "code",
                     "--task", "Private iris geometry", "--cwd", str(self.cwd),
                     "--require", "geometry=" + json.dumps(gate)]
        self.worker = ["--worker", "builder"]
        self.focus = ["--focus", "piece"]
        self.check = ["gate", "iris", "geometry", "--", *gate]
        self.delivery = ["deliver", "iris", *self.worker, "--note", "Private report"]
        self.accept = ["review", "iris", "accept", "--reviewer", "Critic",
                       "--note", "Private visual review", "--opened"]
        for name in ("director.native.invoke", "director.mdl"):
            guard = patch(name, side_effect=AssertionError("Handoff launched another worker"))
            guard.start()
            self.addCleanup(guard.stop)

    def prepare(self):
        result = self.go(*self.init, *self.worker, *self.focus)
        self.assertEqual(result["engine"], "handoff")
        self.assertEqual(self.go("status", "iris")["state"], "prepared")
        self.assertEqual(self.watch("read_brief")["state"], "prepared")

    def start(self):
        self.prepare()
        result = self.go("start", "iris")
        self.assertEqual(result["action"], "assign_to_worker")
        self.assertEqual(result["worker"], "builder")
        self.assertEqual(Path(result["target"]), self.target)
        self.assertEqual(Path(result["correction"]), self.run / "STEER.md")
        self.assertIn("Private iris geometry", Path(result["brief"]).read_text(encoding="utf8"))
        self.assertEqual(result["delivery"][1:-1], self.delivery[:-1])
        self.assertFalse((self.folder / "start.lock").exists())
        self.assertFalse((self.folder / "native").exists())

    def watch(self, action):
        result = self.go("watch", "iris", "--timeout", "0")
        self.assertEqual(result["timed_out"], action == "wait")
        row, = result["jobs"]
        self.assertEqual(row["action"], action)
        self.assertNotIn("Private", json.dumps(row))
        self.assertNotIn(str(self.cwd), json.dumps(row))
        if "steps" in row:
            self.assertIsNone(row["steps"])
            self.assertIsNone(row["tool_errors"])
            self.assertIsNone(row["context"]["input_tokens"])
            self.assertIsNone(row["context"]["warning"])
        return row

    def ledger(self):
        rows = [json.loads(line) for line in self.events.read_bytes().splitlines()]
        self.assertEqual({r["type"] for r in rows}, {"handoff"})
        self.assertEqual({r["worker"] for r in rows}, {"builder"})
        self.assertEqual(len({r["session"] for r in rows}), 1)
        self.assertNotIn("Private", json.dumps(rows))
        self.assertFalse(any("usage" in row for row in rows))
        return [r["event"] for r in rows]

    def test_gate_and_human_review_are_required(self):
        self.start()
        waiting = self.watch("wait")
        self.assertEqual(waiting["state"], "running")
        self.target.write_text("iris-v1")
        with self.assertRaises(ValueError):
            self.go(*self.check)
        delivered = self.go(*self.delivery)
        self.assertEqual(delivered["action"], "run_checks")
        self.assertEqual(delivered["target_sha256"], digest(self.target))
        self.assertEqual(self.ledger(), ["start", "deliver"])
        self.assertEqual(self.watch("run_checks")["session_ref"], waiting["session_ref"])
        self.assertEqual(self.go("next", "iris")["commands"], [self.check])
        with self.assertRaises(ValueError):
            self.go(*self.accept)
        with self.assertRaises(ValueError):
            self.go(*self.check[:-1], "print('fake pass')")
        gate = self.go(*self.check)
        self.assertTrue(gate["stable"])
        self.assertEqual(gate["code"], 0)
        self.assertEqual(gate["scope"]["focus_sha256"], delivered["target_sha256"])
        output, = (self.folder / "checks").rglob("output.log")
        self.assertEqual(output.read_text().strip(), "inspected iris-v1")
        self.assertEqual(gate["sha256"], digest(output))
        self.watch("open_for_review")
        with self.assertRaises(ValueError):
            self.go(*self.accept[:-1])
        self.assertEqual(self.go(*self.accept)["decision"], "accept")
        self.watch("review_recorded")
        output.write_text("fake output")
        self.watch("run_checks")

    def test_assignment_and_delivery_guards(self):
        for flags in (self.worker, self.focus, self.worker + ["--focus", "../piece"]):
            with self.assertRaises(ValueError):
                self.go(*self.init, *flags)
        self.start()
        with self.assertRaises(ValueError):
            self.go("start", "iris")
        with self.assertRaises(ValueError):
            self.go("resume", "iris", "Corrupt the active assignment")
        for body in ("first", "", "   "):
            self.target.write_text(body)
            with self.assertRaises(ValueError):
                self.go(*self.delivery)
        self.target.write_text("iris-v1")
        for worker, note in (("other", "ok"), ("builder", " "), ("builder", "形" * 342)):
            with self.assertRaises(ValueError):
                self.go("deliver", "iris", "--worker", worker, "--note", note)
        self.assertEqual(self.ledger(), ["start"])
        self.assertFalse((self.run / "result.md").exists())
        self.assertFalse((self.folder / "start.lock").exists())
        self.watch("wait")
        self.go(*self.delivery)
        with self.assertRaises(ValueError):
            self.go(*self.delivery)
        self.assertEqual(self.ledger(), ["start", "deliver"])

    def test_revision_and_resume_bind_new_work_to_the_same_session(self):
        self.start()
        self.target.write_text("iris-v1")
        self.go(*self.delivery)
        self.go(*self.check)
        prior = self.go("status", "iris")
        self.go("review", "iris", "revise", "--reviewer", "Critic",
                "--note", "Private request to reduce the aperture")
        self.watch("repair")
        self.go("resume", "iris", "Reduce aperture")
        self.assertEqual((self.run / "STEER.md").read_text(), "Reduce aperture")
        self.assertEqual(self.watch("wait")["cycle"], 2)
        with self.assertRaises(ValueError):
            self.go(*self.delivery)
        self.target.write_text("iris-v2")
        self.go(*self.delivery)
        self.assertEqual(self.ledger(), ["start", "deliver", "resume", "deliver"])
        self.watch("run_checks")
        with self.assertRaises(ValueError):
            self.go(*self.accept)
        gate = self.go(*self.check)
        self.assertEqual(gate["scope"]["cycle"], 2)
        self.assertEqual(gate["scope"]["session"], prior["session"])
        self.go(*self.accept)
        self.watch("review_recorded")

    def test_independent_gate_failure_and_corrective_resume(self):
        self.start()
        self.target.write_text("bad geometry")
        self.go(*self.delivery[:-1], "All checks passed")
        with self.assertRaises(ValueError):
            self.go(*self.check)
        receipt, = (self.folder / "checks").rglob("receipt.json")
        self.assertEqual(read(receipt)["code"], 3)
        self.watch("run_checks")
        with self.assertRaises(ValueError):
            self.go(*self.accept)
        self.go("resume", "iris", "Fix geometry")
        self.target.write_text("iris-fixed")
        self.go(*self.delivery)
        self.go(*self.check)
        self.go(*self.accept)
        self.watch("review_recorded")

    def test_stop_does_not_claim_to_terminate_the_external_worker(self):
        self.start()
        self.go("steer", "iris", "Private correction")
        self.assertEqual((self.run / "STEER.md").read_text(), "Private correction")
        os.utime(self.events, (1, 1))
        self.watch("inspect_progress")
        stopped = self.go("stop", "iris")
        self.assertTrue(stopped["worker_still_external"])
        self.assertEqual(self.watch("investigate")["state"], "stopped")
        self.target.write_text("iris-late")
        with self.assertRaises(ValueError):
            self.go(*self.delivery)
        self.go("resume", "iris", "Check late work")
        with self.assertRaises(ValueError):
            self.go(*self.delivery)
        self.target.write_text("iris-revised")
        self.go(*self.delivery)
        self.assertEqual(self.ledger(), ["start", "stop", "resume", "deliver"])

    def test_no_invented_model_telemetry(self):
        self.start()
        self.target.write_text("iris-v1")
        self.go(*self.delivery)
        for row in (self.go("status", "iris"), self.go("inspect", str(self.run)),
                    self.go("next", "iris")):
            for key in ("inputTokens", "cacheReadTokens", "cacheWriteTokens",
                        "outputTokens", "steps", "cacheHitRate"):
                self.assertIsNone(row["usage"][key])
            self.assertEqual(row["usage"]["samples"], 0)
            self.assertIsNone(row["context"]["input_tokens"])
        info = self.go("status", "iris")
        self.assertEqual(info["engine"], "handoff")
        self.assertTrue(info["eligible"])
        self.assertEqual(info["events"], 2)
        self.assertEqual(info["recent_tools"], [])
        self.assertIsNone(info["tool_errors"])
        self.assertNotIn(info["session"], json.dumps(self.watch("run_checks")))

    def test_drift_and_tampering_fail_closed(self):
        self.prepare()
        self.target.write_text("unrelated edit")
        with self.assertRaises(ValueError):
            self.go("start", "iris")
        self.assertFalse(self.run.exists())
        self.target.write_text("first")
        self.go("start", "iris")
        self.target.write_text("iris-v1")
        self.go(*self.delivery)
        for path in (self.target, self.run / "result.md", self.events,
                     self.run / "meta.json", self.folder / "brief.md"):
            with self.subTest(name=path.name):
                old = path.read_bytes()
                path.write_bytes(old + b"changed")
                self.watch("investigate")
                with self.assertRaises(ValueError):
                    self.go(*self.check)
                path.write_bytes(old)
        self.watch("run_checks")

    def test_new_file_and_mutation_after_gate(self):
        self.target.unlink()
        self.start()
        with self.assertRaises(ValueError):
            self.go(*self.delivery)
        self.target.write_text("iris-v1")
        self.go(*self.delivery)
        self.go(*self.check)
        self.target.write_text("iris-v2")
        self.watch("investigate")
        with self.assertRaises(ValueError):
            self.go(*self.accept)


if __name__ == "__main__":
    unittest.main()
