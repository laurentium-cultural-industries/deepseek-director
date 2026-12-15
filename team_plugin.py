"""Configure Director as an additive patch in the existing model-delegate installation."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess
import studio

def install(root, write=False):
    root=Path(root).resolve()
    target=root/"config/dsh-director-max.patch.yml"
    for p in (root/"bin/mdl",root/"config/dsh-team.patch.yml",root/"config/dsh-max.patch.yml",
              root/"dsh-home/profiles/headless/cordis.patch.yml",root/"dsh/node_modules/.bin/dsh"):
        if not p.is_file():raise ValueError(f"Missing {p}")
    body=("# DeepSeek Director overlay v2\n"+(root/"config/dsh-max.patch.yml").read_text(encoding="utf8").rstrip()+
      "\n- id: subagent\n  config:\n    maxActiveSubagents: 7\n    maxDepth: 1\n"+studio.extra_patch(True))
    expected=hashlib.sha256(body.encode()).hexdigest()
    if target.exists() and target.read_text(encoding="utf8")!=body:
        raise ValueError("Existing overlay differs. Preserve it for live sessions and review between jobs.")
    if write and not target.exists():
        env={k:v for k,v in os.environ.items() if not k.endswith(("_KEY","_TOKEN","_SECRET","_PASSWORD"))}
        env["DSH_HOME"]=str(root/"dsh-home")
        import tempfile
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            candidate=Path(tmp)/"candidate.yml"
            candidate.write_text(body,encoding="utf8")
            p=subprocess.run([str(root/"dsh/node_modules/.bin/dsh"),"--profile","headless",
              "--patch",str(root/"config/dsh-team.patch.yml"),"--patch",str(candidate),"--dump-config"],
              env=env,capture_output=True,timeout=90)
            if p.returncode or not all(x in p.stdout for x in (b'mcp-lci-director',b'maxActiveSubagents',b'defaultEnabled')):
                raise ValueError("Combined configuration rejected. Original profile unchanged.")
            with target.open("x",encoding="utf8") as f:f.write(body)
    return {"path":str(target),"sha256":expected,"installed":target.is_file(),"team":True,
            "effort":"director-max","changed_live_profile":False}

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path("/workspace/model-delegate"))
    ap.add_argument("--install",action="store_true")
    a=ap.parse_args()
    print(json.dumps(install(a.root,a.install),indent=2))
