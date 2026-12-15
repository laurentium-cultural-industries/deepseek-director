"""Offline verification for pinned skill trees. No network or third-party code."""
import json
from pathlib import Path
import tempfile
import unittest
import packs


class SkillPacks(unittest.TestCase):
    def test_names(self):
        for path in ("../outside", "a//x", "a/./x", "/outside", "a/..", "D:/file", r"a\b"):
            with self.assertRaises(ValueError):
                packs.safe(path)
        self.assertEqual(packs.safe("a/ref.md").as_posix(), "a/ref.md")

    def test_hash_detects_change_without_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "skill/SKILL.md"
            path.parent.mkdir()
            path.write_bytes(b"abc")
            lock = {"sources": [{"skills": ["skill"]}], "manifest": packs.manifest(root)}
            self.assertEqual(packs.inspect(root, lock)["files"], 1)
            path.write_bytes(b"abd")
            with self.assertRaises(ValueError):
                packs.install(root, lock)
            self.assertEqual(path.read_bytes(), b"abd")

    def test_addition_or_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before = packs.manifest(root)
            (root / "ref.md").write_bytes(b"")
            self.assertNotEqual(before, packs.manifest(root))
            with self.assertRaises(ValueError):
                packs.inspect(root, {"sources": [{"skills": ["absent"]}]})

    @unittest.skipUnless(packs.TARGET.exists(), "run packs.py --install for actual-tree check")
    def test_staged_resources(self):
        lock = json.loads(packs.LOCK.read_text(encoding="utf-8-sig"))
        self.assertEqual(packs.inspect(packs.TARGET, lock), lock["manifest"])
        for name in (
            "hyperframes/scripts/plugin-cli.mjs",
            "hyperframes/references/plugin-installation.md",
            "reverse-any-video/references/animated.md",
            "reverse-any-video/references/match.md",
            "reverse-any-video/references/people.md",
            "reverse-any-video/references/start.md",
            "remotion-best-practices/remotion-markup/compositions.md",
            "remotion-markup/connected-compositions.md",
            "remotion-elements/SKILL.md",
            "ffmpeg/references/probe-fields.md",
            "ffmpeg/scripts/probe_media.py",
        ):
            self.assertGreater((packs.TARGET / name).stat().st_size, 0, name)


if __name__ == "__main__":
    unittest.main()
