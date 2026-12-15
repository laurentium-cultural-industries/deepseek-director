"""Regression for the sample download, separate edited packet and the local reader."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import agent
import director

class SampleRoundtrip(unittest.TestCase):
    def test_loom_and_prism(self):
        bundle=Path(__file__).resolve().parent/"studies"/"loom"
        # Only the checked-in page is run here, never user-provided HTML or packet text.
        js="""
        const fs=require('node:fs'), vm=require('node:vm')
        const script=fs.readFileSync(process.argv[1],'utf8').split('<script>')[1].split('const tools=[')[0]
        let saved
        const context={TextEncoder,Blob,document:{querySelector:()=>({})},URL:{createObjectURL:b=>{saved=b}}}
        vm.runInNewContext(script,context,{timeout:3000})
        saved.text().then(text=>process.stdout.write(text))
        """
        raw=subprocess.check_output(["node","-e",js,str(bundle/"Loom.html")],timeout=60)
        with tempfile.TemporaryDirectory() as tmp, patch.object(agent,"ROOT",Path(tmp).resolve()/"work"), \
                patch.object(director,"BASE",Path(tmp).resolve()/"state"):
            for content in (raw,(bundle/"Prism.json").read_bytes()):
                packet=json.loads(content)
                self.assertEqual(packet["schema"],"director.job/1")
                with self.assertRaises(ValueError):
                    agent.call("director_start",dict(packet,command="untrusted"))
                assignment=agent.call("director_start",packet)
                self.assertEqual(assignment["action"],"edit")
                self.assertEqual(Path(assignment["target"]).name,packet["target"])
                self.assertIn(packet["task"],assignment["brief"])
                self.assertEqual(assignment,agent.call("director_start",packet))
            for other in ("director.cut/1","director.frames/1"):
                with self.assertRaises(ValueError):
                    agent.validate("director_start",dict(packet,schema=other))

if __name__=="__main__":
    unittest.main()
