"""Exercise real Director gates and reviews with synthetic NDJSON and an isolated Git repo."""
import hashlib
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import test_director as fixture
import learn
import outcomes
from hermes_rank import CatalogEntry, search_catalog
from receipts import digest, read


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


class SupersessionTests(unittest.TestCase):
    """Two approved lessons in one lane: explicit supersedes, derived overlap, provenance."""

    def setUp(self):
        self.case = c = LearnTests()
        self.addCleanup(c.doCleanups)
        c.setUp()
        c.holdout()
        c.approve()
        self.w = c.w
        self.base = learn._base()
        self.first = c.key
        self.count = 0
        self.first_manifest = digest(self.base / ".learning" / self.first / "manifest.json")
        self.first_skill = (self.base / ".learning" / self.first / "SKILL.md").read_bytes()
        self.first_changes = sorted(p.name for p in (self.base / ".learning" / self.first).glob("change-*.json"))

    def lesson(self, rule, *, lane="code", task="Keyboard focus", cause="Remount",
               fix="Use a stable key", note="Lost focus", supersedes=None):
        """Repair, accept, record a candidate, run its holdout, approve it.

        *supersedes* is a lesson id, or a callable receiving the new lesson id.
        """
        self.count += 1
        w = self.w
        name = f"cand{self.count}"
        w.job = w.job.parent / name
        w.run = w.job / "native"
        w.go("init", name, "--engine", "native", "--lane", lane, "--cwd", str(w.cwd),
             "--task", task, "--require", "diff=git diff --check")
        w.fake()
        for field in ("events.jsonl", "meta.json"):
            file = w.run / field
            file.write_text(file.read_text().replace('"lead"', f'"worker{self.count}"'))
        w.go("review", name, "revise", "--reviewer", "Bot", "--note", note)
        (w.cwd / "piece").write_text(f"repair {self.count}")
        w.go("gate", name, "diff", "--", "git", "diff", "--check")
        w.go("review", name, "accept", "--reviewer", "Bot", "--opened",
             "--note", "Checked the repair in the diff")
        row = w.go("lesson", name, "--cause", cause, "--fix", fix,
                   "--rule", rule, "--counterexample", "Selected control removed")
        ready = learn.stage(Path(row["candidate"]))
        holdout = f"hold{self.count}"
        w.job = w.job.parent / holdout
        w.run = w.job / "native"
        w.go("init", holdout, "--engine", "native", "--lane", lane, "--cwd", str(w.cwd),
             "--task", "Keyboard focus after reorder", "--require", "diff=git diff --check",
             "--context", ready["trial"])
        w.fake()
        for field in ("events.jsonl", "meta.json"):
            file = w.run / field
            file.write_text(file.read_text().replace('"lead"', f'"holdout{self.count}"'))
        w.go("gate", holdout, "diff", "--", "git", "diff", "--check")
        w.go("review", holdout, "accept", "--reviewer", "Bot", "--opened", "--note", "Checked reorder")
        if callable(supersedes):
            supersedes = supersedes(ready["id"])
        result = learn.approve(ready["id"], holdout, "Grok", "Supersession test approval", True,
                               supersedes=supersedes)
        return ready["id"], result, holdout

    def report(self, **kw):
        return {row["id"]: row for row in outcomes.report(self.base, **kw)["lessons"]}

    def test_explicit_supersedes_records_provenance_without_editing_older(self):
        newer, result, _ = self.lesson("Retain selector focus.", supersedes=self.first)
        self.assertEqual(result["supersedes"], self.first)
        change = read(self.base / ".learning" / newer / "change-00000001.json")
        self.assertEqual(change["supersedes"], self.first)
        rows = self.report()
        self.assertEqual(rows[self.first]["state"], "superseded")
        self.assertEqual(rows[self.first]["superseded_by"], newer)
        self.assertEqual(rows[newer]["state"], "active")
        self.assertNotIn("superseded_by", rows[newer])
        # Never silently edited: the older lesson's manifest, skill and history are byte-identical.
        older = self.base / ".learning" / self.first
        self.assertEqual(digest(older / "manifest.json"), self.first_manifest)
        self.assertEqual((older / "SKILL.md").read_bytes(), self.first_skill)
        self.assertEqual(sorted(p.name for p in older.glob("change-*.json")), self.first_changes)
        # Report-only: the superseded lesson still recalls (integrity checks still govern).
        self.assertTrue(learn.recall("selector focus", "code"))
        # The lane filter hides rows but does not change the derived state.
        self.assertEqual([r["id"] for r in outcomes.report(self.base, "improve")["lessons"]], [])

    def test_derived_supersession_without_flag(self):
        newer, result, _ = self.lesson("Retain selector focus.")
        self.assertNotIn("supersedes", result)
        rows = self.report()
        self.assertEqual(rows[self.first]["state"], "superseded")
        self.assertEqual(rows[self.first]["superseded_by"], newer)
        self.assertEqual(rows[newer]["state"], "active")
        # A disjoint rule in the same lane does not derive supersession.
        other, _, _ = self.lesson("Align the baseline grid", task="Baseline alignment",
                                  cause="Grid drift", fix="Snap to the baseline", note="Baseline off")
        rows = self.report()
        self.assertEqual(rows[other]["state"], "active")
        self.assertEqual(rows[newer]["state"], "active")
        self.assertEqual(rows[self.first]["state"], "superseded")

    def test_explicit_record_wins_and_never_falls_back_to_derived_overlap(self):
        # A lesson whose explicit target is missing or rolled back has no edge at all:
        # it does not silently derive-supersede some other overlapping active lesson.
        newer, _, _ = self.lesson("Retain selector focus.", supersedes=self.first)
        after, _, _ = self.lesson("Retain selector focus!", supersedes=newer)
        rows = self.report()
        self.assertEqual(rows[newer]["superseded_by"], after)
        self.assertEqual(rows[self.first]["superseded_by"], newer)
        learn.rollback(after, "Grok", "Withdraw the newest rule")
        rows = self.report()
        self.assertEqual(rows[after]["state"], "rolled_back")
        # newer's explicit target was `after`; it does not fall back to overlapping first.
        self.assertEqual(rows[newer]["state"], "active")
        self.assertNotIn("superseded_by", rows[newer])
        self.assertEqual(rows[self.first]["state"], "superseded")
        self.assertEqual(rows[self.first]["superseded_by"], newer)

    def test_missing_supersedes_target_is_skipped_without_raising(self):
        newer, _, _ = self.lesson("Retain selector focus.", supersedes=self.first)
        approval = self.base / ".learning" / newer / "change-00000001.json"
        record = read(approval)
        record["supersedes"] = "lesson-" + "a" * 20  # target lesson does not exist
        approval.write_text(json.dumps(record))
        rows = self.report()
        self.assertEqual(rows[newer]["state"], "active")
        self.assertNotIn("superseded_by", rows[newer])
        # Report derives from the whole vault even when another lane is requested.
        self.assertEqual(self.report(lane="improve"), {})
        # A malformed `supersedes` value in a hand-edited record is ignored, never raised.
        record["supersedes"] = ["not", "an", "id"]
        approval.write_text(json.dumps(record))
        rows = self.report()
        self.assertEqual(rows[newer]["state"], "active")

    def test_invalid_supersedes_rejected(self):
        # Malformed id, unknown id, and self-supersession.
        for bad in ("not-a-lesson", "lesson-" + "0" * 20):
            with self.assertRaises(ValueError):
                self.lesson("Retain selector focus.", supersedes=bad)
        with self.assertRaises(ValueError):
            self.lesson("Retain selector focus.", supersedes=lambda key: key)
        # Another lane's lesson cannot supersede the code-lane first lesson.
        other, _, _ = self.lesson("Keep the review theme scoped", lane="improve", task="Review scope",
                                  cause="Theme drift", fix="Scope the theme change", note="Theme changed")
        with self.assertRaises(ValueError):
            self.lesson("Keep the review theme scoped.", lane="improve", task="Review scope",
                        cause="Theme drift", fix="Scope the theme change", note="Theme changed",
                        supersedes=self.first)
        # A supersedes target that was rolled back is not active.
        rolled, _, _ = self.lesson("Align the baseline grid", task="Baseline alignment",
                                   cause="Grid drift", fix="Snap to the baseline", note="Baseline off")
        learn.rollback(rolled, "Grok", "Withdraw the baseline rule")
        with self.assertRaises(ValueError):
            self.lesson("Retain selector focus!", supersedes=rolled)
        # Recorded once, then refused again: the older lesson is already superseded.
        newer, result, _ = self.lesson("Retain selector focus.", supersedes=self.first)
        self.assertEqual(result["supersedes"], self.first)
        with self.assertRaises(ValueError):
            self.lesson("Retain selector focus!!", supersedes=self.first)


if __name__ == "__main__":
    unittest.main()
