"""Synthetic-only. Run python -B test_scale.py --benchmark 2000 to count real file reads."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
from time import perf_counter
import unittest
from unittest.mock import patch

import learn
import outcomes
from receipts import digest, read, write
from relevance import select


def fixture(root, count):
    # Shared trial evidence is intentional. A hit still incurs all receipt checks.
    review = root/"trial"/"reviews"/"1.json"
    gate = root/"trial"/"checks"/"shape"/"1"/"receipt.json"
    gate.parent.mkdir(parents=True)
    review.parent.mkdir()
    write(gate, {"code":0})
    write(review, dict(decision="accept",opened=True,gates={"shape":digest(gate)}))
    evidence = digest(review)
    for i in range(count):
        key = f"lesson-{i:020x}"
        folder = root/".learning"/key
        folder.mkdir(parents=True)
        # One direct match. Half the distractors are wrong-lane hits, the others
        # have a shared keyword in their history but no direct rule match.
        lane = "motion" if i%2 == 0 else "code"
        rule = "Keep the aperture centred" if i==0 else (
            f"Preserve aperture {i}" if i%2 else f"Check caption legibility {i}")
        write(folder/"manifest.json", dict(id=key, lane=lane, source="fixture", rule=rule,
              counterexample="When the artwork is intentionally cropped", keywords="aperture history"))
        (folder/"SKILL.md").write_text("test")
        write(folder/"change-00000001.json", dict(decision="approve", exception_checked=True,
              at="2026-12-15", holdout="trial", evidence=evidence, skill=digest(folder/"SKILL.md"),
              manifest=digest(folder/"manifest.json")))
    return root/".learning"/("lesson-"+"0"*20)


def measured(fn):
    counts = Counter()
    original_open, original_stat = Path.open, Path.stat
    def opened(p,*args,**kwargs):
        f = original_open(p,*args,**kwargs)
        if "r" in f.mode:
            counts["reads"] += 1
            counts[p.name] += 1
        return f
    def stat(p,*args,**kwargs):
        if p.name == "manifest.json":
            counts["manifest_stats"] += 1
        return original_stat(p,*args,**kwargs)
    with patch.object(Path,"open",opened), patch.object(Path,"stat",stat):
        start = perf_counter()
        rows = fn()
    return rows, dict(counts,ms=round((perf_counter()-start)*1000,2))


def benchmark(n):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        fixture(root,n)
        query=lambda: select("aperture","motion",base=root)
        cold,before = measured(query)
        _,build = measured(lambda:learn.index(base=root))
        warm,after = measured(query)
        empty,miss = measured(lambda:select("quaternion","motion",base=root))
        assert len(cold)==1 and warm==cold and not empty
        return dict(synthetic_lessons=n,unindexed=before,build=build,indexed=after,miss=miss)


class IndexedRecall(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.lesson=fixture(self.root,16)
        self.cache=self.lesson.parent/learn._INDEX

    def query(self):
        return select("aperture","motion",base=self.root)

    def test_skip_unrelated_and_legacy_fallback(self):
        cold=self.query()
        self.assertEqual(len(cold),1)
        self.assertFalse(self.cache.exists())
        self.assertEqual(learn.index(base=self.root),{"indexed":16})
        self.assertNotIn("aperture",self.cache.read_text())
        hits,count=measured(self.query)
        self.assertEqual(hits,cold)
        self.assertEqual(count["manifest.json"],1)
        self.assertEqual(count["receipt.json"],1)
        self.assertEqual(count["SKILL.md"],1)
        self.assertEqual(count["change-00000001.json"],1)
        self.assertTrue(learn.recall("history","motion",base=self.root))
        self.assertFalse(select("history","motion",base=self.root))
        self.cache.write_text("{broken")
        self.assertEqual(self.query(),cold)

    def test_live_approval_and_evidence(self):
        learn.index(base=self.root)
        self.assertTrue(self.query())
        gate=self.root/"trial"/"checks"/"shape"/"1"/"receipt.json"
        original=gate.read_bytes()
        gate.write_bytes(b"changed")
        self.assertFalse(self.query())
        gate.write_bytes(original)
        self.assertTrue(self.query())
        write(self.lesson/"change-00000002.json",dict(decision="rollback"))
        self.assertFalse(self.query())

    def test_changed_manifest_and_forged_hint(self):
        learn.index(base=self.root)
        original=read(self.cache)
        hint=original[self.lesson.name]
        hint["rule"]=learn._terms("quaternion")
        self.cache.write_text(json.dumps(original))
        self.assertFalse(select("quaternion","motion",base=self.root))
        learn.index(base=self.root)
        self.assertTrue(self.query())
        path=self.lesson/"manifest.json"
        path.write_text(json.dumps(dict(read(path),rule="Check the seam and edges")))
        self.assertFalse(select("seam","motion",base=self.root))
        approval=self.lesson/"change-00000001.json"
        approval.write_text(json.dumps(dict(read(approval),manifest=digest(path))))
        self.assertTrue(select("seam","motion",base=self.root))

    def test_new_lesson_discovered_without_reindexing(self):
        learn.index(base=self.root)
        self.lesson.rename(self.lesson.with_name("archived"))
        self.assertFalse(self.query())
        key="lesson-"+20*"f"
        new=self.lesson.with_name(key)
        self.lesson.with_name("archived").rename(new)
        path=new/"manifest.json"
        path.write_text(json.dumps(dict(read(path),id=key)))
        approval=new/"change-00000001.json"
        approval.write_text(json.dumps(dict(read(approval),manifest=digest(path))))
        self.assertEqual(self.query()[0]["id"],key)


class DerivedStates(unittest.TestCase):
    """Lesson-state derivation stays pure in memory and linear in the vault."""

    def test_report_states_on_synthetic_vault_stay_linear(self):
        # The shared fixture rules differ only by a number, which relevance._terms drops,
        # so same-lane rules in the fixture overlap: older ones derive as superseded.
        for n in (16, 48):
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                fixture(root,n)
                rows,counts=measured(lambda:outcomes.report(root,limit=32))
                self.assertEqual(rows["total"],n)
                self.assertEqual(rows["skipped_records"],0)
                by_id={r["id"]:r for r in rows["lessons"]}
                self.assertEqual(len(by_id),min(n,32))
                self.assertEqual(len({r["id"] for r in rows["lessons"]}),min(n,32))
                for row in rows["lessons"]:
                    self.assertIn(row["state"],("active","superseded"))
                    if row["state"]=="superseded":
                        self.assertRegex(row["superseded_by"],r"^lesson-[0-9a-f]{20}$")
                        if n<=32:
                            self.assertEqual(by_id[row["superseded_by"]]["lane"],row["lane"])
                    else:
                        self.assertNotIn("superseded_by",row)
                # One pass over the vault: three change reads, two manifest reads and one
                # skill read per lesson; state derivation adds no file reads.
                self.assertEqual(counts["change-00000001.json"],3*n)
                self.assertEqual(counts["manifest.json"],2*n)
                self.assertEqual(counts["SKILL.md"],n)
                self.assertNotIn("index.json",counts)

    def test_states_pure_in_memory_and_bounded_chain(self):
        self.root=Path("/nonexistent-vault")
        n=1000
        active={}
        for i in range(n):
            key=f"lesson-{i:020x}"
            active[key]=dict(id=key,lane="code",rule=f"Check the widget item {i}",
                             supersedes=f"lesson-{i-1:020x}" if i else None,
                             key=f"2026-01-01T00:00:00.{i:06d}+00:00")
        original=Path.open
        def no_reads(*args,**kwargs):
            raise AssertionError("state derivation must not read files")
        start=perf_counter()
        with patch.object(Path,"open",no_reads):
            states=outcomes._states(self.root,active)
        self.assertLess(perf_counter()-start,2.0)
        self.assertEqual(len(states),n)
        self.assertEqual(states[f"lesson-{0:020x}"],("superseded",f"lesson-{1:020x}"))
        self.assertEqual(states[f"lesson-{n-1:020x}"],("active",None))
        # A hand-edited cycle is reported deterministically instead of recursing forever.
        loop={f"lesson-{i:020x}":dict(id=f"lesson-{i:020x}",lane="code",rule=f"Rule {i}",
              supersedes=f"lesson-{(i+1)%2:020x}",key=f"2026-01-0{i+1}T00:00:00+00:00")
              for i in range(2)}
        self.assertEqual(outcomes._states(self.root,loop),
                         {f"lesson-{0:020x}":("superseded",f"lesson-{1:020x}"),
                          f"lesson-{1:020x}":("superseded",f"lesson-{0:020x}")})


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--benchmark":
        print(json.dumps(benchmark(int(sys.argv[2])),indent=2))
    else:
        unittest.main()
