"""End-to-end decisions with real local handoffs, disposable worktree and learning vault."""
from datetime import datetime, timedelta, timezone
import json
import os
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


class StaleStateTests(unittest.TestCase):
    """Derived staleness: advisory, deterministic, bounded env, exposure keeps active."""

    def setUp(self):
        f=test_learn.LearnTests()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.holdout()
        f.approve()
        self.w=f.w
        self.key=f.key
        self.base=learn._base()
        self.env=patch.dict(os.environ,DIRECTOR_STATE=str(self.w.job.parent))
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(os.environ.pop, "DIRECTOR_LESSON_STALE_DAYS", None)
        self.trial=f.ready["trial"]

    def approval(self):
        return sorted((self.base/".learning"/self.key).glob("change-*.json"))[-1]

    def age_approval(self, days):
        """Backdate the approval `at` field (change records are not hashed by integrity)."""
        approval=self.approval()
        row=read(approval)
        row["at"]=(datetime.now(timezone.utc)-timedelta(days=days)).isoformat()
        approval.write_text(json.dumps(row))
        return row["at"]

    def row(self, **kw):
        rows=outcomes.report(self.base,**kw)["lessons"]
        return next(r for r in rows if r["id"]==self.key) if rows else None

    def start_job(self, name="exposed"):
        w=self.w
        w.go("init",name,"--engine","handoff","--lane","code","--focus","piece","--worker","Builder",
             "--task","Selector focus private-task","--cwd",str(w.cwd),"--require","diff=git diff --check")
        self.assertEqual(w.go("memory",name)["automatic_memory"]["lessons"][0]["id"],self.key)
        w.go("start",name)

    def test_fresh_approval_is_active_and_never_exposed(self):
        row=self.row()
        self.assertEqual((row["state"],row["status"],row["exposed"]),("active","active",0))
        self.assertNotIn("superseded_by",row)
        self.assertEqual(row["action"],"observe")

    def test_never_exposed_ages_to_stale_with_injected_now_and_still_recalls(self):
        later=datetime.now(timezone.utc)+timedelta(days=8)
        row=self.row(now=later)
        self.assertEqual(row["state"],"stale")
        self.assertEqual(row["status"],"active")
        self.assertEqual(row["action"],"observe")
        self.assertNotIn("superseded_by",row)
        # Advisory only: recall is still governed by approval integrity and returns it.
        self.assertTrue(learn.recall("selector","code"))
        # Inside the window it is active, and an ISO-string now is accepted too.
        self.assertEqual(self.row(now=(datetime.now(timezone.utc)+timedelta(days=6)).isoformat())["state"],"active")
        # A future-dated approval (clock skew) is fresh, not stale.
        self.age_approval(-2)
        self.assertEqual(self.row()["state"],"active")

    def test_exposure_keeps_lesson_active_past_the_window(self):
        old=self.age_approval(10)
        self.assertEqual(self.row()["state"],"stale")  # approved long ago, never exposed
        self.start_job()
        row=self.row()
        self.assertEqual((row["exposed"],row["state"]),(1,"active"))
        # Even 30 days after the approval, the exposure evidence keeps it active.
        self.assertEqual(self.row(now=datetime.fromisoformat(old)+timedelta(days=30))["state"],"active")
        # Rollback still reports rolled_back, not stale.
        learn.rollback(self.key,"Critic","Withdraw the rule")
        self.assertEqual(self.row()["state"],"rolled_back")

    def test_stale_window_env_is_bounded(self):
        self.age_approval(10)
        # Default 7 days: stale. Valid 30 keeps it active; valid 1 stales.
        self.assertEqual(self.row()["state"],"stale")
        for value,days in (("30",30),("1",1)):
            with patch.dict(os.environ,DIRECTOR_LESSON_STALE_DAYS=value):
                self.assertEqual(outcomes.stale_after_days(),days,value)
        with patch.dict(os.environ,DIRECTOR_LESSON_STALE_DAYS="30"):
            self.assertEqual(self.row()["state"],"active")
        with patch.dict(os.environ,DIRECTOR_LESSON_STALE_DAYS="1"):
            self.assertEqual(self.row()["state"],"stale")
        # 0, negative, non-numeric and empty fall back to the default of 7.
        for value in ("0","-1","abc",""," 2x","1.5"):
            with patch.dict(os.environ,DIRECTOR_LESSON_STALE_DAYS=value):
                self.assertEqual(outcomes.stale_after_days(),7,value)
                self.assertEqual(self.row()["state"],"stale",value)
        # The env window applies to an injected now too: 10 days old, window 30 -> active at +10d.
        with patch.dict(os.environ,DIRECTOR_LESSON_STALE_DAYS="30"):
            at=datetime.now(timezone.utc)
            self.assertEqual(self.row(now=at)["state"],"active")
            self.assertEqual(self.row(now=at+timedelta(days=31))["state"],"stale")


if __name__=="__main__":
    unittest.main()
