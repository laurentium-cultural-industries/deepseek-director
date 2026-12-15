"""Reproduce the two Laurentium SDKs without changing the Verstak checkout."""
import argparse, hashlib, io, json, os, shutil, subprocess, sys, tarfile, tempfile, urllib.request, zipfile
from pathlib import Path, PurePosixPath

HERE=Path(__file__).resolve().parent
HOME=HERE/".creative/eve"
VERSTAK="6ac730079558d3fe45bdfec5e2719124d7f9f113"
URL="https://verstak-eve-harness.vercel.app/harness/eve-kit.zip"
SHA="b7e2a8dea6328fcd4c9a2289cc5405afd7280e45df6aa40f954da6c80770d552"

def harness():
    HOME.mkdir(exist_ok=True,parents=True)
    target=HOME/"eve-kit"
    archive=HOME/"harness.zip"
    if not archive.exists():
        with urllib.request.urlopen(URL,timeout=100) as resp:
            blob=resp.read(20_000_000)
    else: blob=archive.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=SHA: raise ValueError("Unexpected Eve Harness revision. Inspect before updating the pin.")
    if not archive.exists(): archive.write_bytes(blob)
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for f in z.infolist():
            path=PurePosixPath(f.filename)
            if (not path.parts or path.parts[0]!="eve-kit" or ".." in path.parts or "\\" in f.filename or
                ":" in f.filename or f.external_attr>>16 & 0o170000==0o120000):
                raise ValueError("Unexpected path in Eve archive")
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=HOME) as temp:
                z.extractall(temp)
                (Path(temp)/"eve-kit").rename(target)
        for name in z.namelist():
            if not name.endswith("/") and (HOME/name).read_bytes()!=z.read(name):
                raise ValueError("Eve Harness SDK has changed on disk")
    return str(target)

def mix(repo):
    target=HOME/"tools/eve"
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=HOME) as temp:
            data=subprocess.check_output(["git","-C",str(repo),"archive",VERSTAK+":tools/eve"])
            with tarfile.open(fileobj=io.BytesIO(data)) as t:
                if not all((m.isfile() or m.isdir()) and not m.name.startswith("/") and
                           ".." not in PurePosixPath(m.name).parts and "\\" not in m.name and ":" not in m.name for m in t):
                    raise ValueError("Unexpected file in Mix subtree")
                t.extractall(temp,filter="data")
            target.parent.mkdir(parents=True,exist_ok=True)
            Path(temp).rename(target)
    node=shutil.which("node")
    if not node: raise ValueError("Use Node 24 for Eve Mix")
    sdk=HOME/"eve-kit"
    # Mix verifies template IDs, part IDs and upstream archive hashes before writing.
    before=(target/"data/harness.json").read_bytes()
    subprocess.run([node,"scripts/harness.mjs",str(sdk),"--write"],cwd=target,check=True)
    subprocess.run([node,"scripts/harness.mjs",str(sdk)],cwd=target,check=True)
    changed=before!=(target/"data/harness.json").read_bytes()
    if changed or not (target/"dist/cli.js").exists():
        npm=shutil.which("npm.cmd" if os.name=="nt" else "npm")
        if not npm: raise ValueError("Install npm to build Eve Mix")
        subprocess.run([npm,"ci","--no-audit","--no-fund","--ignore-scripts","--prefer-offline"],cwd=target,check=True)
        subprocess.run([npm,"run","build"],cwd=target,check=True)
    return str(target)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verstak",type=Path,default=Path(os.getenv("VERSTAK_ROOT",r"D:\verstak")))
    cli.add_argument("--harness-only",action="store_true")
    a=cli.parse_args()
    print(harness(),flush=True)
    if not a.harness_only: print(mix(a.verstak))
