"""Run locally with python -B -m unittest test_proof. No network or model access."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import proof


class ProofTests(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual(proof.differences([1,2,3,4,5], [0,3,3,7]), [[0,1],[3,4]])
        self.assertEqual(proof.differences([0], [0,1]), [[1,1]])

    def test_samples(self):
        ids, groups = proof.sample_ids("one-turn", 2700)
        self.assertTrue({0, 120, 345, 2640, 2699}.issubset(ids))
        self.assertEqual(len(groups), 10)
        ids, _ = proof.sample_ids("demo04", 900)
        self.assertTrue({405, 486, 494, 495, 539, 540, 719, 720, 855, 856}.issubset(ids))

    def test_bad_input(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as t:
            d = Path(t)
            path = d / "invalid.mp4"
            path.write_bytes(b"not a movie")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(proof.main([str(path), "--preset", "free", "--out", str(d / "bad")]), 1)
            r = json.loads((d / "bad" / "proof.json").read_text())
            self.assertFalse(r["ok"])
            self.assertTrue(r["failures"])

    def test_short_cuts(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as t:
            d = Path(t)
            for colour in ("red", "blue"):
                subprocess.run(["ffmpeg","-v","error","-n","-f","lavfi","-i",
                                f"color={colour}:size=96x54:rate=30:duration=0.2",
                                "-c:v","libx264",str(d / (colour+".mp4"))],check=True)
            shutil.copyfile(d / "red.mp4", d / "copy.mp4")

            def check(name, preset, *opts):
                out = d / name
                with contextlib.redirect_stdout(io.StringIO()):
                    result = proof.main([str(d / "red.mp4"),"--out",str(out),"--preset",preset,*opts])
                r = json.loads((out / "proof.json").read_text())
                self.assertEqual(result, int(not r["ok"]))
                return r

            self.assertTrue(check("yes","free","--compare",str(d / "copy.mp4"))["ok"])
            self.assertFalse(check("no","one-turn")["ok"])
            r = check("compare","free","--compare",str(d / "blue.mp4"))
            self.assertFalse(r["ok"])
            self.assertEqual(r["compare"]["mismatch_ranges_inclusive"], [[0,5]])
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                check("yes","free")


if __name__ == "__main__":
    unittest.main()
