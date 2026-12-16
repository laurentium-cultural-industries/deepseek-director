"""Lead integration fixes: route capability flag, loop-section prompt, stale steering locks."""
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import native
import steering


class EffortFlag(unittest.TestCase):
    def cfg(self, **env):
        with patch.dict(os.environ, env, clear=False), patch("studio.extra_patch", return_value=""), \
             patch("creative_mcp.patch", return_value=""):
            os.environ.pop("DIRECTOR_DSH_AUTH", None) if "DIRECTOR_DSH_AUTH" not in env else None
            return native.config(focused=True)

    def test_named_routes_support_effort(self):
        for name, (api, url, key, effort) in native.ROUTES.items():
            self.assertIs(effort, True, name)
        with patch.dict(os.environ, {"DIRECTOR_MODEL": "anthropic:claude-sonnet-5-5"}):
            self.assertTrue(native.route()["supports_effort"])
            c = self.cfg(DIRECTOR_MODEL="anthropic:claude-sonnet-5-5")
            self.assertIn("reasoningEffort: high", c.split("- id: agent-default-model")[1].split("- id: llm-deepseek")[0])

    def test_gateway_omits_effort_by_default(self):
        env = dict(DIRECTOR_MODEL="gateway:qwen3:32b", DIRECTOR_MODEL_BASE_URL="http://127.0.0.1:11434/v1")
        for focused in (True, False):
            with patch.dict(os.environ, env), patch("studio.extra_patch", return_value=""), \
                 patch("creative_mcp.patch", return_value=""):
                c = native.config(focused=focused)
            default = c.split("- id: agent-default-model")[1].split("- id: llm-deepseek")[0]
            self.assertNotIn("reasoningEffort", default)
            self.assertNotIn("DIRECTOR_MODEL_SUPPORTS_EFFORT", c)

    def test_gateway_opt_in(self):
        env = dict(DIRECTOR_MODEL="gateway:qwen3:32b", DIRECTOR_MODEL_BASE_URL="http://127.0.0.1:11434/v1",
                   DIRECTOR_MODEL_SUPPORTS_EFFORT="1")
        with patch.dict(os.environ, env), patch("studio.extra_patch", return_value=""), \
             patch("creative_mcp.patch", return_value=""):
            self.assertTrue(native.route()["supports_effort"])
            c = native.config(focused=True)
        default = c.split("- id: agent-default-model")[1].split("- id: llm-deepseek")[0]
        self.assertIn("reasoningEffort: high", default)

    def test_invalid_opt_in_is_off(self):
        for value in ("", "0", "yes", "true", "2"):
            with patch.dict(os.environ, {"DIRECTOR_MODEL": "gateway:m",
                                         "DIRECTOR_MODEL_BASE_URL": "http://127.0.0.1:1/v1",
                                         "DIRECTOR_MODEL_SUPPORTS_EFFORT": value}):
                self.assertFalse(native.route()["supports_effort"], value)

    def test_validate_checks_only_the_session_block(self):
        # A realistic dump always carries llm-deepseek's own reasoningEffort (that block is not the
        # session model); only the agent-default-model block is governed by the route flag.
        rt = dict(provider="director-gateway", model="m", api="openai-completions", base_url="http://127.0.0.1:1/v1",
                  key_env="K", spec="director-gateway:m", supports_effort=False)
        prefix = b"mcp-lci-director agent-team m maxActiveSubagents defaultEnabled customSkillDirs\n"
        deepseek = b"- id: llm-deepseek\n  config:\n    reasoningEffort: max\n# == @deepseek-ai/dsh-base\n- id: jobs\n"
        def dump(effort):
            block = b"- id: agent-default-model\n  name: x\n  config:\n    provider: director-gateway\n    model: m\n"
            if effort: block += b"    reasoningEffort: max\n"
            return prefix + block + b"# == @deepseek-ai/dsh-base\n" + deepseek
        def result(stdout):
            return type("R", (), {"returncode": 0, "stdout": stdout, "stderr": b""})()
        def run_validate(rt, dumps, env=None):
            with tempfile.TemporaryDirectory() as t, patch.object(native, "route", return_value=rt), \
                 patch.object(native, "auth_mode", return_value="key"), \
                 patch.object(native, "config", return_value="[]"), \
                 patch.object(native, "runtime", return_value=(["dsh"], {})), \
                 patch.object(native, "VERSION", "0"), patch("subprocess.run") as run:
                run.side_effect = [result(b"0"), result(dumps)]
                return native.validate(Path(t), None)
        self.assertTrue(run_validate(rt, dump(False))["validated"])
        with self.assertRaises(ValueError):
            run_validate(rt, dump(True))  # effort on an incapable session model
        rt2 = dict(rt, supports_effort=True)
        self.assertTrue(run_validate(rt2, dump(True))["validated"])
        with self.assertRaises(ValueError):
            run_validate(rt2, dump(False))  # capable route but no effort where one is expected
        with self.assertRaises(ValueError):
            run_validate(rt, b"")
        with self.assertRaises(ValueError):
            run_validate(rt, prefix + deepseek)  # no agent-default-model block at all


class LoopSection(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.job = self.root / "state" / "job"
        self.run = self.job / "native"
        self.run.mkdir(parents=True)
        (self.run / "STEER.md").write_text("# Supervisor\n", encoding="utf8")
        (self.job / "brief.md").write_text("BRIEF BODY\n", encoding="utf8")
        self.lesson = "lesson-" + "a" * 20
        self.write_job(memory=dict(mode="auto", max_bytes=1024, bytes=140,
                                   lessons=[dict(id=self.lesson, rule="R", counterexample="C")]))

    def write_job(self, memory):
        (self.job / "job.json").write_text(json.dumps({
            "id": "job", "lane": "code", "attached": False, "memory": memory, "brief_hash": "0" * 64}),
            encoding="utf8")

    def test_loop_section_names_files_and_empty_correction(self):
        text = native.preview_loop_section(self.run)
        self.assertIn(str(self.job / "brief.md"), text)
        self.assertIn(str(self.run / "result.md"), text)
        self.assertIn("requests", text)
        self.assertIn("responses", text)
        self.assertIn("Latest correction: (none)", text)
        self.assertIn("Approved precedents already in the brief (140 bytes):", text)
        self.assertIn(json.dumps(dict(id=self.lesson, rule="R", counterexample="C"), separators=(",", ":")), text)

    def test_loop_section_reads_steer_and_message(self):
        steering.replace(self.run, "Fix the focus trap.")
        self.assertIn("Latest correction: Fix the focus trap.", native.preview_loop_section(self.run))
        text = native.preview_loop_section(self.run, msg="Resume with the narrow fix.")
        self.assertIn("Latest correction: Resume with the narrow fix.", text)
        self.assertNotIn("Fix the focus trap.", text)

    def test_no_precedents_without_lessons_or_bad_job(self):
        self.write_job(memory=dict(mode="off", max_bytes=1024, bytes=0, lessons=[]))
        self.assertNotIn("Approved precedents", native.preview_loop_section(self.run))
        (self.job / "job.json").write_text("{not json", encoding="utf8")
        self.assertNotIn("Approved precedents", native.preview_loop_section(self.run))

    def test_loop_section_stays_bounded(self):
        # The correction is bounded by steering's 1024-byte limit; the section adds only fixed text
        # (paths + instructions) and the frozen precedents already counted in the brief budget.
        long_message = "x" * 1000
        steering.replace(self.run, long_message)
        text = native.preview_loop_section(self.run, msg=long_message[:980])
        self.assertLessEqual(len(text.encode("utf8")), 980 + 700 + len(json.dumps(dict(id=self.lesson, rule="R", counterexample="C"), separators=(",", ":"))))


class StaleLocks(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.job = self.root / "state" / "job"
        self.run = self.job / "native"
        self.run.mkdir(parents=True)
        (self.run / "STEER.md").write_text("# Supervisor\n", encoding="utf8")
        self.lock = self.job / "steer.lock"

    def test_live_owner_blocks(self):
        self.lock.write_text(json.dumps({"pid": os.getpid(), "at": time.time()}))
        with self.assertRaises(ValueError) as err:
            steering.replace(self.run, "New correction")
        self.assertIn("Steering in progress", str(err.exception))
        self.assertEqual((self.run / "STEER.md").read_text(), "# Supervisor\n")

    def test_dead_pid_is_recovered(self):
        if os.name == "nt":
            self.skipTest("Windows pid probes are not used")
        self.lock.write_text(json.dumps({"pid": 2 ** 22 - 7, "at": time.time()}))
        result = steering.replace(self.run, "Recovered correction")
        self.assertTrue(result["changed"])
        self.assertEqual((self.run / "STEER.md").read_text(), "Recovered correction")
        self.assertFalse(self.lock.exists())
        self.assertFalse(Path(str(self.lock) + ".guard").exists())

    def test_fresh_empty_lock_blocks_writer_mid_create(self):
        self.lock.touch()
        with self.assertRaises(ValueError):
            steering.replace(self.run, "Should not land")
        self.assertTrue(self.lock.exists())

    def test_old_lock_is_recovered(self):
        self.lock.touch()
        old = time.time() - steering.LOCK_STALE_SECONDS - 5
        os.utime(self.lock, (old, old))
        result = steering.replace(self.run, "After crash")
        self.assertTrue(result["changed"])
        self.assertFalse(self.lock.exists())

    def test_window_env_is_bounded(self):
        for raw, expected in (("", 600), ("0", 600), ("-1", 600), ("99999", 600), ("x", 600), ("30", 30), ("1", 1), ("86400", 86400)):
            with patch.dict(os.environ, {steering.LOCK_STALE_ENV: raw}):
                self.assertEqual(steering.lock_window(), expected, raw)

    def test_release_never_removes_a_lock_taken_over_by_another_process(self):
        # Simulate: our replace() is stalled after taking the lock; another owner takes it over
        # (stale recovery writes their pid); our release must leave their lock alone.
        self.lock.write_text(json.dumps({"pid": os.getpid(), "at": time.time()}))
        other = json.dumps({"pid": 2 ** 22 - 7, "at": time.time()})
        real = steering._take_lock
        calls = []

        def take(lock):
            calls.append(lock)
            took = real(lock)
            return took

        def stall(lock):
            # First call: claim for os.getpid(); before returning, hand the lock to the other owner.
            took = real(lock)
            self.assertTrue(took)
            return took

        # Simpler deterministic shape: claim, then overwrite with a dead owner while we "hold" it,
        # then release: the lock must still exist because it no longer names us.
        steering._take_lock(self.lock)
        self.assertEqual(json.loads(self.lock.read_text())["pid"], os.getpid())
        self.lock.write_text(other)
        steering._release_lock(self.lock)
        self.assertTrue(self.lock.exists(), "release removed a lock owned by another process")
        self.assertEqual(json.loads(self.lock.read_text())["pid"], 2 ** 22 - 7)
        # And our release does remove our own lock.
        self.lock.write_text(json.dumps({"pid": os.getpid(), "at": time.time()}))
        steering._release_lock(self.lock)
        self.assertFalse(self.lock.exists())

    def test_takeover_race_is_serialized_by_guard(self):
        # A guard file older than 30 s is itself considered abandoned; a fresh guard blocks nothing
        # because _take_lock only waits on O_EXCL and the existing lock.
        self.lock.write_text(json.dumps({"pid": 2 ** 22 - 7, "at": time.time()}))
        guard = Path(str(self.lock) + ".guard")
        guard.touch()
        old = time.time() - 60
        os.utime(guard, (old, old))
        result = steering.replace(self.run, "Steady correction")
        self.assertTrue(result["changed"], result)
        self.assertFalse(guard.exists())


if __name__ == "__main__":
    unittest.main()
