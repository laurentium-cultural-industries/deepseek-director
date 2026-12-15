"""Small offline FFmpeg fixtures. Do not run a model or modify any project."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import footage


class Footage(unittest.TestCase):
    def test_shot_detection_and_comparison(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            a, b = d/"a.mkv", d/"b.mkv"
            for file, end in ((a, "white"), (b, "black")):
                footage.proof.run("ffmpeg", "-v", "error", "-n", "-f", "lavfi", "-i",
                                  f"color=black:size=128x72:r=8:d=1[b];color={end}:size=128x72:r=8:d=1[w];[b][w]concat=n=2:v=1:a=0",
                                  "-c:v", "ffv1", file)
            cut = footage.shots(a, d/"cuts")
            self.assertEqual(cut["preview_frames"], [8])
            self.assertEqual(footage.shots(b, d/"steady")["cut_candidates"], [])
            self.assertAlmostEqual(footage.compare(a,a,d/"same", 1)["mean_ssim"], 1.)
            report = footage.compare(a,b,d/"diff", 2)
            self.assertLess(report["mean_ssim"], .9)
            self.assertTrue(all(i["frame"] >= 8 for i in report["lowest"]))
            for path in ["same", "diff", "cuts", "steady"]:
                self.assertTrue((d/path/"review.png").is_file())
            with self.assertRaises(FileExistsError):
                footage.shots(a, d/"cuts")


if __name__ == "__main__":
    unittest.main()

