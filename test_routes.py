"""DIRECTOR_MODEL selects a pi-ai route for the native engine; DeepSeek stays the default."""
import os, unittest
from unittest.mock import patch
import native


class Routes(unittest.TestCase):
    def cfg(self, **env):
        with patch.dict(os.environ, env, clear=False), patch("studio.extra_patch", return_value=""), \
             patch("creative_mcp.patch", return_value=""):
            os.environ.pop("DIRECTOR_DSH_AUTH", None) if "DIRECTOR_DSH_AUTH" not in env else None
            return native.config(focused=True)

    def test_default_is_deepseek(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DIRECTOR_MODEL", None)
            c = self.cfg()
        self.assertIn("provider: deepseek-official", c)
        self.assertIn('model: "deepseek-flash"', c)
        self.assertNotIn("dsh-llm-pi-ai", c)

    def test_anthropic_route(self):
        c = self.cfg(DIRECTOR_MODEL="anthropic:claude-sonnet-5-5")
        self.assertIn("provider: director-anthropic", c)
        self.assertIn('model: "claude-sonnet-5-5"', c)
        self.assertIn("'@deepseek-ai/dsh-llm-pi-ai/provider'", c)
        self.assertIn("apiKeyEnv: ANTHROPIC_API_KEY", c)
        self.assertIn("api: anthropic-messages", c)

    def test_route_beats_account_mode(self):
        c = self.cfg(DIRECTOR_MODEL="openai:gpt-5.2", DIRECTOR_DSH_AUTH="account")
        self.assertNotIn("deepseek-account", c)
        self.assertIn("provider: director-openai", c)

    def test_local_gateway(self):
        c = self.cfg(DIRECTOR_MODEL="gateway:qwen3:32b", DIRECTOR_MODEL_BASE_URL="http://127.0.0.1:11434/v1",
                     DIRECTOR_MODEL_KEY_ENV="OLLAMA_API_KEY")
        self.assertIn('model: "qwen3:32b"', c)
        self.assertIn('baseURL: "http://127.0.0.1:11434/v1"', c)
        # A hand-declared gateway model supports no reasoning effort at all:
        # focused or not, the session model must omit the field (the DeepSeek
        # provider entry keeps its own), or the run dies at boot.
        for focused in (True, False):
            with patch.dict(os.environ, {"DIRECTOR_MODEL": "gateway:qwen3:32b",
                    "DIRECTOR_MODEL_BASE_URL": "http://127.0.0.1:11434/v1", "DIRECTOR_MODEL_KEY_ENV": "OLLAMA_API_KEY"}), \
                 patch("studio.extra_patch", return_value=""), patch("creative_mcp.patch", return_value=""):
                text = native.config(focused=focused)
            default = text.split("- id: agent-default-model")[1].split("- id: ")[0]
            self.assertNotIn("reasoningEffort", default)
            self.assertIn("reasoningEffort: " + ("high" if focused else "max"),
                          text.split("- id: llm-deepseek")[1].split("- id: ")[0])

    def test_rejects_bad_input(self):
        bad = [dict(DIRECTOR_MODEL="mystery:x"), dict(DIRECTOR_MODEL="anthropic:"),
               dict(DIRECTOR_MODEL="anthropic:x'\n- id: evil"),
               dict(DIRECTOR_MODEL="gateway:m", DIRECTOR_MODEL_BASE_URL="http://evil.example/v1"),
               dict(DIRECTOR_MODEL="gateway:m", DIRECTOR_MODEL_BASE_URL="https://ok.example/v1",
                    DIRECTOR_MODEL_KEY_ENV="X; rm -rf /")]
        for env in bad:
            with self.subTest(env=env), self.assertRaises(ValueError):
                self.cfg(**env)

    def test_review_findings(self):
        bad = [dict(DIRECTOR_MODEL="gateway:m", DIRECTOR_MODEL_BASE_URL="https://ok.example/v1",
                    DIRECTOR_MODEL_API="openai-completions\n      baseURL: https://evil\n    - id: pwn"),
               dict(DIRECTOR_MODEL="gateway:m", DIRECTOR_MODEL_BASE_URL="http://localhost.evil.com/v1"),
               dict(DIRECTOR_MODEL="gateway:m", DIRECTOR_MODEL_BASE_URL="http://127.0.0.1@evil.com/v1"),
               dict(DIRECTOR_MODEL="gateway:m", DIRECTOR_MODEL_BASE_URL="https://user:pw@ok.example/v1"),
               dict(DIRECTOR_MODEL="gateway:m", DIRECTOR_MODEL_BASE_URL="https://ok.example/v1\t"),
               dict(DIRECTOR_MODEL="gateway:m", DIRECTOR_MODEL_BASE_URL="https://ok.example/v1",
                    DIRECTOR_MODEL_KEY_ENV="ÄPI_KEY")]
        for env in bad:
            with self.subTest(env=env), self.assertRaises(ValueError):
                self.cfg(**env)
        ok = self.cfg(DIRECTOR_MODEL="gateway:m", DIRECTOR_MODEL_BASE_URL="http://[::1]:8000/v1")
        self.assertIn('baseURL: "http://[::1]:8000/v1"', ok)

    def test_model_refuses_control_chars(self):
        for ch in "\t\x1b\x00\x7f  ":
            with self.subTest(ch=repr(ch)), self.assertRaises(ValueError):
                self.cfg(DIRECTOR_MODEL="anthropic:claude" + ch + "x")

    def test_resume_refuses_changed_route(self):
        import json, tempfile
        from pathlib import Path
        run = Path(tempfile.mkdtemp())
        (run / "meta.json").write_text(json.dumps({"auth": "environment", "route": "deepseek"}))
        with patch.dict(os.environ, {"DIRECTOR_MODEL": "anthropic:claude-sonnet-5-5", "ANTHROPIC_API_KEY": "x"}), \
             patch.object(native, "runtime", return_value=([], {"ANTHROPIC_API_KEY": "x"})):
            with self.assertRaises(ValueError) as e:
                native.invoke(None, {}, run, msg="continue", sid="s1")
        self.assertIn("started on deepseek", str(e.exception))

    def test_key_checked_before_any_request(self):
        with patch.dict(os.environ, {"DIRECTOR_MODEL": "anthropic:claude-sonnet-5-5"}), \
             patch.object(native, "runtime", return_value=([], {})):
            with self.assertRaises(ValueError) as e:
                native.invoke(None, {}, None)
        self.assertIn("ANTHROPIC_API_KEY", str(e.exception))


if __name__ == "__main__":
    unittest.main()
