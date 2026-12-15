"""Exercise real Director gates and reviews with synthetic NDJSON and an isolated Git repo."""
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import test_director as fixture
import learn
from hermes_rank import CatalogEntry, search_catalog


class LearnTests(unittest.TestCase):
    def setUp(self):
        self.w = w = fixture.Workflow()
        self.addCleanup(w.doCleanups)
        w.setUp()
        env = patch.dict(os.environ, DIRECTOR_STATE=str(w.job.parent))
        env.start()
        self.addCleanup(env.stop)
        w.fake()
        w.go("review", "cut", "revise", "--reviewer", "Grok", "--note", "Selector lost focus")
        (w.cwd / "piece").write_text("repair")
        w.go(*w.check)
        w.go(*w.accept, "--opened")
        row = w.go("lesson", "cut", "--cause", "Remount", "--fix", "Use a stable key",
                   "--rule", "Retain selector focus", "--counterexample", "Selected control removed")
        self.path = Path(row["candidate"])
        self.ready = learn.stage(self.path)
        self.key = self.ready["id"]

    def holdout(self, use_trial=True, revise=False):
        w = self.w
        w.job = w.job.parent / "second"
        w.run = w.job / "native"
        args = ["init", "second", "--engine", "native", "--lane", "code", "--cwd", str(w.cwd),
                "--task", "Keyboard focus in a different selector", "--require", "diff=git diff --check"]
        if use_trial:
            args += ["--context", self.ready["trial"]]
        w.go(*args)
        w.fake()
        for name in ("events.jsonl", "meta.json"):
            file = w.run / name
            file.write_text(file.read_text().replace('"lead"', '"holdout"'))
        if revise:
            w.go("review", "second", "revise", "--reviewer", "Bot", "--note", "Lost focus")
        w.go("gate", "second", "diff", "--", "git", "diff", "--check")
        w.go("review", "second", "accept", "--reviewer", "Bot", "--opened",
             "--note", "Checked next focus after removal")

    def approve(self, checked=True, name="second"):
        return learn.approve(self.key, name, "Grok", "Removal sent focus to the next row", checked)

    def test_promote_then_rollback(self):
        self.assertFalse(learn.recall("selector", "code"))
        self.holdout()
        self.approve()
        result = learn.recall("preserve focus in selector", "code")
        self.assertEqual(result[0]["rule"], "Retain selector focus")
        self.assertEqual(result[0]["holdout"], "second")
        self.assertFalse(learn.recall("selector", "film"))
        self.assertFalse(learn.recall("spline", "code"))
        self.assertFalse(learn.recall("selector", "code", 0))
        learn.rollback(self.key, "Grok", "Regression on reorder")
        self.assertFalse(learn.recall("selector", "code"))
        self.assertTrue(Path(self.ready["skill"]).is_file())
        with self.assertRaises(ValueError):
            self.approve()

    def test_holdout_and_counterexample_required(self):
        with self.assertRaises(ValueError):
            self.approve(name="cut")
        self.holdout()
        with self.assertRaises(ValueError):
            self.approve(False)
        Path(self.ready["skill"]).write_text("tamper")
        with self.assertRaises(ValueError):
            self.approve()

    def test_missing_trial(self):
        self.holdout(False)
        with self.assertRaises(ValueError):
            self.approve()

    def test_rejected_holdout(self):
        self.holdout(revise=True)
        with self.assertRaises(ValueError):
            self.approve()

    def test_holdout_reopened_after_acceptance(self):
        self.holdout()
        with (self.w.run / "events.jsonl").open("a") as f:
            for row in [*fixture.RESUME,fixture.FINAL,fixture.EXIT]:
                print(json.dumps(row).replace('"lead"','"holdout"'),file=f)
        with self.assertRaises(ValueError):
            self.approve()
        self.assertEqual(learn.recall("selector","code"),[])

    def test_gate_tampering(self):
        self.holdout()
        next((self.w.job / "checks").rglob("output.log")).write_text("changed")
        with self.assertRaises(ValueError):
            self.approve()

    def test_rollback_by_integrity(self):
        self.holdout()
        self.approve()
        Path(self.ready["skill"]).write_text("tamper")
        self.assertEqual(learn.recall("selector", "code"), [])

    def test_hermes_relevance_gate(self):
        entries = [CatalogEntry(str(i), "", {}, "other", "code", line.split())
                   for i, line in enumerate(["selector focus", "selector focus focus", "selector"])]
        hits = search_catalog(entries, "selector focus")
        self.assertEqual([e.name for e in hits], ["1", "0"])


if __name__ == "__main__":
    unittest.main()
