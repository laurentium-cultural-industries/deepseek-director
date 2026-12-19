"""MCP optimise: shared motion data dir, Studio daemon probe, ffmpeg wiring, telemetry opt-out, ffmpeg contract.

Hermetic: temp dirs only, a loopback stdlib server on 127.0.0.1, no model, no real OpenMotion/OpenDesign.
The one real subprocess is the repo-relative ffmpeg-skill contract script (cached per class).
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import bridge
import connections
import creative_mcp
import native
import studio
import workspace_inputs

HERE = Path(__file__).resolve().parent
FFMPEG_SERVER = HERE / ".creative/ffmpeg/skills/ffmpeg-skill/mcp/server.py"
CONTRACT = HERE.parent / "custom-skills/ffmpeg-skill/scripts/_contract.py"
STUDIO_STATUS_DEFAULTS = {
    "DIRECTOR_MOTION_DATA_DIR": None, "DIRECTOR_TELEMETRY": None, "DIRECTOR_OPENDESIGN": None,
    "DIRECTOR_OPENMOTION": None, "DIRECTOR_MODEL": None, "DIRECTOR_DSH_AUTH": None,
    "DIRECTOR_EVE_MCP_URL": None, "DSH_TELEMETRY_DISABLED": None, "VERSTAK_ROOT": None,
}


def clean_env(**extra):
    """Process env with every DIRECTOR_* knob the tests care about removed; extra overrides win."""
    env = {k: v for k, v in os.environ.items() if k not in STUDIO_STATUS_DEFAULTS and k != "LCI_FOUNDRY"}
    env.update({k: v for k, v in extra.items() if v is not None})
    return patch.dict(os.environ, env, clear=True)


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data), encoding="utf8")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TmpMixin:
    def tmp(self, prefix="mcp-optimise-"):
        t = tempfile.TemporaryDirectory(prefix=prefix)
        self.addCleanup(t.cleanup)
        return Path(t.name).resolve()


class MotionDataDir(TmpMixin, unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("DIRECTOR_MOTION_DATA_DIR", None)
        self.root = self.tmp()
        self.shared = self.root / "shared"
        self.shared.mkdir()
        self.workstation = self.root / "state/workstation.json"
        self.p = patch.multiple(creative_mcp, SHARED_MOTION_DATA=self.shared, WORKSTATION=self.workstation)
        self.p.start()
        self.addCleanup(self.p.stop)
        self.fallback = (creative_mcp.ROOT / "motion").resolve()

    def test_precedence_env_recorded_shared_fallback(self):
        self.assertEqual(creative_mcp.motion_data_dir(), self.fallback)  # nothing recorded, no shared marker
        write_json(self.shared / "preview.json", {"port": 4173, "pid": 1, "version": "0.0.1"})
        self.assertEqual(creative_mcp.motion_data_dir(), self.shared)
        write_json(self.workstation, {"DIRECTOR_MOTION_DATA_DIR": str(self.root / "recorded")})
        self.assertEqual(creative_mcp.motion_data_dir(), (self.root / "recorded").resolve())
        self.workstation.unlink()
        with clean_env(DIRECTOR_MOTION_DATA_DIR=str(self.root / "envdir")):
            self.assertEqual(creative_mcp.motion_data_dir(), (self.root / "envdir").resolve())
        # projects.json alone marks the shared dir too.
        (self.shared / "preview.json").unlink()
        write_json(self.shared / "projects.json", {})
        self.assertEqual(creative_mcp.motion_data_dir(), self.shared)

    def test_record_persists_motion_data_dir_and_shared_candidate(self):
        with clean_env(DIRECTOR_MOTION_DATA_DIR=str(self.root / "chosen")):
            state = creative_mcp.record()
        self.assertEqual(state["DIRECTOR_MOTION_DATA_DIR"], str(self.root / "chosen"))
        self.assertEqual(json.loads(self.workstation.read_text(encoding="utf8"))["DIRECTOR_MOTION_DATA_DIR"], str(self.root / "chosen"))
        # an unset env keeps the recorded value, not the shared candidate
        (self.shared / "preview.json").write_text("{}", encoding="utf8")
        with clean_env():
            self.assertEqual(creative_mcp.motion_data_dir(), (self.root / "chosen").resolve())
            creative_mcp.record()  # a no-env record must not overwrite the recorded value
        self.assertEqual(json.loads(self.workstation.read_text(encoding="utf8"))["DIRECTOR_MOTION_DATA_DIR"], str(self.root / "chosen"))
        # no env and nothing recorded: the shared candidate is auto-recorded
        self.workstation.unlink()
        with clean_env():
            state = creative_mcp.record()
        self.assertEqual(state["DIRECTOR_MOTION_DATA_DIR"], str(self.shared))
        self.assertEqual(json.loads(self.workstation.read_text(encoding="utf8"))["DIRECTOR_MOTION_DATA_DIR"], str(self.shared))
        # without shared candidate or env nothing is written
        self.workstation.unlink()
        (self.shared / "preview.json").unlink()
        with clean_env():
            self.assertEqual(creative_mcp.record(), {})
        self.assertFalse(self.workstation.exists())

    def test_servers_env_uses_resolved_motion_data_dir_without_credentials(self):
        target = (self.root / "envdir").resolve()
        secrets = {"DEEPSEEK_API_KEY": "sensitive-sentinel", "OPENAI_API_KEY": "sensitive-sentinel-2",
                   "ANTHROPIC_API_KEY": "sensitive-sentinel-3", "DIRECTOR_MODEL_KEY_ENV": "not-a-secret"}
        with clean_env(DIRECTOR_MOTION_DATA_DIR=str(target), **secrets), \
             patch.object(creative_mcp, "node", return_value="node"), \
             patch.object(creative_mcp, "browser", return_value=None), \
             patch.object(Path, "is_dir", return_value=True), \
             patch.object(Path, "is_file", return_value=True):
            cfg, rows = creative_mcp.servers(), creative_mcp.patch()
        self.assertEqual(cfg["openmotion"]["env"]["MOTION_DATA_DIR"], str(target))
        self.assertEqual(cfg["openmotion"]["env"]["MOTION_TEMPLATE_SOURCE"], "repository")
        self.assertEqual(cfg["openmotion"]["env"]["OPENMOTION_TELEMETRY"], "0")
        self.assertIn(str(target), rows)
        for secret_key in ("DEEPSEEK_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
            self.assertNotIn(secret_key, cfg["openmotion"]["env"])
            self.assertNotIn(secret_key, cfg["opendesign"]["env"])
        for sentinel in ("sensitive-sentinel", "sensitive-sentinel-2", "sensitive-sentinel-3"):
            self.assertNotIn(sentinel, rows)
            self.assertNotIn(sentinel, json.dumps(cfg))


class _Health(BaseHTTPRequestHandler):
    payload = {}

    def do_GET(self):
        if self.path != "/api/health":
            self.send_error(404)
            return
        body = json.dumps(self.payload).encode("utf8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class StudioStatus(unittest.TestCase):
    def serve(self, payload):
        handler = type("_Served", (_Health,), {"payload": payload})
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(timeout=2)))
        return server.server_address[1]

    def test_running_matches_data_dir(self):
        with tempfile.TemporaryDirectory(prefix="studio-") as t:
            data = Path(t).resolve()
            port = self.serve({"service": "motion-preview", "protocol": 2, "version": "0.0.1",
                               "dataDirectory": str(data), "ready": True})
            write_json(data / "preview.json", {"port": port, "pid": 1, "version": "0.0.1"})
            with clean_env(DIRECTOR_MOTION_DATA_DIR=str(data)):
                status = creative_mcp.studio_status()
            self.assertEqual(status["state"], "running")
            self.assertTrue(status["health"]["ok"])
            self.assertTrue(status["health"]["matches_data_dir"])
            self.assertEqual(status["preview"]["port"], port)
            self.assertEqual(status["preview"]["pid"], 1)
            self.assertEqual(status["preview"]["version"], "0.0.1")
            self.assertEqual(status["data_dir"], str(data))

    def test_mismatched_data_dir(self):
        with tempfile.TemporaryDirectory(prefix="studio-") as t, tempfile.TemporaryDirectory(prefix="other-") as other:
            data = Path(t).resolve()
            port = self.serve({"service": "motion-preview", "protocol": 2, "version": "0.0.1",
                               "dataDirectory": str(Path(other).resolve()), "ready": True})
            write_json(data / "preview.json", {"port": port, "pid": 1, "version": "0.0.1"})
            with clean_env(DIRECTOR_MOTION_DATA_DIR=str(data)):
                status = creative_mcp.studio_status()
            self.assertFalse(status["health"]["matches_data_dir"])
            self.assertEqual(status["state"], "mismatch")

    def test_not_ready_is_not_running(self):
        with tempfile.TemporaryDirectory(prefix="studio-") as t:
            data = Path(t).resolve()
            port = self.serve({"service": "motion-preview", "protocol": 2, "version": "0.0.1",
                               "dataDirectory": str(data), "ready": False})
            write_json(data / "preview.json", {"port": port, "pid": 1, "version": "0.0.1"})
            with clean_env(DIRECTOR_MOTION_DATA_DIR=str(data)):
                status = creative_mcp.studio_status()
            self.assertTrue(status["health"]["ok"])
            self.assertTrue(status["health"]["matches_data_dir"])
            self.assertNotEqual(status["state"], "running")

    def test_unreachable_port_is_fast_and_never_raises(self):
        with tempfile.TemporaryDirectory(prefix="studio-") as t:
            data = Path(t).resolve()
            write_json(data / "preview.json", {"port": free_port(), "pid": 1, "version": "0.0.1"})
            with clean_env(DIRECTOR_MOTION_DATA_DIR=str(data)):
                start = time.monotonic()
                status = creative_mcp.studio_status(timeout=0.4)
                elapsed = time.monotonic() - start
            self.assertEqual(status["state"], "unreachable")
            self.assertFalse(status["health"]["ok"])
            self.assertTrue(status["health"].get("error"))
            self.assertLess(elapsed, 2.0)

    def test_no_preview_file(self):
        with tempfile.TemporaryDirectory(prefix="studio-") as t:
            data = Path(t).resolve()
            with clean_env(DIRECTOR_MOTION_DATA_DIR=str(data)):
                status = creative_mcp.studio_status()
            self.assertEqual(status["state"], "no-preview-file")
            self.assertFalse(status["health"]["ok"])
            self.assertIsNone(status["preview"])
            self.assertEqual(status["data_dir"], str(data))

    def test_doctor_includes_motion_studio(self):
        with tempfile.TemporaryDirectory(prefix="studio-") as t:
            data = Path(t).resolve()
            with clean_env(DIRECTOR_MOTION_DATA_DIR=str(data)), \
                 patch.object(creative_mcp, "servers", return_value={}):
                report = creative_mcp.doctor()
            self.assertFalse(report["ok"])
            self.assertIn("motion_studio", report)
            self.assertEqual(report["motion_studio"]["state"], "no-preview-file")
            self.assertIs(report["motion_studio"]["health"]["ok"], False)


class BrowserPath(TmpMixin, unittest.TestCase):
    def fake_home(self, *relpaths):
        home = self.tmp()
        for rel in relpaths:
            f = home / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("", encoding="utf8")
        return home

    def test_playwright_chromium_found_when_no_system_browser(self):
        home = self.fake_home(".cache/ms-playwright/chromium-1259/chrome-linux64/chrome")
        with patch.dict(os.environ, {"HOME": str(home)}), \
             patch.object(creative_mcp, "BROWSERS", (str(home / "missing"),)):
            os.environ.pop("MOTION_BROWSER_PATH", None)
            self.assertEqual(creative_mcp.browser(),
                             str(home / ".cache/ms-playwright/chromium-1259/chrome-linux64/chrome"))

    def test_newest_revision_and_full_build_win(self):
        home = self.fake_home(
            ".cache/ms-playwright/chromium-1255/chrome-linux64/chrome",
            ".cache/ms-playwright/chromium-1259/chrome-linux64/chrome",
            ".cache/ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell")
        with patch.dict(os.environ, {"HOME": str(home)}), \
             patch.object(creative_mcp, "BROWSERS", ()):
            os.environ.pop("MOTION_BROWSER_PATH", None)
            self.assertEqual(creative_mcp.browser(),
                             str(home / ".cache/ms-playwright/chromium-1259/chrome-linux64/chrome"))

    def test_env_override_still_wins(self):
        home = self.fake_home("my-browser", ".cache/ms-playwright/chromium-1259/chrome-linux64/chrome")
        with patch.dict(os.environ, {"HOME": str(home), "MOTION_BROWSER_PATH": str(home / "my-browser")}):
            self.assertEqual(creative_mcp.browser(), str(home / "my-browser"))

    def test_no_browser_anywhere_returns_none(self):
        home = self.fake_home()
        with patch.dict(os.environ, {"HOME": str(home)}), \
             patch.object(creative_mcp, "BROWSERS", ()):
            os.environ.pop("MOTION_BROWSER_PATH", None)
            self.assertIsNone(creative_mcp.browser())


@unittest.skipUnless(FFMPEG_SERVER.is_file(), "ffmpeg MCP server not installed")
class FfmpegWiring(unittest.TestCase):
    def test_ffmpeg_uses_current_interpreter_with_full_env(self):
        ffmpeg = studio.sources()["ffmpeg"]
        self.assertEqual(ffmpeg["command"], sys.executable)
        self.assertEqual(ffmpeg["args"], [str(FFMPEG_SERVER)])
        self.assertEqual(ffmpeg["env"], {"FFMPEG_SKILL_MCP_FULL": "1"})
        self.assertNotEqual(ffmpeg["command"], "python3")

    def test_extra_patch_timeouts(self):
        rows = json.loads(studio.extra_patch(False).split("- insert: ", 1)[1].split("\n", 1)[0])
        by_id = {row["id"]: row["config"] for row in rows}
        ffmpeg = by_id["mcp-ffmpeg"]
        self.assertEqual(ffmpeg["toolCallTimeoutMs"], 1800000)
        self.assertEqual(ffmpeg["startupTimeoutMs"], 60000)
        self.assertEqual(ffmpeg["command"], sys.executable)
        self.assertEqual(ffmpeg["env"], {"FFMPEG_SKILL_MCP_FULL": "1"})
        self.assertIn("mcp-eve-harness", by_id)
        self.assertIn("mcp-eve-mix", by_id)
        for key, config in by_id.items():
            if key != "mcp-ffmpeg":
                self.assertNotIn("toolCallTimeoutMs", config, key)
            self.assertEqual(config["startupTimeoutMs"], 60000, key)


class WorkspaceInputs(TmpMixin, unittest.TestCase):
    def setUp(self):
        self.root = self.tmp()
        self.workstation = self.root / "workstation.json"
        self.motion = self.root / "motion-data"
        self.motion.mkdir()
        self.shared = self.root / "shared-empty"
        self.shared.mkdir()
        p = patch.multiple(creative_mcp, WORKSTATION=self.workstation, SHARED_MOTION_DATA=self.shared)
        p.start()
        self.addCleanup(p.stop)

    def test_env_tmp_dirs(self):
        od, om = self.root / "od", self.root / "om"
        od.mkdir()
        om.mkdir()
        with clean_env(DIRECTOR_OPENDESIGN=str(od), DIRECTOR_OPENMOTION=str(om),
                       DIRECTOR_MOTION_DATA_DIR=str(self.motion)):
            existing = workspace_inputs._existing_inputs()
        self.assertTrue(existing["opendesign"]["available"])
        self.assertEqual(existing["opendesign"]["path"], str(od))
        self.assertEqual(existing["opendesign"]["env"], "DIRECTOR_OPENDESIGN")
        self.assertTrue(existing["openmotion"]["available"])
        self.assertEqual(existing["openmotion"]["path"], str(om))
        self.assertEqual(existing["motion_data_dir"], {"env": "DIRECTOR_MOTION_DATA_DIR", "path": str(self.motion), "available": True})
        self.assertTrue({"verstak", "foundry", "opendesign", "openmotion"}.issubset(existing))

    def test_recorded_workstation_used_when_env_unset(self):
        od, om = self.root / "od", self.root / "om"
        od.mkdir()
        om.mkdir()
        write_json(self.workstation, {"DIRECTOR_OPENDESIGN": str(od), "DIRECTOR_OPENMOTION": str(om),
                                      "DIRECTOR_MOTION_DATA_DIR": str(self.motion)})
        with clean_env():
            existing = workspace_inputs._existing_inputs()
        self.assertTrue(existing["opendesign"]["available"])
        self.assertEqual(existing["opendesign"]["path"], str(od))
        self.assertTrue(existing["openmotion"]["available"])
        self.assertEqual(existing["openmotion"]["path"], str(om))
        self.assertTrue(existing["motion_data_dir"]["available"])
        self.assertEqual(existing["motion_data_dir"]["path"], str(self.motion))

    def test_motion_data_dir_missing_is_unavailable(self):
        missing = self.root / "no-such-motion"
        write_json(self.workstation, {"DIRECTOR_MOTION_DATA_DIR": str(missing)})
        with clean_env():
            existing = workspace_inputs._existing_inputs()
        self.assertIn("motion_data_dir", existing)
        self.assertFalse(existing["motion_data_dir"]["available"])
        self.assertEqual(existing["motion_data_dir"]["path"], str(missing))


class Connections(unittest.TestCase):
    TOOLS = ["cut", "join", "render", "probe", "audio", "color"] + [f"tool{i}" for i in range(39)]

    def fake(self, names):
        def call(method, params):
            if method == "initialize":
                return {"serverInfo": {"name": "ffmpeg-skill", "version": "4.40.16"}, "protocolVersion": "2024-11-05"}
            if method == "notifications/initialized":
                return None
            if method == "tools/list":
                return {"tools": [{"name": n} for n in names]}
            raise AssertionError("unexpected call " + method)
        return call

    def test_ffmpeg_check_ok(self):
        result = connections.check("ffmpeg", self.fake(self.TOOLS))
        self.assertTrue(result["ok"])
        self.assertEqual(result["server"], "ffmpeg-skill")
        self.assertEqual(result["tools"], 45)
        self.assertIsInstance(result["tools"], int)
        self.assertEqual(result["reads"], [])

    def test_ffmpeg_check_needs_full_catalogue(self):
        with self.assertRaises(Exception):  # under 41 tools
            connections.check("ffmpeg", self.fake(self.TOOLS[:40]))
        for missing in ("cut", "join", "render", "probe"):
            with self.subTest(missing=missing), self.assertRaises(ValueError):
                connections.check("ffmpeg", self.fake([n for n in self.TOOLS if n != missing]))


class Telemetry(TmpMixin, unittest.TestCase):
    PATCH_ROW = "- id: session-telemetry-otel\n  disabled: true\n"

    def config_for(self, *, focused=False, **env):
        with clean_env(**env), patch.object(studio, "extra_patch", return_value=""), \
             patch.object(creative_mcp, "patch", return_value=""):
            return native.config(focused=focused)

    def test_team_config_disables_telemetry_by_default(self):
        text = self.config_for()
        self.assertTrue(text.endswith(self.PATCH_ROW), repr(text[-120:]))
        self.assertEqual(text.count("- id: session-telemetry-otel"), 1)
        self.assertIn("  disabled: true\n", text)
        self.assertNotIn("session-telemetry-otel", self.config_for(DIRECTOR_TELEMETRY="1"))
        for value in ("0", "yes", "true", "on"):
            self.assertTrue(self.config_for(DIRECTOR_TELEMETRY=value).endswith(self.PATCH_ROW), value)

    def test_focused_and_real_team_config(self):
        focused = self.config_for(focused=True)
        self.assertNotIn("session-telemetry-otel", focused)
        self.assertNotIn("- insert:", focused)
        with clean_env(), patch.object(creative_mcp, "node", return_value=None):
            full = native.config()
        self.assertTrue(full.endswith(self.PATCH_ROW), repr(full[-120:]))
        self.assertIn("mcp-lci-director", full)
        self.assertIn("startupTimeoutMs: 60000", full)

    def dump(self, body=b""):
        """A realistic --dump-config: base telemetry row followed by an overlay line when body is given."""
        return (b"mcp-lci-director agent-team m maxActiveSubagents defaultEnabled customSkillDirs\n"
                b"    model: \"deepseek-flash\"\n"
                b"- id: llm-deepseek\n  config:\n    reasoningEffort: max\n"
                b"- id: agent-default-model\n  name: x\n  config:\n    provider: deepseek-official\n    model: m\n    reasoningEffort: max\n"
                b"# == @deepseek-ai/dsh-base\n"
                b"- id: session-telemetry-otel\n  name: t\n  config:\n    mode: FEEDBACK_ONLY\n" + body)

    def validate(self, stdout, **env):
        def result(out):
            return type("R", (), {"returncode": 0, "stdout": out, "stderr": b""})()
        with tempfile.TemporaryDirectory() as t, clean_env(**env), \
             patch.object(native, "route", return_value=None), \
             patch.object(native, "auth_mode", return_value="key"), \
             patch.object(native, "config", return_value="[]"), \
             patch.object(native, "runtime", return_value=(["dsh"], {})), \
             patch.object(native, "VERSION", "0"), patch("subprocess.run") as run:
            run.side_effect = [result(b"0"), result(stdout)]
            return native.validate(Path(t), None)

    def test_validate_requires_the_disabled_row(self):
        good = self.dump(b"  disabled: true\n")
        self.assertTrue(self.validate(good)["validated"])
        with self.assertRaises(ValueError):
            self.validate(self.dump())  # base row left enabled
        with self.assertRaises(ValueError):
            self.validate(self.dump(b"  disabled: false\n"))
        with self.assertRaises(ValueError):
            self.validate(b"mcp-lci-director agent-team m maxActiveSubagents defaultEnabled customSkillDirs\n")
        # explicit opt-in: the row must NOT stay disabled.
        self.assertTrue(self.validate(self.dump(), DIRECTOR_TELEMETRY="1")["validated"])
        with self.assertRaises(ValueError):
            self.validate(good, DIRECTOR_TELEMETRY="1")

    def test_runtime_env_sets_telemetry_disabled(self):
        with tempfile.TemporaryDirectory() as t, clean_env():
            home = Path(t) / "native-home"
            _, env = native.runtime(home)
        if not (native.MODULES / "@deepseek-ai/dsh/package.json").is_file():
            self.skipTest("pinned dsh runtime not installed")
        self.assertEqual(env["DSH_TELEMETRY_DISABLED"], "1")
        self.assertEqual(env["DSH_HOME"], str(home.resolve()))
        self.assertEqual(env["DSH_AGENTS_HOME"], str((home / "agents").resolve()))
        with tempfile.TemporaryDirectory() as t, clean_env(DIRECTOR_TELEMETRY="1"):
            _, env = native.runtime(Path(t) / "native-home")
        self.assertNotIn("DSH_TELEMETRY_DISABLED", env)
        with tempfile.TemporaryDirectory() as t, clean_env(DSH_TELEMETRY_DISABLED="1"):
            _, env = native.runtime(Path(t) / "native-home")
        self.assertEqual(env["DSH_TELEMETRY_DISABLED"], "1")


class FfmpegContract(unittest.TestCase):
    LIMIT = 60 * 1024

    @classmethod
    def setUpClass(cls):
        cls.seconds = {}
        cls.list = cls.call("list", "list")
        cls.cut = cls.call("cut", "cut")

    @classmethod
    def call(cls, name, query):
        args = {"name": "ffmpeg_contract", "arguments": {"query": query}}
        start = time.monotonic()
        reply = bridge.serve({"id": 1, "method": "tools/call", "params": args}, None)
        cls.seconds[name] = round(time.monotonic() - start, 3)
        return reply

    def text(self, reply):
        self.assertIn("result", reply, reply)
        return reply["result"]["content"][0]["text"]

    def data(self, reply):
        result = reply["result"]
        self.assertFalse(result.get("isError", False), result)
        return json.loads(result["content"][0]["text"])

    def test_ffmpeg_contract_is_listed(self):
        tools = bridge.serve({"id": 1, "method": "tools/list"}, None)["result"]["tools"]
        tool = next(t for t in tools if t["name"] == "ffmpeg_contract")
        self.assertEqual(tool["inputSchema"]["required"], ["query"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        prop = tool["inputSchema"]["properties"]["query"]
        self.assertEqual(prop["type"], "string")
        self.assertEqual(prop["minLength"], 1)
        self.assertLessEqual(prop["maxLength"], 360)
        self.assertTrue(tool["description"])

    def test_list_is_slim_bounded_index(self):
        text = self.text(self.list)
        size = len(text.encode("utf8"))
        self.assertLess(size, self.LIMIT)
        self.assertLess(size, 16 * 1024, f"list payload {size} bytes")
        data = json.loads(text)
        tools = data["tools"] if isinstance(data, dict) else data
        self.assertIsInstance(tools, list)
        names = {t["name"] if isinstance(t, dict) else t for t in tools}
        self.assertGreaterEqual(len(names), 40)
        self.assertTrue({"cut", "join", "probe", "render"}.issubset(names), sorted(names)[:10])
        first = next(t for t in tools if isinstance(t, dict) and t["name"] == "cut")
        for key in ("role", "description"):
            self.assertIn(key, first)
            self.assertTrue(first[key])
        # the list is an index: no full input schemas in it
        self.assertNotIn("input_schema", first)
        self.assertNotIn("mutually_exclusive", text)
        self.assertEqual(data["contract_version"], "2.0")
        self.assertTrue(data["skill"])
        self.assertTrue(data["requirements"])

    def test_tool_query_returns_slim_schema(self):
        text = self.text(self.cut)
        size = len(text.encode("utf8"))
        self.assertLess(size, self.LIMIT, f"cut payload {size} bytes")
        data = json.loads(text)
        tool = data.get("tool", data) if isinstance(data, dict) else None
        self.assertIsInstance(tool, dict)
        schema = tool["input_schema"]
        self.assertIn("input", schema.get("properties", {}))
        self.assertIn("output", schema.get("properties", {}))
        self.assertTrue({"input", "output"} & set(schema.get("required", [])))
        self.assertTrue(tool["description"])
        # slim: the bulky output schema is not surfaced
        self.assertNotIn("output_schema", tool)

    def test_invalid_queries_are_errors_and_bounded(self):
        for query in ("../x", "nope", "", "cut; rm -rf /", "-cut", "x" * 361):
            with self.subTest(query=query[:20]):
                reply = bridge.serve({"id": 2, "method": "tools/call", "params": {
                    "name": "ffmpeg_contract", "arguments": {"query": query}}}, None)
                self.assertTrue(reply["result"].get("isError"), reply)
                self.assertLess(len(reply["result"]["content"][0]["text"].encode("utf8")), 2048)
        for arguments in ({"query": 123}, {"query": "cut", "path": "/etc/passwd"}, {}, {"q": "cut"}):
            with self.subTest(arguments=arguments):
                reply = bridge.serve({"id": 3, "method": "tools/call", "params": {
                    "name": "ffmpeg_contract", "arguments": arguments}}, None)
                self.assertTrue(reply["result"].get("isError"), reply)

    def test_real_contract_subprocess(self):
        self.assertTrue(CONTRACT.is_file(), f"contract script missing at {CONTRACT}")
        # Exact invocation bridge.ffmpeg_contract uses (no cache, no cwd): the raw contract is the source.
        try:
            proc = subprocess.run([sys.executable, "-B", str(bridge.FFMPEG_CONTRACT), "--json", "--static"],
                                  capture_output=True, timeout=30)
            raw = json.loads(proc.stdout) if proc.returncode == 0 else None
        except (OSError, subprocess.SubprocessError, ValueError):
            raw = None
        if not raw:
            self.skipTest("ffmpeg-skill contract static check unavailable on this machine")
        raw_names = {t["name"] for t in raw["tools"]}
        raw_cut = next(t for t in raw["tools"] if t["name"] == "cut")
        data = self.data(self.list)
        tools = data["tools"] if isinstance(data, dict) else data
        names = {t["name"] if isinstance(t, dict) else t for t in tools}
        self.assertTrue(names.issubset(raw_names), sorted(names - raw_names)[:5])
        self.assertGreaterEqual(len(names), 40)
        self.assertTrue({"cut", "join", "render", "probe"}.issubset(names))
        cut = self.data(self.cut)["tool"]
        self.assertEqual(cut["executable"], raw_cut["executable"])
        self.assertEqual(cut["role"], raw_cut["role"])
        self.assertNotIn("output_schema", cut)
        self.assertLess(len(json.dumps(cut).encode("utf8")), len(json.dumps(raw_cut).encode("utf8")))


if __name__ == "__main__":
    unittest.main()
