"""Unit tests for workspace_inputs wiring and Director harness improvements."""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import agent
import bridge
import connections
import director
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


if __name__ == "__main__":
    unittest.main()
