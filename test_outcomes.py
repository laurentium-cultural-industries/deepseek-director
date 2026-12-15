"""End-to-end decisions with real local handoffs, disposable worktree and learning vault."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import learn
import outcomes
import test_learn
from receipts import read, write


class OutcomeTests(unittest.TestCase):
    def setUp(self):
        f=test_learn.LearnTests()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.holdout()
        f.approve()
        self.trial=f.ready["trial"]
        self.w=f.w
        self.key=f.key
        self.base=learn._base()

    def job(self,name,decision=None):
        w=self.w
        w.go("init",name,"--engine","handoff","--lane","code","--focus","piece","--worker","Builder",
             "--task","Selector focus private-task","--cwd",str(w.cwd),"--require","diff=git diff --check")
        self.assertEqual(w.go("memory",name)["automatic_memory"]["lessons"][0]["id"],self.key)
        if decision=="prepared":
            return
        w.go("start",name)
        if decision is not None:
            (w.cwd/"piece").write_text(name)
            w.go("deliver",name,"--worker","Builder","--note","private-delivery")
            if decision=="accept":
                w.go("gate",name,"diff","--","git","diff","--check")
            w.go("review",name,decision,"--reviewer","Critic","--note","private-review","--opened")

    def row(self):
        return outcomes.report(self.base)["lessons"][0]

    def blame(self,job):
        return outcomes.attribute(job,self.key,"Critic","private-attribution")

    def test_first_review_and_draft_are_distinct_and_private(self):
        self.job("draft","prepared")
        self.job("pending")
        self.job("pass","accept")
        self.job("rework","revise")
        self.w.go("resume","rework","repair")
        (self.w.cwd/"piece").write_text("repair")
        self.w.go("deliver","rework","--worker","Builder","--note","private-repair")
        self.w.go("gate","rework","diff","--","git","diff","--check")
        self.w.go("review","rework","accept","--reviewer","Critic","--note","fixed","--opened")
        old=Path.open
        def guard(p,*args,**kwargs):
            self.assertNotIn(p.name,("events.jsonl","result.md","output.log"))
            return old(p,*args,**kwargs)
        with patch.object(Path,"open",guard):
            row=self.row()
        self.assertEqual([row[k] for k in ("exposed","prepared","waiting","accepted_first","rejected_first")],
                         [3,1,1,1,1])
        self.assertEqual(row["action"],"inspect_rejections")
        self.assertNotIn("private",json.dumps(row))
        self.assertEqual(outcomes.report(self.base,"motion")["lessons"],[])
        self.assertEqual(outcomes.report(self.base,"code",1)["total"],1)
        with self.assertRaises(ValueError):
            outcomes.report(self.base,limit=33)

    def test_two_explicit_rejections_pause_and_preserve_prior_briefs(self):
        self.job("one","revise")
        self.job("two","revise")
        before=self.w.go("memory","one")
        self.assertEqual(self.row()["status"],"active")
        with self.assertRaises(ValueError):
            outcomes.attribute("one",self.key,"Wrong","Wrong reviewer")
        self.assertFalse(self.blame("one")["paused"])
        self.assertEqual(self.blame("one")["attributed_sessions"],1)
        self.assertEqual(self.row()["action"],"review_for_rollback")
        self.assertTrue(learn.recall("selector","code"))
        self.assertTrue(self.blame("two")["paused"])
        self.assertEqual(self.row()["status"],"paused")
        self.assertEqual(self.row()["attributed_sessions"],2)
        self.assertFalse(learn.recall("selector","code"))
        self.assertEqual(self.w.go("memory","one"),before)
        with self.assertRaises(ValueError):
            self.blame("two")

    def test_approval_and_exposure_integrity(self):
        self.job("positive","accept")
        self.job("negative","revise")
        with self.assertRaises(ValueError):
            self.blame("positive")
        with (self.base/"negative"/"brief.md").open("ab") as f:
            f.write(b"tampered")
        with self.assertRaises(ValueError):
            self.blame("negative")
        self.assertEqual(self.row()["exposed"],1)
        self.assertEqual(outcomes.report(self.base)["skipped_records"],1)
        write(self.base/"second"/"reviews"/"new.json",dict(decision="revise"))
        self.assertEqual(self.row()["status"],"quarantined")

    def test_changed_rejection_cannot_pause_lesson(self):
        self.job("one","revise")
        self.job("two","revise")
        self.blame("one")
        review=next((self.base/"one"/"reviews").glob("*.json"))
        review.write_text(json.dumps(dict(read(review),note="Changed finding")))
        self.assertFalse(self.blame("two")["paused"])
        self.assertEqual(self.row()["attributed_sessions"],1)
        self.assertTrue(learn.recall("selector","code"))

    def test_fresh_approval_resets_attribution_history(self):
        self.job("earlier","revise")
        self.blame("earlier")
        learn.rollback(self.key,"Critic","Review rule scope")
        self.assertEqual(self.row()["status"],"rolled_back")
        w=self.w
        w.go("init","fresh","--engine","handoff","--lane","code","--focus","piece",
             "--worker","Builder","--task","Selector focus","--cwd",str(w.cwd),
             "--require","diff=git diff --check","--context",self.trial)
        w.go("start","fresh")
        (w.cwd/"piece").write_text("new trial")
        w.go("deliver","fresh","--worker","Builder","--note","fresh work")
        w.go("gate","fresh","diff","--","git","diff","--check")
        w.go("review","fresh","accept","--reviewer","Critic","--note","Focus OK","--opened")
        learn.approve(self.key,"fresh","Critic","Counterexample passed",True)
        self.assertEqual(self.row()["status"],"active")
        self.assertEqual(self.row()["exposed"],0)
        with self.assertRaises(ValueError):
            self.blame("earlier")
        self.job("after","revise")
        self.assertFalse(self.blame("after")["paused"])
        self.assertEqual(self.row()["attributed_sessions"],1)

    def test_same_session_does_not_count_twice(self):
        with patch("handoff.uuid4") as token:
            token.return_value.hex="single-worker-session"
            self.job("one","revise")
            self.job("two","revise")
        self.blame("one")
        self.assertFalse(self.blame("two")["paused"])
        self.assertEqual(self.row()["attributed_sessions"],1)
        self.assertTrue(learn.recall("selector","code"))


if __name__=="__main__":
    unittest.main()
