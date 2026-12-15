"""Synthetic fixtures only. Run with python -B -m unittest test_telemetry."""
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from telemetry import summary


OPEN = [dict(type="mdl", event="start", at="2026-01-01T00:00:00+00:00"),
        dict(type="session", sessionId="lead")]
FINAL = dict(type="final", sessionId="lead", reason={"kind": "completed"}, text="private")
EXIT = dict(type="mdl", event="exit", code=0, at="2026-01-01T00:00:10+00:00")
RESUME = [dict(OPEN[0], event="resume"), OPEN[1]]
STEP = dict(type="status", phase="step_end", turn=1, step=1,
            usage=dict(inputTokens=12, cacheReadTokens=88, cacheWriteTokens=0, outputTokens=15))


class TestSummary(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.run_dir = p = Path(temp.name)
        for sub in ("requests", "responses"):
            (p / sub).mkdir()
        (p / "meta.json").write_text('{"harness":"dsh","session":"lead"}')
        (p / "result.md").write_text("Report")
        (p / "status").write_text("done")

    def read(self, *events):
        with (self.run_dir / "events.jsonl").open("w", encoding="utf-8") as handle:
            for event in events:
                print(event if isinstance(event, str) else json.dumps(event), file=handle)
        return summary(self.run_dir)

    def test_accounting_and_privacy(self):
        second = dict(STEP, step=2, usage=dict(STEP["usage"], cacheReadTokens=8))
        got = self.read(*OPEN, dict(type="thinking", text="private"), STEP, second, FINAL, EXIT)
        self.assertTrue(got["eligible"], got["reasons"])
        self.assertEqual(got["thinking_blocks"], 1)
        self.assertNotIn("private", json.dumps(got))
        self.assertEqual(got["usage"]["cacheHitRate"], 96 / 120)
        self.assertEqual(got["usage"]["outputTokens"], 30)
        self.assertEqual(got["session"], "lead")

    def test_missing_usage_stays_unknown(self):
        got = self.read(*OPEN, STEP, dict(type="status", phase="step_end"), FINAL, EXIT)
        self.assertIsNone(got["usage"]["cacheHitRate"])
        self.assertIsNone(got["usage"]["inputTokens"])
        self.assertEqual(got["usage"]["samples"], 1)

    def test_context_is_last_step_input_only(self):
        with patch.dict(os.environ):
            os.environ.pop("DIRECTOR_CONTEXT_WARN_TOKENS", None)
            heavy = dict(STEP, usage=dict(inputTokens=2000, cacheReadTokens=117000,
                                          cacheWriteTokens=1000, outputTokens=30000))
            got = self.read(*OPEN, STEP, heavy, FINAL, EXIT)
            self.assertTrue(got["eligible"])
            self.assertEqual(got["context"], dict(input_tokens=120000, warn_tokens=120000, warning=True))
            self.assertTrue(any("Keep this session" in a for a in got["advice"]))
            got = self.read(*OPEN, heavy, STEP, dict(type="status", phase="step_start"))
            self.assertFalse(got["context"]["warning"])
            self.assertEqual(got["context"]["input_tokens"], 100)
            self.assertEqual(got["usage"]["inputTokens"], 2012)
            got = self.read(*OPEN, heavy, EXIT, *RESUME)
            self.assertIsNone(got["context"]["input_tokens"])
            self.assertIsNone(got["context"]["warning"])
            got = self.read(*OPEN, heavy, EXIT, *RESUME, STEP)
            self.assertEqual(got["context"]["input_tokens"], 100)

    def test_context_partial_or_truncated_step(self):
        for step in [dict(type="status", phase="step_end"),dict(STEP, truncated=True),
                     dict(STEP, usage=dict(inputTokens=4, cacheReadTokens=10)),
                     dict(STEP, usage=dict(STEP["usage"], cacheWriteTokens=-1))]:
            info = self.read(*OPEN, STEP, step)["context"]
            self.assertIsNone(info["input_tokens"])
            self.assertIsNone(info["warning"])

    def test_bad_context_threshold_cannot_break_review(self):
        for value in ("0", "-1", "abc", "0.5", " "):
            with patch.dict(os.environ, DIRECTOR_CONTEXT_WARN_TOKENS=value):
                got = self.read(*OPEN, STEP, FINAL, EXIT)
                self.assertTrue(got["eligible"])
                self.assertEqual(got["context"]["warn_tokens"],120000)
                self.assertIn("Invalid DIRECTOR_CONTEXT_WARN_TOKENS",got["advice"][-1])

    def test_only_latest_cycle(self):
        got = self.read(*OPEN, FINAL, EXIT, *RESUME, EXIT)
        self.assertEqual(got["cycles"], 2)
        self.assertFalse(got["eligible"])
        got = self.read(*OPEN, EXIT, *RESUME, FINAL, EXIT)
        self.assertTrue(got["eligible"], got["reasons"])

    def test_interrupted_stopped_and_failed(self):
        for tail in ([EXIT], [FINAL], [FINAL, dict(EXIT, code=1)],
                     [dict(FINAL, reason=None), EXIT], [dict(FINAL, reason={"kind":"aborted"}), EXIT],
                     [dict(type="error"), FINAL, EXIT]):
            self.assertFalse(self.read(*OPEN, *tail)["eligible"])
        for state in ("queued", "running", "stopped", "failed"):
            (self.run_dir / "status").write_text(state)
            got = self.read(*OPEN, FINAL, EXIT)
            self.assertFalse(got["eligible"])
            self.assertEqual(got["stopped"], state == "stopped")

    def test_identity_and_order(self):
        for events in ([*OPEN, dict(FINAL, sessionId="other"), EXIT],
                       [*OPEN, EXIT, *RESUME[:1], dict(OPEN[1], sessionId="other"), FINAL, EXIT],
                       [*OPEN, FINAL, FINAL, EXIT], [*OPEN, FINAL, EXIT, STEP],
                       [*OPEN, '{"type":"text","type":"text"}', FINAL, EXIT],
                       [*OPEN, "{", FINAL, EXIT], [*OPEN, dict(STEP, usage={"inputTokens": -3}), FINAL, EXIT]):
            self.assertFalse(self.read(*events)["eligible"])
        (self.run_dir / "meta.json").write_text('{"harness":"dsh","session":"wrong"}')
        self.assertFalse(self.read(*OPEN, FINAL, EXIT)["eligible"])

    def test_relay(self):
        (self.run_dir / "requests" / "7.json").write_text('{"kind":"approval","question":"private"}')
        got = self.read(*OPEN, FINAL, EXIT)
        self.assertEqual(got["pending"], ["7"])
        self.assertFalse(got["eligible"])
        reply = self.run_dir / "responses" / "7.json"
        reply.write_text("{")
        self.assertFalse(self.read(*OPEN, FINAL, EXIT)["eligible"])
        reply.write_text('{"answer":"no","why":"private"}')
        self.assertTrue(self.read(*OPEN, FINAL, EXIT)["eligible"])

    def test_empty_missing_and_stale_result(self):
        result = self.run_dir / "result.md"
        os.utime(result, (1, 1))
        self.assertFalse(self.read(*OPEN, FINAL, EXIT)["eligible"])
        result.write_text(" \n")
        self.assertFalse(self.read(*OPEN, FINAL, EXIT)["eligible"])
        result.unlink()
        self.assertFalse(self.read(*OPEN, FINAL, EXIT)["eligible"])

    def test_repeat_and_wait(self):
        calls = [dict(type="tool_call", callId=str(i), tool="bash",
                      input={"command":"private", "description":str(i)}) for i in range(3)]
        got = self.read(*OPEN, *calls)
        self.assertEqual(got["repeats"], 3)
        self.assertEqual(got["tool_counts"], {"bash": 3})
        self.assertNotIn("private", json.dumps(got))
        got = self.read(*OPEN, *calls, dict(type="tool_call", tool="wait_agent", input={}),
                        dict(type="tool_result", status="error", result="private"))
        self.assertEqual(got["repeats"], 0)
        self.assertEqual(got["peak_repeats"], 3)
        self.assertEqual(got["tool_errors"], 1)


if __name__ == "__main__":
    unittest.main()
