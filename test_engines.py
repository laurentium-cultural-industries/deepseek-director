import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import engines

class RenderTests(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.root=Path(self.d.name)
    def test_non_overwrite(self):
        existing=self.root/"movie.mp4"
        existing.write_bytes(b"before")
        with self.assertRaises(ValueError):
            engines.render("remotion",existing)
        self.assertEqual(existing.read_bytes(),b"before")
    def test_reverse_failed_diff(self):
        source=self.root/"original.mp4"
        source.touch()
        out=self.root/"analysis"
        calls=[]
        def execute(args,cwd,log,allow=False):
            calls.append(args[2])
            engines.dump(log,{"ok":True})
            return int(args[2]=="diff")
        with patch.object(engines,"info",return_value={"path":"dummy","version":"test"}), patch.object(engines,"run",side_effect=execute):
            result=engines.reverse(source,out,source)
        self.assertFalse(result["ok"])
        self.assertEqual(calls,["measure"]*4+["diff"])
        self.assertEqual(json.loads((out/"analysis.json").read_text())["diff_exit"],1)
    def test_source_required(self):
        with patch.object(engines,"info",return_value={"path":"dummy","version":"test"}):
            with self.assertRaises(ValueError):
                engines.render("hyperframes",self.root/"a.mp4",self.root)
            with self.assertRaises(ValueError):
                engines.render("remotion",self.root/"b.mp4",self.root)
    def test_assets(self):
        with patch.object(engines,"NM",self.root):
            for path in ["gsap/dist/gsap.min.js","@fontsource-variable/geist/files/geist-latin-wght-normal.woff2"]:
                p=self.root/path
                p.parent.mkdir(parents=True,exist_ok=True)
                p.touch()
            dest=engines.stage(self.root/"sample","hyperframes")
            self.assertIn("phasePortrait",(dest/"phase.js").read_text(encoding="utf-8"))
            self.assertIn('data-duration="4"',(dest/"index.html").read_text(encoding="utf-8"))
            self.assertIn("durationInFrames={120}",engines.stage(self.root/"react","remotion").read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
