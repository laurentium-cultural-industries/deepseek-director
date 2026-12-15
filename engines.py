"""Local HyperFrames, Remotion and measure/diff workflows. See ENGINES.md."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / ".creative" / "engines"
NM = BASE / "node_modules"
SKILL = HERE / ".creative" / "packs" / "reverse-any-video" / "SKILL.md"
FALLBACK = Path(os.getenv("DIRECTOR_HF_MODULES",str(HERE.parent/"Motion-21-1215"/"node_modules")))
NAMES = {"hyperframes":"hyperframes", "remotion":"@remotion/cli"}
ENV = {**os.environ,"HYPERFRAMES_NO_TELEMETRY":"1","DO_NOT_TRACK":"1","CI":"true","NO_COLOR":"1"}

def dump(filename, obj):
    filename.write_text(json.dumps(obj,indent=2), encoding="utf-8")

def info(name):
    folder = NM/NAMES[name]
    if name=="hyperframes" and not (folder/"bin"/"hyperframes.mjs").is_file():
        folder=FALLBACK/"hyperframes"
    obj = json.loads((folder/"package.json").read_text(encoding="utf8"))
    b = obj["bin"]
    cli = folder/(b if isinstance(b,str) else b[name])
    return {"version":obj["version"],"path":str(cli.resolve(strict=True))}

def doctor():
    deps = {x:shutil.which(x) for x in ("node","ffprobe","ffmpeg")}
    for key in NAMES:
        try:
            deps[key] = info(key)
        except (OSError,KeyError,ValueError):
            deps[key] = None
    return dict(ok=all(deps.values()), tools=deps, skill=str(SKILL) if SKILL.exists() else None)

def run(args,cwd,log,allow=False):
    with log.open("w",encoding="utf8") as f, log.with_suffix(".err").open("w",encoding="utf8") as err:
        p = subprocess.run(list(map(str,args)),cwd=cwd,env=ENV,stdout=f,stderr=err,timeout=3600)
    if p.returncode and not allow:
        raise ValueError(f"exit {p.returncode}, see {log} and {log.with_suffix('.err')}")
    return p.returncode

def manifest(out):
    data = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,codec_name,nb_frames,avg_frame_rate,duration","-of","json",str(out)]))
    video = data["streams"][0]
    if float(video.get("duration",0))<=0:
        raise ValueError("Render has no duration")
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(out),"-map","0:v:0","-f","null","-"],check=True,timeout=3600)
    with out.open("rb") as f:
        sha=hashlib.sha256()
        for part in iter(lambda:f.read(1024*1024),b""):
            sha.update(part)
        video["sha256"]=sha.hexdigest()
    return video

def stage(dest,engine):
    dest.mkdir(parents=True,exist_ok=True)
    for filename in ["phase.js","DESIGN.md",("index.html" if engine=="hyperframes" else "Phase.jsx")]:
        shutil.copyfile(HERE/"compositions"/filename,dest/filename)
    if engine=="hyperframes":
        gsap=NM/"gsap/dist/gsap.min.js"
        if not gsap.is_file():
            gsap=FALLBACK.parent/"kohaku"/"gsap.min.js"
        shutil.copyfile(gsap,dest/"gsap.min.js")
        shutil.copyfile(NM/"@fontsource-variable/geist/files/geist-latin-wght-normal.woff2",dest/"Geist.woff2")
    return dest if engine=="hyperframes" else dest/"Phase.jsx"

def browser():
    if os.getenv("DIRECTOR_CHROME"):
        return str(Path(os.environ["DIRECTOR_CHROME"]).resolve(strict=True))
    for cache in ("hyperframes/chrome","puppeteer"):
        matches=sorted((Path.home()/".cache"/cache).rglob("chrome-headless-shell.exe"))
        if matches:
            return str(matches[-1])

def render(engine,out,source=None,composition="Phase"):
    out=Path(out).resolve()
    if out.suffix.lower()!=".mp4" or out.exists(): raise ValueError("Choose a new .mp4 output")
    if not re.fullmatch(r"[A-Za-z0-9-]+",composition): raise ValueError("Invalid composition ID")
    out.parent.mkdir(parents=True,exist_ok=True)
    cli=info(engine)
    src=Path(source).resolve(strict=True) if source else stage(BASE/"phase"/engine,engine)
    cmd=["node",cli["path"]]
    if engine=="hyperframes":
        if not (src/"index.html").is_file(): raise ValueError("Expected a project directory with index.html")
        cwd=src
        run(cmd+["lint"],cwd,out.with_suffix(".lint.log"))
        cmd+=["render","--workers","1","--quality","high","--output",out]
    else:
        if not src.is_file() or src.suffix not in (".js",".ts",".tsx",".jsx"): raise ValueError("Expected a JS or TS entry")
        cwd=next((d for d in src.parents if (d/"package.json").is_file()),src.parent)
        cmd+=["render",src,composition,out,"--concurrency=1","--codec=h264"]
        chrome=browser()
        if chrome: cmd+=["--browser-executable="+chrome]
    log=out.with_suffix(".render.log")
    run(cmd,cwd,log)
    result=dict(ok=True,engine=engine,version=cli["version"],source=str(src),output=str(out),log=str(log),video=manifest(out))
    dump(out.with_suffix(".render.json"),result)
    return result

def review_notes(records,out):
    probe=records["probe"]
    cuts=records["cuts"].get("cuts",[])
    events=records["events"]
    lines=["# Reference review", "",
           f"{probe.get('width')} × {probe.get('height')} at {probe.get('fps_text',probe.get('fps'))} fps. "
           f"{probe.get('duration')} seconds. Audio present = {probe.get('audio')}.", "",
           "Inspect the sheets, then play the source at speed. Check the frames immediately before and after each candidate. "
           "The two detectors can disagree about flashes, zooms and dissolves.", ""]
    for photo in records["frames"].get("sheets",[]):
        lines += [f"![Overview](frames/{Path(photo).name})",""]
    if probe.get('vfr'):
        lines += ["Variable frame rate. Use decoded frame timestamps for accurate timing.",""]
    lines += [f"Cut detector found {len(cuts)} boundaries. Event detector labelled {events.get('counts',{}).get('cut','unknown')} cuts.", "",
              "| Candidate frame | Approx. seconds | Inspect and describe |",
              "|---:|---:|---|"]
    for cut in cuts:
        lines.append(f"| {cut.get('frame')} | {cut.get('t')} | Subject, direction, hold and easing |")
    lines += ["", "Use the exact frame index and source frame rate for constant-rate cues. "
              "Open events.json and its strip for changes inside shots. Record what to preserve, what to change, and when each moving element settles."]
    report=out/"REVIEW.md"
    report.write_text("\n".join(lines)+"\n",encoding="utf8")
    return str(report)

def reverse(video,out,compare=None):
    src=Path(video).resolve(strict=True)
    if not src.is_file(): raise ValueError("Expected a local reference file")
    target=Path(compare).resolve(strict=True) if compare else None
    out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=False)
    entry=info("hyperframes")
    cli=["node",entry["path"]]
    records={}
    for op,args in [("probe",[]),("cuts",[]),("events",[]),("frames",["--every","0.5","--out",out/"frames"])]:
        path=out/(op+".json")
        run(cli+["measure",op,src,*args],out,path)
        records[op]=json.loads(path.read_text(encoding="utf-8-sig"))
        if records[op].get("ok") is False:
            raise ValueError(f"Measurement failed, see {path}")
    result=dict(ok=True,engine="hyperframes",version=entry["version"],source=str(src),output=str(out),
                skill=str(SKILL) if SKILL.exists() else None,probe=records["probe"],
                evidence=[str(out/(x+".json")) for x in records],review=review_notes(records,out))
    if target:
        path=out/"diff.json"
        code=run(cli+["diff",src,target,"--json"],out,path,True)
        result.update(ok=code==0,comparison=str(target),diff_exit=code,diff=str(path))
    dump(out/"analysis.json",result)
    return result

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="action",required=True)
    sub.add_parser("doctor")
    rr=sub.add_parser("render")
    rr.add_argument("engine",choices=NAMES)
    rr.add_argument("--source",type=Path)
    rr.add_argument("--composition",default="Phase")
    rr.add_argument("--out",required=True,type=Path)
    rv=sub.add_parser("reverse")
    rv.add_argument("video",type=Path)
    rv.add_argument("--out",required=True,type=Path)
    rv.add_argument("--compare",type=Path)
    args=vars(ap.parse_args(argv))
    fn={"doctor":doctor,"render":render,"reverse":reverse}[args.pop("action")]
    try: result=fn(**args)
    except (OSError,ValueError,KeyError,IndexError,subprocess.SubprocessError) as exc:
        result={"ok":False,"error":str(exc)}
    print(json.dumps(result,indent=2))
    return 0 if result.get("ok") else 1

if __name__=="__main__":
    sys.exit(main())
