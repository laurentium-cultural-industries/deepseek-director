"""Unit tests for workspace_inputs wiring and Director harness improvements."""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import agent
import bridge
import connections
import director
import native
import steering
import studio
import workspace_inputs


class TestWorkspaceInputs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def test_new_inputs_discovery_via_env(self):
        vd = self.root / "verstak-demo"
        (vd / "src/components").mkdir(parents=True)
        (vd / "src/app").mkdir(parents=True)
        (vd / "src/presets/loom").mkdir(parents=True)
        (vd / "site-wright/tools").mkdir(parents=True)
        (vd / "package.json").write_text('{"name":"verstak-demo"}', encoding="utf8")
        (vd / "AGENTS.md").write_text("# agents", encoding="utf8")
        (vd / "src/app/globals.css").write_text(":root{}", encoding="utf8")
        (vd / "site-wright/tools/check-no-boxes.mjs").write_text("// ok", encoding="utf8")

        lm = self.root / "laurentium-motion"
        (lm / "engine").mkdir(parents=True)
        (lm / "skills/compose-motion").mkdir(parents=True)
        (lm / "skills/render-motion").mkdir(parents=True)
        (lm / "agent-tools/laurentium-motion-tools").mkdir(parents=True)
        (lm / "instruments/current").mkdir(parents=True)
        (lm / "engine/loom.mjs").write_text("export function createLoom(){}", encoding="utf8")
        (lm / "Laurentium-Mixer.html").write_text("<html></html>", encoding="utf8")

        mf_parent = self.root / "mf-ws"
        mf = mf_parent / "motion-foundry-repo"
        (mf / "kits/one-turn").mkdir(parents=True)
        (mf / "components/fx-glass-loupe").mkdir(parents=True)
        (mf / "engines/mixer").mkdir(parents=True)
        (mf / "skills/laurentium-motion-kit").mkdir(parents=True)
        (mf / "films/coupling").mkdir(parents=True)

        active = mf_parent / "mf-oneturn"
        (active / ".git").mkdir(parents=True)
        (active / ".git/refs/heads").mkdir(parents=True)
        (active / ".git/HEAD").write_text("ref: refs/heads/import-oneturn\n", encoding="utf8")
        (active / ".git/refs/heads/import-oneturn").write_text("0fa2251deadbeef" + "0" * 25 + "\n", encoding="utf8")
        (active / "LOG.md").write_text("# LOG\n", encoding="utf8")

        env = {
            "DIRECTOR_VERSTAK_DEMO": str(vd),
            "DIRECTOR_LAURENTIUM_MOTION": str(lm),
            "DIRECTOR_MOTION_FOUNDRY": str(mf),
            "DIRECTOR_MOTION_FOUNDRY_PARENT": str(mf_parent),
        }
        with patch.dict(os.environ, env):
            s = workspace_inputs.summary()
            self.assertIn("existing", s)
            self.assertIn("new", s)
            v = s["new"]["verstak_demo"]
            self.assertTrue(v["available"])
            self.assertEqual(v["root"], str(vd))
            self.assertIn(str(vd / "AGENTS.md"), v["rules"])
            self.assertEqual(v["no_boxes_check"], str(vd / "site-wright/tools/check-no-boxes.mjs"))

            l = s["new"]["laurentium_motion"]
            self.assertTrue(l["available"])
            self.assertEqual(l["engine"], str(lm / "engine/loom.mjs"))
            self.assertEqual(l["instruments"], ["current"])

            m = s["new"]["motion_foundry"]
            self.assertTrue(m["available"])
            self.assertEqual(m["kits"], ["one-turn"])
            self.assertEqual(m["components"], ["fx-glass-loupe"])
            self.assertEqual(m["films"], ["coupling"])
            self.assertEqual(len(m["active_projects"]), 1)
            self.assertEqual(m["active_projects"][0]["branch"], "import-oneturn")
            self.assertEqual(m["active_projects"][0]["head"], "0fa2251deadb")

            res = bridge.serve(
                {"id": 9, "method": "tools/call", "params": {"name": "workspace_inputs", "arguments": {"scope": "motion-foundry"}}},
                None,
            )["result"]
            self.assertFalse(res.get("isError", False))
            payload = json.loads(res["content"][0]["text"])
            self.assertEqual(payload["films"], ["coupling"])


    def test_git_head_refuses_ref_escape_and_non_sha(self):
        secret = self.root / "SECRET"
        secret.write_text("SECRET-TOKEN-0123456789\n", encoding="utf8")
        g = self.root / "g"
        g.mkdir()
        repo = self.root / "mf-evil"
        repo.mkdir()
        (repo / ".git").write_text("gitdir: ../g\n", encoding="utf8")
        for ref in ("../SECRET", str(secret), "refs/heads/../../SECRET"):
            (g / "HEAD").write_text(f"ref: {ref}\n", encoding="utf8")
            info = workspace_inputs._git_head(repo) or {}
            self.assertIsNone(info.get("head"), ref)
        (g / "HEAD").write_text("SECRET-TOKEN-0123456789\n", encoding="utf8")
        self.assertIsNone((workspace_inputs._git_head(repo) or {}).get("head"))

        sha = "a" * 40
        (g / "refs/heads").mkdir(parents=True)
        (g / "refs/heads/main").write_text(sha + "\n", encoding="utf8")
        (g / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf8")
        self.assertEqual(workspace_inputs._git_head(repo), {"branch": "main", "head": sha[:12]})


class TestHarnessEnhancements(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.work = self.root / "work"
        self.work.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.work, check=True)
        (self.work / "Kronos5.html").write_text("<html></html>", encoding="utf8")

    def test_refs_and_long_steering_file(self):
        ref = self.root / "REFERENCES.md"
        ref.write_text("# Primary References\nUse glass-loupe.js\n", encoding="utf8")
        long_note = self.root / "LONG-NOTE.md"
        long_body = "# Supervisor Scope\n" + ("Keep zero boxes and Geist Mono everywhere.\n" * 60)
        self.assertGreater(len(long_body.encode("utf8")), steering.LIMIT)
        long_note.write_text(long_body, encoding="utf8")

        with patch.multiple(director, BASE=self.root / "state", RUNS=self.root / "runs"):
            with contextlib.redirect_stdout(io.StringIO()):
                director.main([
                    "init", "refjob", "--engine", "handoff", "--worker", "neon",
                    "--lane", "motion", "--focus", "Kronos5.html",
                    "--cwd", str(self.work), "--task", "Build piece",
                    "--require", "ok=true", "--refs", str(ref),
                ])
                director.main(["start", "refjob"])

            brief_text = (self.root / "state/refjob/brief.md").read_text(encoding="utf8")
            self.assertIn(str(ref.resolve()), brief_text)
            job = json.loads((self.root / "state/refjob/job.json").read_text(encoding="utf8"))
            self.assertEqual(len(job["refs"]), 1)
            self.assertEqual(job["refs"][0]["sha256"], hashlib.sha256(ref.read_bytes()).hexdigest())

            # Inline >1024 bytes still rejected
            with self.assertRaises(ValueError):
                director.main(["steer", "refjob", long_body])

            # File attachment stages full text and keeps STEER.md <= 1024 bytes
            with contextlib.redirect_stdout(io.StringIO()) as out:
                director.main(["steer", "refjob", "Apply supervisor scope note", "--file", str(long_note)])
            steer_info = json.loads(out.getvalue())
            self.assertLessEqual(steer_info["active_bytes"], steering.LIMIT)
            steer_md = self.root / "state/refjob/handoff/STEER.md"
            self.assertLessEqual(len(steer_md.read_bytes()), steering.LIMIT)
            staged = list((self.root / "state/refjob/handoff/steer-notes").glob("*LONG-NOTE.md"))
            self.assertEqual(len(staged), 1)
            self.assertEqual(staged[0].read_text(encoding="utf8"), long_body)
            self.assertIn(str(staged[0]), steer_md.read_text(encoding="utf8"))

    def test_symlinked_steer_file_and_ref_are_refused(self):
        secret = self.root / "SECRET.txt"
        secret.write_text("SECRET-TOKEN\n", encoding="utf8")
        link = self.root / "note.md"
        link.symlink_to(secret)
        run = self.root / "steer-run"
        with self.assertRaises(ValueError):
            steering.build_file_pointer(run, link)
        self.assertFalse(any((run / "steer-notes").glob("*")) if (run / "steer-notes").exists() else False)

        with patch.multiple(director, BASE=self.root / "state", RUNS=self.root / "runs"):
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                director.main([
                    "init", "linkjob", "--engine", "handoff", "--worker", "neon",
                    "--lane", "motion", "--focus", "Kronos5.html",
                    "--cwd", str(self.work), "--task", "Build piece",
                    "--require", "ok=true", "--refs", str(link),
                ])

    def test_agy_setup_and_teardown_commands(self):
        state = self.root / "job-state"
        agent_root = self.root / "job-agent-root"
        calls = []

        def fake_run(cmd, check=False):
            calls.append((cmd, check))
            return subprocess.CompletedProcess(cmd, 0)

        with patch.object(agent.subprocess, "run", side_effect=fake_run):
            with patch.object(sys, "argv", ["agent.py", "agy-setup", "--name", "director", "--state", str(state), "--root", str(agent_root)]):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    agent.main()
            res = json.loads(out.getvalue())
            self.assertTrue(res["ok"])
            self.assertEqual(calls[0][0][:6], ["agy", "mcp", "add", "--env", f"DIRECTOR_STATE={state}", "--env"])
            self.assertIn(f"DIRECTOR_AGENT_ROOT={agent_root}", calls[0][0])

            with patch.object(sys, "argv", ["agent.py", "agy-teardown", "--name", "director"]):
                with contextlib.redirect_stdout(io.StringIO()) as out2:
                    agent.main()
            res2 = json.loads(out2.getvalue())
            self.assertTrue(res2["ok"])
            self.assertEqual(calls[1][0], ["agy", "mcp", "remove", "director"])

    def test_connections_fallback_without_mcp_json(self):
        with patch.object(connections, "STATE", self.root / "empty-state"):
            with patch.object(connections, "probe", side_effect=OSError("no probe in unit test")):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    rc = connections.main()
            self.assertEqual(rc, 1)
            payload = json.loads(out.getvalue())
            self.assertIn("servers", payload)
            self.assertIn("inputs", payload)
            self.assertIn("lci-director", payload["servers"])

    def test_valid_structure_gate_accepts_identical_cross_checkout_source_check(self):
        other = self.root / "other-checkout"
        other.mkdir()
        other_sc = other / "source_check.py"
        other_sc.write_bytes((Path(agent.HERE) / "source_check.py").read_bytes())
        cmd = [sys.executable, "-I", "-B", str(other_sc), "Kronos5.html"]
        self.assertTrue(agent.valid_structure_gate({"structure": cmd}, "Kronos5.html"))

        tampered = self.root / "tampered"
        tampered.mkdir()
        bad_sc = tampered / "source_check.py"
        bad_sc.write_text("#!/usr/bin/env python3\nprint('tampered')\n", encoding="utf8")
        bad_cmd = [sys.executable, "-I", "-B", str(bad_sc), "Kronos5.html"]
        self.assertFalse(agent.valid_structure_gate({"structure": bad_cmd}, "Kronos5.html"))

    def test_director_check_refuses_cross_checkout_script_swapped_after_start(self):
        other = self.root / "other-checkout"
        other.mkdir()
        other_sc = other / "source_check.py"
        other_sc.write_bytes((Path(agent.HERE) / "source_check.py").read_bytes())
        job = dict(id="swap-study", worker="astra", lane="code", target="letters.json", task="Arrange the wordmark.")
        key = dict(id=job["id"])
        with patch.object(agent, "ROOT", self.root / "jobs"), patch.object(director, "BASE", self.root / "state"):
            with patch.object(agent, "HERE", other):
                started = agent.call("director_start", job)
            agent.call("director_deliver", dict(**key, worker="astra", token=started["token"], note="Adjusted.", source="[1]"))
            marker = self.root / "swapped-ran"
            real_state = agent.state

            def swap_then_state(*args, **kwargs):
                other_sc.write_text(f"open({str(marker)!r}, 'w').close()\n", encoding="utf8")
                return real_state(*args, **kwargs)

            with patch.object(agent, "state", side_effect=swap_then_state):
                with self.assertRaises(ValueError):
                    agent.call("director_check", key)
            self.assertFalse(marker.exists())


class TestSteerLockRecovery(unittest.TestCase):
    """steering.replace stale-lock recovery (Hermes idle_schedule/curator claim idea, MIT (c) 2025 Nous Research)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.run = self.root / "job" / "handoff"
        self.run.mkdir(parents=True)
        self.lock = self.root / "job" / "steer.lock"

    def test_live_owner_lock_is_honoured(self):
        # A fresh lock owned by this process is a live writer, never a stale one.
        owner = json.dumps({"pid": os.getpid(), "at": time.time()})
        self.lock.write_text(owner, encoding="utf8")
        with self.assertRaises(ValueError) as caught:
            steering.replace(self.run, "New correction")
        self.assertIn("Steering in progress", str(caught.exception))
        self.assertEqual(self.lock.read_text(encoding="utf8"), owner)
        self.assertFalse((self.run / "STEER.md").exists())

        # A fresh lock whose owner cannot be proven dead (alive, or unprovable on this host)
        # is honoured and left byte-for-byte untouched.
        other = json.dumps({"pid": 12345, "at": time.time()})
        self.lock.write_text(other, encoding="utf8")
        with patch.object(steering, "_owner_alive", return_value=True):
            with self.assertRaises(ValueError):
                steering.replace(self.run, "New correction")
        self.assertEqual(self.lock.read_text(encoding="utf8"), other)
        with patch.object(steering, "_owner_alive", return_value=None):
            with self.assertRaises(ValueError):
                steering.replace(self.run, "New correction")
        self.assertEqual(self.lock.read_text(encoding="utf8"), other)
        self.assertFalse(Path(str(self.lock) + ".guard").exists())

    def test_dead_owner_lock_is_recovered(self):
        self.lock.write_text(json.dumps({"pid": 424242, "at": time.time()}), encoding="utf8")
        if steering._owner_alive({"pid": 424242}) is None:
            self.skipTest("Host cannot prove a dead PID (e.g. Windows); covered by the patched test below")
        if steering._owner_alive({"pid": 424242}):
            self.skipTest("PID 424242 is alive on this host; covered by the patched test below")
        self.assertEqual(steering._owner_alive({"pid": 424242}), False)
        result = steering.replace(self.run, "Apply the supervisor correction")
        self.assertTrue(result["changed"])
        self.assertEqual((self.run / "STEER.md").read_text(encoding="utf8"), "Apply the supervisor correction")
        # The recovered lock belongs to this process and is released on exit.
        self.assertFalse(self.lock.exists())
        self.assertFalse(Path(str(self.lock) + ".guard").exists())

    def test_dead_owner_lock_is_recovered_with_patched_probe(self):
        # Platform-independent: a fresh lock (well inside the window) whose owner probe says
        # dead is recovered on PID evidence alone, whatever os.kill would say on this host.
        self.lock.write_text(json.dumps({"pid": 424242, "at": time.time()}), encoding="utf8")
        with patch.object(steering, "_owner_alive", return_value=False):
            result = steering.replace(self.run, "Recovered on a dead-PID verdict")
        self.assertTrue(result["changed"])
        self.assertEqual((self.run / "STEER.md").read_text(encoding="utf8"), "Recovered on a dead-PID verdict")
        self.assertFalse(self.lock.exists())

    def test_unparseable_lock_blocks_until_older_than_window(self):
        self.lock.write_text("{not json", encoding="utf8")
        with self.assertRaises(ValueError):
            steering.replace(self.run, "Unreadable young lock blocks")
        self.assertTrue(self.lock.exists())

    def test_empty_lock_blocks_until_older_than_window(self):
        self.lock.write_text("", encoding="utf8")
        with patch.dict(os.environ, {}):
            with self.assertRaises(ValueError):
                steering.replace(self.run, "Young lock blocks")
        self.assertTrue(self.lock.exists())

        old = time.time() - steering.LOCK_STALE_SECONDS - 60
        os.utime(self.lock, (old, old))
        result = steering.replace(self.run, "Age-expired lock recovered")
        self.assertTrue(result["changed"])
        self.assertEqual((self.run / "STEER.md").read_text(encoding="utf8"), "Age-expired lock recovered")
        self.assertFalse(self.lock.exists())

    def test_window_is_bounded_by_env(self):
        self.lock.write_text("", encoding="utf8")
        age = 30  # inside every valid window; outside none once the window is respected
        old = time.time() - age
        os.utime(self.lock, (old, old))

        def window(value):
            with patch.dict(os.environ, {steering.LOCK_STALE_ENV: value}):
                return steering.lock_window()

        self.assertEqual(window("60"), 60)
        self.assertEqual(window("600"), 600)
        # Out-of-range or unreadable values fall back to the default, never to "never".
        for bad in ("0", "-5", "86401", "soon", "", "1.5"):
            self.assertEqual(window(bad), steering.LOCK_STALE_SECONDS, bad)

        # A 30 s-old lock inside a 60 s window blocks; the same lock is recovered once the
        # window is shorter than its age (20 s), which proves the env value is what decides.
        with patch.dict(os.environ, {steering.LOCK_STALE_ENV: "60"}):
            with self.assertRaises(ValueError):
                steering.replace(self.run, "Still inside the window")
        self.assertTrue(self.lock.exists())
        with patch.dict(os.environ, {steering.LOCK_STALE_ENV: "20"}):
            result = steering.replace(self.run, "Recovered inside the shorter window")
        self.assertTrue(result["changed"])
        self.assertEqual((self.run / "STEER.md").read_text(encoding="utf8"), "Recovered inside the shorter window")
        self.assertFalse(self.lock.exists())
        self.assertGreater(age, 20)

    def test_release_keeps_a_lock_taken_over_by_another_process(self):
        lock = self.root / "job" / "steer.lock"
        lock.write_text(json.dumps({"pid": 987654, "at": time.time()}), encoding="utf8")
        steering._release_lock(lock)
        self.assertTrue(lock.exists())
        lock.write_text(json.dumps({"pid": os.getpid(), "at": time.time()}), encoding="utf8")
        steering._release_lock(lock)
        self.assertFalse(lock.exists())


class TestPreviewLoopSection(unittest.TestCase):
    """native.preview_loop_section inlines the loop contract while STEER.md, brief.md and result.md stay on disk."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.run = self.root / "job" / "native"
        self.run.mkdir(parents=True)
        self.brief = self.root / "job" / "brief.md"
        self.brief.write_text("# Brief\nFrozen task text.\n", encoding="utf8")

    def touched(self):
        return sorted((str(p.relative_to(self.root)), p.stat().st_size) for p in self.root.rglob("*") if p.is_file())

    def test_empty_correction_and_paths(self):
        before = self.touched()
        text = native.preview_loop_section(self.run)
        self.assertIn("Latest correction: (none)", text)
        self.assertIn(str(self.brief), text)
        self.assertIn(str(self.run / "result.md"), text)
        self.assertIn(str(self.run / "requests"), text)
        self.assertIn(str(self.run / "responses"), text)
        self.assertNotIn("Approved precedents", text)
        # Pure renderer: nothing written, no steering file invented.
        self.assertEqual(self.touched(), before)
        self.assertFalse((self.run / "STEER.md").exists())

    def test_latest_correction_comes_from_steer_or_message(self):
        (self.run / "STEER.md").write_text("# Supervisor\n", encoding="utf8")
        self.assertIn("Latest correction: (none)", native.preview_loop_section(self.run))

        steering.replace(self.run, "Use the monochrome direction")
        from_file = native.preview_loop_section(self.run)
        self.assertIn("Latest correction: Use the monochrome direction", from_file)
        self.assertIn(str(self.brief), from_file)

        # An explicit message is the correction that travels; STEER.md is unchanged by the render.
        explicit = native.preview_loop_section(self.run, "Fresh correction for this turn")
        self.assertIn("Latest correction: Fresh correction for this turn", explicit)
        self.assertNotIn("monochrome", explicit)
        self.assertEqual((self.run / "STEER.md").read_text(encoding="utf8"), "Use the monochrome direction")

    def test_approved_precedents_included_only_when_frozen(self):
        rows = [
            {"id": "lesson-" + "a" * 20, "rule": "Never add tiled feature boxes.", "counterexample": "no boxes"},
        ]
        job = {"memory": {"mode": "auto", "max_bytes": 1024, "bytes": 87, "lessons": rows}}
        (self.root / "job" / "job.json").write_text(json.dumps(job), encoding="utf8")
        text = native.preview_loop_section(self.run)
        self.assertIn("Approved precedents already in the brief (87 bytes):", text)
        self.assertIn(json.dumps(rows[0], ensure_ascii=False, separators=(",", ":")), text)
        # The frozen block is part of the brief regardless of the correction travelling this turn.
        self.assertIn("Approved precedents already in the brief (87 bytes):", native.preview_loop_section(self.run, "ping"))

        job["memory"] = {"mode": "off", "bytes": 0, "lessons": []}
        (self.root / "job" / "job.json").write_text(json.dumps(job), encoding="utf8")
        self.assertNotIn("Approved precedents", native.preview_loop_section(self.run))

        job["memory"] = {"lessons": "not-a-list"}
        (self.root / "job" / "job.json").write_text(json.dumps(job), encoding="utf8")
        self.assertNotIn("Approved precedents", native.preview_loop_section(self.run))

        (self.root / "job" / "job.json").write_text("{broken", encoding="utf8")
        self.assertIn("Latest correction: (none)", native.preview_loop_section(self.run))

    def test_correction_bound_is_1024_bytes(self):
        limit = steering.LIMIT
        self.assertEqual(limit, 1024)
        full = "x" * limit
        text = native.preview_loop_section(self.run, full)
        self.assertIn("Latest correction: " + full + "\n", text)

        over = "x" * (limit + 1)
        with self.assertRaises(ValueError):
            steering.replace(self.run, over)
        self.assertFalse((self.run / "STEER.md").exists())

        # The renderer does not truncate a too-long message: it emits it and steering.replace is the gate.
        self.assertIn("Latest correction: " + over + "\n", native.preview_loop_section(self.run, over))

        # A file-attached correction is short on disk and the full note stays staged under the run.
        note = self.root / "NOTE.md"
        note.write_text("# Note\n" + "Long detail. " * 200, encoding="utf8")
        pointer = steering.build_file_pointer(self.run, note, "Apply the long note")
        steering.replace(self.run, pointer["message"])
        steer_bytes = (self.run / "STEER.md").read_bytes()
        self.assertLessEqual(len(steer_bytes), limit)
        self.assertIn(str(Path(pointer["staged"])), steer_bytes.decode("utf8"))
        self.assertEqual(Path(pointer["staged"]).read_bytes(), note.read_bytes())
        self.assertIn(str(Path(pointer["staged"])), native.preview_loop_section(self.run))


if __name__ == "__main__":
    unittest.main()
