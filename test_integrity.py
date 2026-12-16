"""Receipt and learning regression tests. All work uses temporary local fixtures."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import learn
import outcomes
import test_director
import test_learn
from receipts import digest, read, require_repair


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


class SupersessionIntegrity(unittest.TestCase):
    """Supersession is provenance only: it never weakens recall or integrity checks."""

    def setUp(self):
        self.sup = test_learn.SupersessionTests("test_derived_supersession_without_flag")
        self.addCleanup(self.sup.doCleanups)
        self.sup.setUp()
        self.base = self.sup.base
        self.first = self.sup.first
        self.superse = None

    def report(self):
        return {r["id"]: r for r in outcomes.report(self.base)["lessons"]}

    def approve_superseding(self, rule="Retain selector focus."):
        self.superse, _, _ = self.sup.lesson(rule, supersedes=self.first)
        return self.superse

    def test_superseded_lesson_still_obeys_recall_integrity(self):
        self.approve_superseding()
        rows = self.report()
        self.assertEqual((rows[self.first]["state"], rows[self.first]["superseded_by"]),
                         ("superseded", self.superse))
        self.assertEqual(rows[self.superse]["state"], "active")
        # Both rules recall; supersession is a report hint, not a recall filter.
        self.assertTrue(learn.recall("selector focus", "code"))
        # Tamper with the superseded lesson's SKILL.md: it stops recalling at once
        # (drops out of recall) and its report row is quarantined, not superseded.
        skill = self.base / ".learning" / self.first / "SKILL.md"
        original = skill.read_bytes()
        skill.write_text("tamper")
        recalled = [row["id"] for row in learn.recall("selector focus", "code")]
        self.assertNotIn(self.first, recalled)
        self.assertIn(self.superse, recalled)
        rows = self.report()
        self.assertEqual(rows[self.first]["status"], "quarantined")
        self.assertEqual(rows[self.first]["state"], "quarantined")
        self.assertNotIn("superseded_by", rows[self.first])
        self.assertEqual(rows[self.superse]["state"], "active")
        skill.write_bytes(original)
        self.assertEqual(self.report()[self.first]["state"], "superseded")

    def test_rolled_back_superseder_leaves_the_older_lesson_active_again(self):
        self.approve_superseding()
        learn.rollback(self.superse, "Grok", "Withdraw the newer rule")
        rows = self.report()
        self.assertEqual(rows[self.superse]["status"], "rolled_back")
        self.assertEqual(rows[self.superse]["state"], "rolled_back")
        # A rolled-back lesson supersedes nothing: the older rule is active again.
        self.assertEqual(rows[self.first]["state"], "active")
        self.assertNotIn("superseded_by", rows[self.first])
        recalled = [row["id"] for row in learn.recall("selector focus", "code")]
        self.assertIn(self.first, recalled)
        self.assertNotIn(self.superse, recalled)

    def test_derived_chain_names_the_direct_superseder(self):
        mid = self.approve_superseding("Retain selector focus")
        top, _, _ = self.sup.lesson("Retain selector focus!", supersedes=mid)
        rows = self.report()
        # A <- B <- C: the older reports its direct superseder, never the endpoint.
        self.assertEqual((rows[self.first]["state"], rows[self.first]["superseded_by"]),
                         ("superseded", mid))
        self.assertEqual((rows[mid]["state"], rows[mid]["superseded_by"]), ("superseded", top))
        self.assertEqual(rows[top]["state"], "active")
        self.assertNotIn("superseded_by", rows[top])
        # Every manifest stays byte-identical to its approval digest: nothing rewritten.
        for key in (self.first, mid, top):
            folder = self.base / ".learning" / key
            approval = read(sorted(folder.glob("change-*.json"))[-1])
            self.assertEqual(digest(folder / "manifest.json"), approval["manifest"])
            self.assertEqual(digest(folder / "SKILL.md"), approval["skill"])


if __name__ == "__main__":
    unittest.main()
