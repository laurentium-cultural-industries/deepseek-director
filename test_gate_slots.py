"""Gate slots queue heavy gates instead of running them all at once. Local files only."""
import contextlib, io, os, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch
import receipts


class GateSlots(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)/".gate-slots"

    def test_unset_and_zero_keep_gates_unlimited(self):
        for value in (None,"0"):
            with patch.dict(os.environ):
                os.environ.pop("DIRECTOR_GATE_SLOTS",None)
                if value is not None: os.environ["DIRECTOR_GATE_SLOTS"]=value
                with receipts.gate_slot(self.root), receipts.gate_slot(self.root):
                    pass
        self.assertFalse(self.root.exists())

    def test_rejects_a_bad_count(self):
        with patch.dict(os.environ,{"DIRECTOR_GATE_SLOTS":"two"}):
            with self.assertRaisesRegex(ValueError,"DIRECTOR_GATE_SLOTS"):
                with receipts.gate_slot(self.root): pass

    def test_second_gate_waits_for_the_only_slot(self):
        order=[]
        err=io.StringIO()
        with patch.dict(os.environ,{"DIRECTOR_GATE_SLOTS":"1"}):
            def second():
                with contextlib.redirect_stderr(err), receipts.gate_slot(self.root):
                    order.append("second")
            with receipts.gate_slot(self.root):
                worker=threading.Thread(target=second)
                worker.start()
                time.sleep(0.6)
                order.append("first done")
            worker.join(5)
        self.assertEqual(order,["first done","second"])
        self.assertIn("waiting for a gate slot (1 of 1 busy)",err.getvalue())


if __name__=="__main__":
    unittest.main()
