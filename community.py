"""Mirror complete community packs and editable blocks, preserving upstream relative paths."""
import argparse, json, tempfile, concurrent.futures as cf
from urllib.parse import quote
from urllib.request import urlopen
from pathlib import Path
from packs import require, manifest, download, safe, BASE
TARGET=BASE/".creative"/"community"
LOCK=BASE/"community.lock.json"
def index(lock):
    for s in lock["sources"]:
        namespace=s["repo"].split("/")[1]
        for group, names in s["groups"].items():
            for name in names:
                key=name if namespace!="remocn" or name=="remocn" else "remocn-"+name
                yield key,safe(namespace+"/"+group+"/"+name),s["repo"]+"@"+s["commit"]
def verify(path, lock):
    entries=list(index(lock))
    require(len({k for k,_,_ in entries})==len(entries),"Duplicate skill name")
    for key,rel,_ in entries:
        require((path/rel/"SKILL.md").stat().st_size>0,"Missing "+key)
    actual=manifest(path)
    require(actual==lock["manifest"],f"Community content differs from lock {actual}")
    return {"skills":len(entries),**actual}
def fetch(stage,lock):
    tasks={}
    for s in lock["sources"]:
        repo,rev=s["repo"],s["commit"]
        with urlopen(f"https://api.github.com/repos/{repo}/git/trees/{rev}?recursive=1",timeout=45) as f: tree=json.load(f)
        require(tree["sha"]==rev and not tree["truncated"],"Unexpected tree")
        roots=tuple(g+"/"+n+"/" for g,names in s["groups"].items() for n in names)
        for x in tree["tree"]:
            p=x["path"]
            if x["type"]=="tree" or not (p.startswith(roots) or p in ("LICENSE","NOTICE")): continue
            require(x["mode"] in ("100644","100755"),"Unsupported object")
            dest=stage/repo.split("/")[1]/safe(p)
            require(dest not in tasks,"Duplicate file")
            tasks[dest]=(f"/{repo}/{rev}/"+quote(p),x["sha"],x["size"])
    with cf.ThreadPoolExecutor(max_workers=8) as workers:
        list(workers.map(download,tasks.items()))
def run(install=False):
    lock=json.loads(LOCK.read_text(encoding="utf-8-sig"))
    require(lock["format"]==1 and "manifest" in lock,"Missing community lock")
    if install and not TARGET.exists():
        TARGET.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=TARGET.parent) as tmp:
            stage=Path(tmp)/"new"
            fetch(stage,lock)
            verify(stage,lock)
            require(not TARGET.exists(),"Destination changed")
            stage.rename(TARGET)
    return verify(TARGET,lock)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install",action="store_true")
    print(json.dumps(run(parser.parse_args().install)))
