"""Check that only bounded corrections for the exact movie can travel to a worker."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from receipts import digest
import screening
import steering


class Screening(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.movie=self.root/"clip.mp4"
        self.movie.write_bytes(b"clip")
        self.file=self.root/"notes.json"
        self.obj=dict(format=screening.FORMAT,source_sha256=digest(self.movie),frames=5,
                      notes=[dict(frame=4,note="Raise the baseline"),dict(frame=1,note="Soften  the  shadow")])

    def check(self):
        self.file.write_text(json.dumps(self.obj))
        with patch("proof.pts",return_value=[n/30 for n in range(5)]):
            return screening.import_notes(self.file,self.movie)

    def test_roundtrip(self):
        s=self.check()
        self.assertTrue(s.endswith("F0001  Soften the shadow\nF0004  Raise the baseline"))
        self.movie.write_bytes(b"revised")
        with self.assertRaisesRegex(ValueError,"Notes are for sha256 "+self.obj["source_sha256"][:12]+".* is "+digest(self.movie)[:12]):
            self.check()

    def test_wrong_counts_duplicates_and_invalid_text(self):
        self.obj["frames"]=6
        with self.assertRaisesRegex(ValueError,"Notes cover 6 frames but clip.mp4 decodes to 5 .*sha256 "+self.obj["source_sha256"][:12]):
            self.check()
        self.obj["frames"]=5
        for n,t in [(5,"ok"),(-1,"ok"),(True,"ok"),(1,"duplicate"),(3,"  "),(3,"长"*340)]:
            self.obj["notes"][0]=dict(frame=n,note=t)
            with self.assertRaises(ValueError):self.check()

    def test_filter_depth(self):
        expr=screening.selector(list(range(360)))
        self.assertEqual(expr.count('eq('),360)
        depth=peak=0
        for c in expr:
            depth+=(c=='(')-(c==')')
            peak=max(peak,depth)
        self.assertEqual(depth,0)
        self.assertLessEqual(peak,10)

    def test_sampling_retains_boundaries(self):
        span=dict(longest_inclusive=[[2,8],[500,620]])
        scan=dict(exact_holds=span,near_static=span)
        for n in (1,120,360):
            self.assertEqual(screening.choose(n,{}),list(range(n)))
        result=screening.choose(2700,scan)
        self.assertLessEqual(len(result),360)
        self.assertTrue({0,1,2,8,9,499,500,620,621,2698,2699}.issubset(result))
        self.assertEqual(result,sorted(set(result)))

    def test_only_current_note_is_reread(self):
        run=self.root/"native"
        run.mkdir()
        path=run/"STEER.md"
        path.write_bytes(b"old"*2000)
        for n in range(20):
            note="Next edit "+str(n)
            steering.replace(run,note)
        self.assertEqual(path.read_text(),"Next edit 19")
        self.assertFalse(steering.replace(run,note)["changed"])
        self.assertEqual(len(list((self.root/"steers").iterdir())),20)
        with self.assertRaises(ValueError):steering.replace(run,"长"*342)
        self.assertEqual(path.read_text(),"Next edit 19")
        steering.replace(run)
        self.assertEqual(path.read_bytes(),steering.EMPTY)

    def test_replacement_is_atomic(self):
        run=self.root/"native"
        run.mkdir()
        steering.replace(run,"original")
        with patch("steering.os.replace",side_effect=PermissionError):
            with self.assertRaises(OSError):steering.replace(run,"change")
        self.assertEqual((run/"STEER.md").read_text(),"original")
        self.assertFalse((self.root/"steer.lock").exists())
        self.assertEqual(len(list(run.iterdir())),1)
