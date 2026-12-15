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

    def test_pop_then_hold(self):
        steady=[0.3]*60
        popped=steady[:30]+[9.0,9.0,9.0,9.0]+steady[34:]
        base=[str(n) for n in range(61)]
        smooth=proof.continuity(base,steady,0.3,max_pop=20)["pops"]
        self.assertEqual(smooth["flagged"],[])
        r=proof.continuity(base,popped,0.3,max_pop=20)["pops"]
        self.assertEqual([h["frames"] for h in r["flagged"]],[[30,34]])
        self.assertEqual(r["worst"]["ratio"],30.0)
        self.assertEqual(proof.continuity(base,popped,0.3,max_pop=40)["pops"]["flagged"],[])
        self.assertNotIn("pops",proof.continuity(base,popped,0.3))
        with self.assertRaises(ValueError):
            proof.continuity(base[:20],steady[:19],0.3,max_pop=20)

    def test_max_pop_on_clips(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as t:
            d = Path(t)
            moves = {"smooth": "20+n", "pop": "20+n/4+if(lt(n\\,30)\\,0\\,if(lt(n\\,34)\\,25*(n-29)\\,100))"}
            for name, x in moves.items():
                subprocess.run(["ffmpeg","-v","error","-n","-f","lavfi","-i","color=c=0x101010:size=192x108:rate=30:duration=2",
                                "-f","lavfi","-i","color=c=white:size=24x48:rate=30:duration=2","-filter_complex",
                                f"[0][1]overlay=x='{x}':y=30:eval=frame,noise=alls=2:allf=t,format=yuv420p",
                                "-c:v","libx264",str(d / (name+".mp4"))],check=True)
                with contextlib.redirect_stdout(io.StringIO()):
                    code = proof.main([str(d / (name+".mp4")),"--preset","free","--out",str(d / name),"--max-pop","20"])
                r = json.loads((d / name / "proof.json").read_text())
                self.assertEqual(code, int(name == "pop"))
                self.assertEqual(len(r["continuity"]["pops"]["flagged"]), int(name == "pop"))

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
