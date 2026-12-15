"""Run python -B -m unittest test_index. Local fixtures never modify the library."""
import json
from pathlib import Path
import tempfile
import unittest

import library_index as lib


class Lookup(unittest.TestCase):
    def setUp(self):
        work = Path(__file__).parent / "examples/lookup"
        work.mkdir(parents=True, exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=work)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.comp = self.root / "components/sim-koi-orbit"
        self.comp.mkdir(parents=True)
        (self.comp / "component.json").write_text(json.dumps({
            "name": "sim-koi-orbit", "title": "Koi orbit", "tags": ["simulation"],
            "description": "Circular movement", "preview": {"poster": "poster.png"}
        }), encoding="utf-8")
        (self.root / "CATALOGUE.md").write_text(
            "| [sim-koi-orbit](components/sim-koi-orbit/) | film | carp | y | prototype | - |\n",
            encoding="utf-8")
        (self.root / "refs").mkdir()
        self.refs = self.root / "refs/refs.json"
        self.refs.write_text(json.dumps([
            {"slug": "flux-koi", "tags": {"technique": ["koi", "grain"]}, "title": "Koi",
             "source_msg": "hiddenphrase", "thumb": "missing.jpg"},
            {"slug": "lexi-1318-video-07", "title": "Koi"},
            {"slug": "lexi-1318-personal-stills", "title": "Koi"}
        ]), encoding="utf-8")

    def test_coverage(self):
        for query in ("KOI", "кои", "锦鲤", "錦鯉"):
            result = lib.search(self.root, query)
            self.assertEqual({r["id"] for r in result}, {"sim-koi-orbit", "flux-koi"})
            for r in result:
                self.assertEqual(set(r), {"id", "path", "summary", "kind", "score"})
                self.assertTrue((self.root / r["path"]).is_file())
                self.assertFalse(Path(r["path"]).is_absolute())

    def test_catalogue_and_nested_tags(self):
        self.assertEqual(lib.search(self.root, "prototype")[0]["kind"], "component")
        self.assertEqual(lib.search(self.root, "зерно")[0]["kind"], "ref")

    def test_boundaries(self):
        for q in ["", "unrelated", "hiddenphrase", "video-07", "personal-stills"]:
            self.assertEqual(lib.search(self.root, q), [])
        self.assertEqual(lib.search(self.root, "koi", 0), [])
        self.assertEqual(len(lib.search(self.root, "koi", 1)), 1)

    def test_real_poster_only(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("optional Pillow")
        output = self.root / "test.png"
        rows = lib._rank(self.root, "koi", 2)
        with self.assertRaises(ValueError):
            lib.sheet(self.root, rows, output)
        Image.new("RGB", (30, 20), "red").save(self.comp / "poster.png")
        lib.sheet(self.root, rows, output)
        with Image.open(output) as sheet:
            self.assertEqual(sheet.size, (424, 270))
            self.assertEqual(sheet.getpixel((212, 120)), (255, 0, 0))

    @unittest.skipUnless((lib.DEFAULT / "refs/refs.json").is_file(), "local collection unavailable")
    def test_actual_collection(self):
        rows = lib.search(lib.DEFAULT, "koi")
        self.assertEqual({r["kind"] for r in rows}, {"ref", "component"})
        self.assertIn("sim-koi-orbit", [r["id"] for r in rows])
        self.assertEqual(lib.search(lib.DEFAULT, "кои"), rows)
        self.assertEqual(lib.search(lib.DEFAULT, "锦鲤"), rows)
        self.assertTrue(all((lib.DEFAULT / r["path"]).is_file() for r in rows))
        self.assertFalse(lib.search(lib.DEFAULT, "video-07"))


if __name__ == "__main__":
    unittest.main()
