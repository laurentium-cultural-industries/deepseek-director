"""Run locally with python -B -m unittest test_continuity."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import proof


class ContinuityTests(unittest.TestCase):
    def test_hold_edges_and_exemptions(self):
        base = "aaabcdddddeff"
        errors = [0 if a == b else 8 for a, b in zip(base, base[1:])]
        self.assertEqual(proof.continuity(base, errors, 2, max_hold=2)["exact_holds"],
                         dict(count=3, longest_inclusive=[[5, 9], [0, 2], [11, 12]], exceeding_limit=2))
        detail = proof.continuity(base, errors, 2, [[5, 9]], 3)
        self.assertEqual(detail["exact_holds"]["longest_inclusive"], [[0, 2], [11, 12]])
        self.assertEqual(detail["exact_holds"]["exceeding_limit"], 0)
        with self.assertRaises(ValueError):
            proof.continuity(base, errors, 2, [[11, 13]])

    def test_quiet_runs_are_advisory(self):
        # Small changes, an exact hold and a second quiet run interrupted by a cut.
        base = "abcdef" + "g"*10 + "hijklmn"
        errors = [0.2]*5 + [2] + [0]*9 + [3] + [0.1]*6
        report = proof.continuity(base, errors, 1, max_hold=10)
        self.assertEqual(report["near_static"]["longest_inclusive"], [[16, 22], [0, 5]])
        self.assertEqual(report["exact_holds"]["longest_inclusive"], [[6, 15]])
        self.assertEqual(report["exact_holds"]["exceeding_limit"], 0)
        report = proof.continuity(base, errors, 1, [[1, 4], [6, 15]], 1)
        self.assertEqual(report["near_static"]["longest_inclusive"], [[16, 22]])
        self.assertEqual(report["exact_holds"]["count"], 0)

    def test_jump_uses_local_edges_and_bounded_evidence(self):
        base = "aabb"*50
        errors = [1]*8 + [100]*(len(base)-17) + [1]*8
        report = proof.continuity(base, errors, 5, max_hold=1)
        self.assertEqual(report["exact_holds"]["exceeding_limit"], 100)
        self.assertEqual(len(report["exact_holds"]["longest_inclusive"]), 8)
        self.assertEqual(report["seam"], dict(from_frame=199, to_frame=0, edge_median=1,
                                             limit_mae=4, outlier=True, rgb_mae=5))
        self.assertFalse(proof.continuity("abc", [0, 0], .5)["seam"]["outlier"])
        self.assertIsNone(proof.continuity("a", [], 0)["seam"]["outlier"])
        with self.assertRaises(ValueError):
            proof.continuity("ab", [], 0)

    def test_invalid_flags(self):
        for flags in (["--max-hold-frames", "0"], ["--allow-hold", "-1-2"],
                      ["--allow-hold", "2-2"], ["--allow-hold", "4-3"],
                      ["--allow-hold", "1-2"]*17):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                proof.main(["x", "--preset", "free", "--out", "unused", *flags])

    def test_real_cut_and_planned_hold(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            film = root / "two shots.mp4"
            # Six identical black frames followed by six identical white frames.
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "lavfi", "-i",
                            "color=black:s=96x54:r=30:d=0.2[a];color=white:s=96x54:r=30:d=0.2[b];"
                            "[a][b]concat=n=2:v=1:a=0", "-c:v", "libx264", "-qp", "0", str(film)],
                           check=True)

            def check(name, *options):
                out = root / name
                with contextlib.redirect_stdout(io.StringIO()):
                    rc = proof.main([str(film), "--preset", "free", "--out", str(out), *options])
                report = json.loads((out / "proof.json").read_text())
                self.assertEqual(rc, int(not report["ok"]))
                return report

            self.assertNotIn("continuity", check("original"))
            advice = check("advice", "--continuity")
            self.assertTrue(advice["ok"], advice["failures"])
            self.assertEqual(advice["sheets"]["seam.png"], [10, 11, 0, 1])
            self.assertTrue((root / "advice" / "continuity.png").is_file())
            self.assertTrue(advice["continuity"]["seam"]["outlier"])
            self.assertEqual(advice["continuity"]["exact_holds"]["longest_inclusive"], [[0, 5], [6, 11]])
            strict = check("strict", "--loop", "--max-hold-frames", "5")
            self.assertEqual(len(strict["failures"]), 2)
            self.assertEqual(strict["continuity"]["exact_holds"]["exceeding_limit"], 2)
            exempt = check("allowed", "--max-hold-frames", "1", "--allow-hold", "0-5", "--allow-hold", "6-11")
            self.assertTrue(exempt["ok"], exempt["failures"])
            self.assertEqual(exempt["continuity"]["exact_holds"]["count"], 0)


if __name__ == "__main__":
    unittest.main()
