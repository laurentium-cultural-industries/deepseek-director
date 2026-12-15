"""Receipt and learning regression tests. All work uses temporary local fixtures."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import learn
import test_director
import test_learn
from receipts import read, require_repair


class ReviewIntegrity(unittest.TestCase):
    def setUp(self):
        self.w = w = test_director.Workflow()
        self.addCleanup(w.doCleanups)
        w.setUp()
        w.fake()

    def test_rejection_invalidates_gate_and_retry_alone_cannot_teach(self):
        w = self.w
        w.go(*w.check)
        before = w.go("review", "cut", "revise", "--reviewer", "Bot", "--note", "Lost focus")
        with self.assertRaisesRegex(ValueError, "Rerun after revision"):
            w.go(*w.accept, "--opened")
        w.go(*w.check)
        after = w.go(*w.accept, "--opened")
        with self.assertRaisesRegex(ValueError, "Learning needs"):
            require_repair(before, after)
        with self.assertRaisesRegex(ValueError, "Learning needs"):
            w.go("lesson", "cut", "--cause", "Remount", "--fix", "Keys",
                 "--rule", "Keep selector focus", "--counterexample", "Removed control")

    def test_focus_and_film_need_a_material_change(self):
        scope = {"tree": "different", "focus_sha256": "same"}
        accepted = {"scope": scope, "proofs": {"wide": {"artifact": "same"}}}
        for unchanged, changed in (({"focus_sha256": "same"}, {"focus_sha256": None}),
                                   ({"movies": ["same"]}, {"movies": ["original"]})):
            with self.assertRaises(ValueError):
                require_repair({"rejected_work": unchanged}, accepted)
            require_repair({"rejected_work": changed}, accepted)

    def test_approval_shape_and_relay_pair_binding(self):
        w = self.w
        request = w.run / "requests/1.json"
        reply = w.run / "responses/1.json"
        request.write_text('{"kind":"approval"}')
        for bad in (False, [], 0, "yes", {"other": 1}, {"answer": "maybe"}):
            reply.write_text(json.dumps(bad))
            self.assertEqual(w.go("next", "cut")["action"], "relay")
            self.assertFalse(w.go("status", "cut")["eligible"])
        reply.write_text('{"answer":"no"}')
        w.go(*w.check)
        w.go(*w.accept, "--opened")
        self.assertEqual(w.go("next", "cut")["action"], "review_recorded")
        reply.write_text('{"answer":"yes"}')
        self.assertEqual(w.go("next", "cut")["action"], "run_checks")
        reply.write_text('{"answer":"no"}')
        request.write_text('{"kind":"approval","change":"different request"}')
        self.assertEqual(w.go("next", "cut")["action"], "run_checks")


class RecallIntegrity(unittest.TestCase):
    def setUp(self):
        self.case = c = test_learn.LearnTests()
        self.addCleanup(c.doCleanups)
        c.setUp()
        c.holdout()
        c.approve()
        self.w = c.w

    def recall(self):
        return learn.recall("selector", "code")

    def test_new_review_and_rollback(self):
        w = self.w
        self.assertTrue(self.recall())
        w.go("review", "second", "revise", "--reviewer", "Bot", "--note", "Focus still lost")
        self.assertFalse(self.recall())
        result = learn.rollback(self.case.key, "Bot", "Withdraw stale lesson")
        self.assertEqual(result["decision"], "rollback")
        with self.assertRaises(ValueError):
            self.case.approve()

    def test_changed_or_missing_evidence(self):
        review = next((self.w.job / "reviews").glob("*.json"))
        old = review.read_bytes()
        review.write_text(json.dumps(dict(read(review), note="New observation")))
        self.assertFalse(self.recall())
        review.write_bytes(old)
        self.assertTrue(self.recall())
        approval = next((Path(self.case.ready["trial"]).parent).glob("change-*.json"))
        row = read(approval)
        del row["evidence"]
        approval.write_text(json.dumps(row))
        self.assertFalse(self.recall())

    def test_unfinished_recheck_and_session_lock(self):
        lock = self.w.job / "start.lock"
        lock.touch()
        self.assertFalse(self.recall())
        lock.unlink()
        self.assertTrue(self.recall())
        (self.w.job / "checks/diff/9999999999999999999").mkdir()
        self.assertFalse(self.recall())

    def test_reopened_holdout_without_replaying_transcripts(self):
        w = self.w
        events = w.run / "events.jsonl"
        original = Path.open
        def no_log_reads(path, *args, **kwargs):
            self.assertNotIn(path.name, {"events.jsonl", "output.log", "result.md"})
            return original(path, *args, **kwargs)
        with patch.object(Path, "open", no_log_reads):
            self.assertTrue(self.recall())
        with events.open("a") as log:
            for event in [*test_director.RESUME, test_director.FINAL, test_director.EXIT]:
                print(json.dumps(event).replace('"lead"', '"holdout"'), file=log)
        self.assertFalse(self.recall())


if __name__ == "__main__":
    unittest.main()
