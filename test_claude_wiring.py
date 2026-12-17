"""Claude's .mcp.json entry starts Director's worker port and completes one job over stdio."""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent

class ClaudeWiring(unittest.TestCase):
    def test_mcp_json_entry_runs_a_job(self):
        entry = json.loads((HERE/".mcp.json").read_text())["mcpServers"]["director"]
        self.assertEqual(entry["args"][-2:], ["agent.py", "serve"])
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "DIRECTOR_STATE": str(Path(tmp, "state")), "DIRECTOR_AGENT_ROOT": str(Path(tmp, "work"))}
            p = subprocess.Popen([sys.executable, *entry["args"]], cwd=HERE, env=env, text=True,
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            n = 0
            def rpc(method, params=None):
                nonlocal n; n += 1
                p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params or {}}) + "\n"); p.stdin.flush()
                return json.loads(p.stdout.readline())
            def tool(name, args):
                return json.loads(rpc("tools/call", {"name": name, "arguments": args})["result"]["content"][0]["text"])
            try:
                self.assertEqual(rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "claude", "version": "1"}})["result"]["serverInfo"]["name"], "director-local")
                names = {t["name"] for t in rpc("tools/list")["result"]["tools"]}
                self.assertEqual(names, {"director_start", "director_next", "director_deliver", "director_check"})
                job = tool("director_start", {"id": "claude-wire", "worker": "claude", "lane": "code", "target": "hello.html",
                                              "task": "Make a minimal HTML page titled Hello.", "schema": "director.job/1"})
                self.assertEqual(job["action"], "edit")
                html = "<!doctype html><html><head><title>Hello</title></head><body><h1>Hello</h1></body></html>\n"
                tool("director_deliver", {"id": "claude-wire", "worker": "claude", "token": job["token"], "note": "Wiring test.", "source": html})
                self.assertEqual(tool("director_check", {"id": "claude-wire"})["action"], "open_for_review")
            finally:
                p.stdin.close(); p.wait(timeout=30)

if __name__ == "__main__":
    unittest.main()
