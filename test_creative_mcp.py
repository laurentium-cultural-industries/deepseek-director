"""No credentials or desktop packages needed. For live reads run creative_mcp.py doctor."""
import json
from pathlib import Path
import unittest
from unittest import mock

import creative_mcp as m


class CreativeTests(unittest.TestCase):
    def test_nothing_installed(self):
        with mock.patch.object(m, "node", return_value=None):
            self.assertEqual({}, m.servers())
            self.assertEqual("", m.patch())
            self.assertFalse(m.doctor()["ok"])

    def test_configuration(self):
        with (mock.patch.object(m, "node", return_value="node"),
              mock.patch.object(Path, "is_dir", return_value=True),
              mock.patch.object(Path, "is_file", return_value=True),
              mock.patch.dict(m.os.environ, {"DEEPSEEK_API_KEY": "sensitive-sentinel"})):
            cfg = m.servers()
            rows = m.patch()
            self.assertEqual(set(cfg), {"opendesign", "openmotion"})
            self.assertEqual(rows.count("toolLoading: on-demand"), 2)
            self.assertEqual(rows.count("transport: stdio"), 2)
            self.assertNotIn("sensitive-sentinel", rows)
            self.assertNotIn("DEEPSEEK_API_KEY", m.clean_env({}))
            self.assertEqual(cfg["openmotion"]["env"]["MOTION_TEMPLATE_SOURCE"], "repository")
            self.assertIn("mcp-opendesign", rows)
            self.assertEqual(cfg["openmotion"]["env"]["OPENMOTION_TELEMETRY"], "0")

    def test_catalog_only(self):
        def send(req):
            self.assertEqual(req["method"], "tools/list")
            return m.response(req["id"], {"tools": [{"name": x} for x in ("delete_project","list_skills","start_run")]})
        packet = {"jsonrpc":"2.0","id":1,"method":"tools/list"}
        tools = m.forward(packet, send)["result"]["tools"]
        self.assertEqual(["list_skills", "search_catalog", "read_catalog"], [t["name"] for t in tools])
        for method, params in [("tools/call", {"name":"start_run"}),
                               ("tools/call", {"name":"delete_project"}),
                               ("resources/read", {"uri":"file:///etc/passwd"}),
                               ("tools/call", {"name":"read_catalog","arguments":{"uri":"od://focus/active"}})]:
            self.assertIn("error", m.forward(dict(packet, method=method, params=params), send))

    def test_search_and_read(self):
        uri = "od://design-systems/agentic/DESIGN.md"
        resources = [{"uri": uri, "name": "Example"}, {"uri":"od://skills/template-intro/SKILL.md","name":"Intro"}]
        def send(req):
            if req["method"] == "resources/list":
                return m.response(req["id"], {"resources":resources})
            self.assertEqual(req["method"], "resources/read")
            self.assertEqual(req["params"]["uri"], uri)
            return m.response(req["id"], {"contents":[{"text":"source body"}]})
        def call(name, **args):
            return m.forward({"id": 3, "method":"tools/call", "params":{"name":name,"arguments":args}},send)["result"]["content"][0]["text"]
        result = json.loads(call("search_catalog",query="AGENTIC",kind="systems"))
        self.assertEqual(result["total"], 1)
        self.assertEqual(call("read_catalog",uri=result["items"][0]["uri"]), "source body")
        self.assertEqual(m.search(resources,{"kind":"templates"})["total"],1)

    def test_bad_tool_reply_fails_doctor(self):
        def fail(method, _):
            return {"initialize":{"serverInfo":{"name":"open-design","version":"1"},"protocolVersion":m.PROTOCOL},
                    "notifications/initialized":{},
                    "tools/list":{"tools":[m.SEARCH,m.READ,{"name":"list_skills"}]},
                    "tools/call":{"isError":True,"content":[{"text":"denied"}]}}[method]
        with self.assertRaises(RuntimeError):
            m.inspect_connection(m.DESIGN, fail)

    def test_motion_reads_a_discovered_workflow(self):
        uri = "openmotion://workflow/production/start"
        def reply(method, params):
            if method=="resources/read":
                self.assertEqual(params, {"uri":uri})
                return {"contents":[{"text":json.dumps({"documentId":"test","content":"body"})}]}
            return {"initialize":{"serverInfo":{"name":"openmotion","version":"1"},"protocolVersion":m.PROTOCOL},
                    "notifications/initialized":{},
                    "tools/list":{"tools":[{"name":"openmotion_list_templates"}]},
                    "resources/list":{"resources":[{"uri":uri}]}}[method]
        self.assertTrue(m.inspect_connection(m.MOTION, reply)["ok"])

    def test_unexpected_server_identity(self):
        with self.assertRaises(RuntimeError):
            m.inspect_connection(m.DESIGN, lambda *_: {"serverInfo":{"name":"wrong"}})


if __name__ == "__main__":
    unittest.main()
