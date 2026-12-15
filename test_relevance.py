"""Fixture vaults for the bounded automatic recall path. No model or service."""
import tempfile
import unittest
from pathlib import Path

from receipts import write, digest
from relevance import select


class RelevanceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.n = 0
        self.review=self.base/"private-holdout"/"reviews"/"1.json"
        self.review.parent.mkdir(parents=True)
        write(self.review, dict(decision="accept", opened=True))

    def add(self, rule, exception="Unless explicitly requested", *, checked=True):
        self.n += 1
        key = f"lesson-{self.n:020x}"
        folder = self.base / ".learning" / key
        folder.mkdir(parents=True)
        write(folder / "manifest.json", dict(id=key, lane="motion", source="private-source",
              keywords="design build private-needle", rule=rule, counterexample=exception))
        (folder / "SKILL.md").write_text("private-details")
        write(folder / "change-00000001.json",
              dict(decision="approve", exception_checked=checked, at="2026-12-15",
                   holdout="private-holdout", evidence=digest(self.review), skill=digest(folder / "SKILL.md"),
                   manifest=digest(folder / "manifest.json")))
        return folder

    def find(self, query, limit=2):
        return select(query, "motion", base=self.base, limit=limit)

    def test_long_rule_requires_two_distinct_terms(self):
        self.add("Snap timing cues onto distinct frame slots before counting unique positions")
        self.assertFalse(self.find("frame frame"))
        self.assertEqual(len(self.find("frame slots")), 1)

    def test_exact_shape_and_isolation(self):
        folder = self.add("Align the baseline", "When the baseline is intentionally staggered")
        self.assertEqual(self.find("fix baseline"), [
            dict(id=folder.name, rule="Align the baseline",
                 counterexample="When the baseline is intentionally staggered")])
        self.assertFalse(select("baseline", "code", base=self.base))
        self.assertFalse(select("baseline", "motion", base=self.base / "empty"))
        self.assertFalse(self.find("baseline", limit=0))

    def test_broad_and_historical_matches_omitted(self):
        self.add("Keep the design consistent")
        self.add("Align the baseline")
        self.assertFalse(self.find("Build a design and fix the page"))
        self.assertFalse(self.find("fix design for a typography gallery"))
        self.assertFalse(self.find("needle"))

    def test_unicode_and_ranking(self):
        self.add("Разведите дорожки")
        self.add("Проверьте дорожки титров")
        self.add("Склейте дорожки звука")
        self.assertEqual(self.find("ДОРОЖКИ ТИТРОВ", 1)[0]["rule"], "Проверьте дорожки титров")
        self.assertEqual(len(self.find("дорожки", 100)), 2)
        self.add("镜头 转场")
        self.assertEqual(self.find("镜头")[0]["rule"], "镜头 转场")

    def test_collapsing_variants_and_simple_opposites(self):
        self.add("Enable aperture blur")
        self.add("Always enable aperture blur.")
        self.assertEqual(len(self.find("aperture blur")), 1)
        self.add("Disable aperture blur")
        self.assertFalse(self.find("aperture blur"))

    def test_malformed_pairs_and_unconfirmed_exception(self):
        self.add("Preserve grain", checked=False)
        self.add("Hold grain", "hold grain")
        self.add("Keep grain", "   ")
        self.add("Blur grain", "x"*281)
        self.assertFalse(self.find("grain"))

    def test_manifest_skill_and_rollback(self):
        (self.add("Render grain") / "manifest.json").write_text("{}")
        (self.add("Fade grain") / "SKILL.md").write_text("changed")
        write(self.add("Blend grain") / "change-00000002.json", dict(decision="rollback"))
        self.assertFalse(self.find("grain"))


if __name__ == "__main__":
    unittest.main()
