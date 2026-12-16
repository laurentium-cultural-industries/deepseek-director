"""Studio integration checks, no model or network needed."""
import contextlib, hashlib, io, json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import bridge, catalog, director, native, studio, team_plugin
from receipts import read

class StudioTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p=Path(t.name)
        local=patch.multiple(director,BASE=self.p/"state",RUNS=self.p/"runs")
        local.start()
        self.addCleanup(local.stop)
        self.args=["init","test","--lane","site","--project","verstak-studio","--engine","native","--cwd",str(self.p),
                   "--task","Accessibility review","--require","git=git diff --check"]

    def runjob(self,*args):
        with contextlib.redirect_stdout(io.StringIO()):
            director.main([*self.args,*args])
        return read(self.p/"state/test/job.json")

    def test_team_patch(self):
        profile=native.config()
        for token in ("agent-team","defaultEnabled: true","maxActiveSubagents: 7","maxDepth: 1","reasoningEffort: max","customSkillDirs"):
            self.assertIn(token,profile)
        j=self.runjob("--visual-scope","src/art","--behaviour-scope","src/state")
        self.assertEqual(j["team_plan"][3]["blockedBy"],["visual","behaviour"])
        self.assertTrue(j["team_plan"][4]["readOnly"])

    def test_native_eve_endpoint(self):
        url="http://127.0.0.1:49183/eve/v1/mcp"
        with patch.dict(os.environ, DIRECTOR_EVE_MCP_URL=url):
            for mode in (True,False):
                patch_text=studio.extra_patch(mode)
                self.assertIn(url,patch_text)
                self.assertIn("streamable-http",patch_text)
        for bad in ["http://127.0.0.1:70000/eve/v1/mcp",url+"?token=test","https://example.net/eve/v1/mcp"]:
            with patch.dict(os.environ,DIRECTOR_EVE_MCP_URL=bad):
                with self.assertRaises(ValueError):studio.extra_patch()

    def test_overlapping_scopes(self):
        for first,second in [("src","src/ui"),("a/a","A"),("../work","ok")]:
            with self.assertRaises(ValueError):self.runjob("--visual-scope",first,"--behaviour-scope",second)

    def test_mcp_read(self):
        def call(x):
            return bridge.serve({"id":3,"method":"tools/call","params":{"name":"studio_read","arguments":{"address":x}}},None)["result"]
        page=call("director-studio/SKILL.md")
        self.assertIn("Open",json.loads(page["content"][0]["text"])["text"])
        self.assertTrue(call("director-studio/../../../../README.md")["isError"])
        self.assertTrue(call("director-studio/../SKILL.md")["isError"])
        self.assertEqual(catalog.search("director-studio")[0]["skill"],"director-studio")

    def test_route(self):
        self.assertIn("reverse-any-video",catalog.resolve("motion","Reverse-analyse the reference film")["skills"])
        self.assertIn("remotion-markup/compositions.md",catalog.resolve("motion","Compose layers in Remotion")["documents"])
        self.assertEqual(catalog.resolve("motion","FFrames study")["skills"][0],"fframes-video")

    def test_saved_cue(self):
        rows=catalog.ui_index()
        c={"version":1,"skills":rows,"selected":"eve-composition","project":{"features":["Intro","Hold"]},"framesPerFeature":42}
        p=self.p/"cue.json"
        p.write_text(json.dumps(c))
        j=self.runjob("--cue",str(p),"--eve","coding-agent")
        self.assertEqual(j["cue"]["durationInFrames"],84)
        next(r for r in rows if r["name"]=="eve-composition")["sha256"]="wrong"
        p.write_text(json.dumps(c))
        with self.assertRaises(ValueError):catalog.cue(p)

    def test_mdl_overlay(self):
        for f in ("bin/mdl","config/dsh-max.patch.yml","config/dsh-team.patch.yml","dsh-home/profiles/headless/cordis.patch.yml","dsh/node_modules/.bin/dsh"):
            p=self.p/f
            p.parent.mkdir(exist_ok=True,parents=True)
            p.touch()
        path=Path(team_plugin.install(self.p)["path"])
        self.assertFalse(path.exists())
        path.write_text("User changes")
        with self.assertRaises(ValueError):team_plugin.install(self.p,True)
        self.assertEqual(path.read_text(),"User changes")

    def test_generated_bundle(self):
        with patch.object(studio,"STATE",self.p):
            result=studio.configure()
            plugin=Path(result["plugin"])
            self.assertIn("lci-director",read(plugin/".mcp.json")["mcpServers"])
            self.assertEqual({p.parent.name for p in plugin.glob("skills/*/SKILL.md")},
                             {"director-studio","eve-composition","film-reverse","director-worker"})
            port=read(plugin/".mcp.json")["mcpServers"]["director_local"]
            self.assertEqual(port["args"],["-B",str(studio.HERE/"agent.py"),"serve"])
            self.assertEqual(port["env"],{"DIRECTOR_STATE":str(self.p)})
            self.assertNotIn("director_local",read(self.p/"director.mcp.json")["mcpServers"])
            self.assertNotIn("DEEPSEEK_API_KEY",(plugin/".mcp.json").read_text())

    def test_community(self):
        import community
        lock=read(community.LOCK)
        entries=dict((name,rel) for name,rel,_ in community.index(lock))
        self.assertEqual(len(entries),19)
        self.assertIn("remocn-video",entries)
        self.assertNotIn("video",entries)
        self.assertTrue(str(entries["agent-wrapped"]).replace(chr(92),"/").startswith("hyperframes/skills/community"))
        if community.TARGET.is_dir():
            self.assertEqual(community.run()["skills"],19)
            self.assertIn("source",catalog.document("remocn/SKILL.md"))
            self.assertIn("source",catalog.document("frost-sequence-camera-orbit/SKILL.md"))

    def test_hyperframes_skill_root_is_composed(self):
        root=studio.CREATIVE/"hyperframes/skills"
        text=studio.extra_patch(False)
        self.assertIn("skill-filesystem",text)
        self.assertIn(str(root),text)
        c=json.loads(text.split("customSkillDirs: ",1)[1].split("\n",1)[0])
        self.assertTrue(any(root in Path(x).parents or str(root)==x for x in c))
        # The flagship reverse skill is installed under that root with its name preserved.
        self.assertTrue((root/"reverse-any-video/SKILL.md").is_file())
        if root.is_dir():
            self.assertIn("reverse-any-video",catalog.skills())

    def test_registry_privacy(self):
        with self.assertRaises(ValueError):catalog.public_find("private@example.test")

if __name__=="__main__": unittest.main()
