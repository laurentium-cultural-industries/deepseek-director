"""Build a silent offline motion review or read back a bounded, film-specific correction."""
import argparse
import base64
from fractions import Fraction
import json
import math
from pathlib import Path
import sys
import tempfile
import subprocess

from receipts import digest, need, read
from steering import pack, LIMIT

HERE = Path(__file__).resolve().parent
MAX_PREVIEWS = 360
FORMAT = "director.frames/1"


def message(sha, notes, count):
    need(isinstance(notes, list) and 1 <= len(notes) <= 8, "Select 1–8 frame notes")
    seen = set()
    rows = []
    for note in notes:
        n, text = note["frame"], note["note"]
        need(type(n) is int and 0 <= n < count and n not in seen, "Invalid or repeated frame")
        need(isinstance(text, str) and text.strip() and "\0" not in text, "Blank or invalid note")
        seen.add(n)
        rows.append((n, " ".join(text.split())))
    header = f"Motion review {sha[:12]} (zero-based frames). Revise only these points.\n"
    return pack(header + "\n".join(f"F{n:04d}  {text}" for n,text in sorted(rows))).decode()


def import_notes(file, movie):
    import proof
    need(file.stat().st_size <= 16384, "Use a Director notes JSON file up to 16 KiB")
    obj = read(file)
    sha = digest(movie)
    need(isinstance(obj,dict) and obj.get("format")==FORMAT,"Unknown note format. Expected "+FORMAT)
    noted = str(obj.get("source_sha256"))[:12]
    need(obj.get("source_sha256")==sha,
         f"Notes are for sha256 {noted} but {movie.name} is {sha[:12]}. Pass the cut the notes were written on.")
    count = len(proof.pts(movie.resolve()))
    need(obj.get("frames")==count and count>0,
         f"Notes cover {obj.get('frames')} frames but {movie.name} decodes to {count} (sha256 {sha[:12]}). "
         "Set frames to the decoded count or rewrite the notes on this cut.")
    need(digest(movie)==sha,f"{movie.name} changed while reading the notes. Retry once it is written.")
    return message(sha,obj["notes"],count)


def choose(count, scan):
    if count <= MAX_PREVIEWS:
        return list(range(count))
    keep = {0,1,2,count-3,count-2,count-1}
    for key in ("near_static","exact_holds"):
        for lo, hi in scan[key]["longest_inclusive"][:8]:
            need(0 <= lo <= hi < count, "Invalid review span")
            keep.update((max(0,lo-1),lo,hi,min(hi+1,count-1)))
    slots = MAX_PREVIEWS-len(keep)
    return sorted(keep | {round((count-1)*i/(slots+1)) for i in range(1,slots+1)})


def selector(ids):
    # A linear sum of 360 predicates exceeds FFmpeg's expression depth on Windows.
    if len(ids)==1:
        return f"eq(n\\,{ids[0]})"
    mid=len(ids)//2
    return f"({selector(ids[:mid])}+{selector(ids[mid:])})"


def build(report, movie, out):
    import proof
    r=read(report)
    sha=digest(movie)
    need(sha==r.get("source_sha256"),"Proof belongs to a different render")
    need("continuity" in r,"Run proof.py with --continuity first")
    src=movie.resolve(strict=True)
    scan=r["continuity"]
    times=proof.pts(src)
    count=len(times)
    need(count>0 and count==r["decoded_frames"] and all(math.isfinite(t) for t in times)
         and sorted(times)==times, "Check the source timestamps")
    ids=choose(count,scan)
    info=next(v for v in r["probe"]["streams"] if v["codec_type"]=="video")
    fps=float(Fraction(info["avg_frame_rate"]))
    need(fps>0,"Invalid frame rate")
    shots=[]
    with tempfile.TemporaryDirectory() as temp:
        # One decode even for longer projects. Limit the longer edge for portrait cuts.
        use="select="+selector(ids)+"," if len(ids)<count else ""
        scale="scale=w='min(960,iw)':h='min(800,ih)':force_original_aspect_ratio=decrease:flags=lanczos"
        # Stay under Windows CreateProcess limits by supplying the expression directly.
        def extract(expr, start):
            proof.ff(src,"-map","0:v:0","-vf",expr+scale,"-fps_mode","passthrough",
                     "-q:v", "4","-threads","2","-start_number",str(start), Path(temp)/"%05d.jpg")
        try:
            extract(use,0)
        except ValueError:
            if not use or next(Path(temp).glob("*.jpg"),None):
                raise
            # Older FFmpeg builds restrict the total size of an expression.
            for start in range(0,len(ids),40):
                extract("select="+selector(ids[start:start+40])+",",start)
        images=sorted(Path(temp).glob("*.jpg"))
        need(len(images)==len(ids),"Frame extraction incomplete")
        for image in images:
            shots.append(base64.b64encode(image.read_bytes()).decode("ascii"))
    need(digest(movie)==sha,"Render changed during review export")
    meta=dict(source=sha, title=movie.stem, count=count, ids=ids, fps=round(fps,4),
              width=info["width"],height=info["height"], scan=scan, passed=r["ok"],
              failures=[str(x)[:180] for x in r["failures"][:6]], budget=LIMIT, format=FORMAT,
              times=[round(times[i]-times[0],6) for i in ids], end=times[-1]-times[0]+1/fps)
    payload=json.dumps(meta,ensure_ascii=True,allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
    fonts=HERE/"studies"/"trace"/"type.css"
    template=(HERE/"screening.html").read_text(encoding="utf8")
    for tag,value in [("/* TYPE */",fonts.read_text(encoding="utf8") if fonts.is_file() else ""),
                      ("/* STRIP */",(HERE/"filmstrip.js").read_text(encoding="utf8")),
                      ("/* SEAM */",(HERE/"seam.js").read_text(encoding="utf8")),
                      ("/* FRAMES */",json.dumps(shots)),("/* META */",payload)]:
        need(template.count(tag)==1,"Invalid review template")
        template=template.replace(tag,value)
    with out.open("xb") as f:
        f.write(template.encode("utf8"))
    return dict(file=str(out),previews=len(ids),frames=count,proof_ok=r["ok"],bytes=out.stat().st_size)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie",type=Path)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--proof",type=Path)
    mode.add_argument("--notes",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.notes:
        need(not a.out,"Preview notes on stdout without --out")
        print(import_notes(a.notes,a.movie))
    else:
        need(a.out and a.out.suffix.lower()==".html","Choose a new HTML file with --out")
        print(json.dumps(build(a.proof,a.movie,a.out)))


if __name__=="__main__":
    try:
        main()
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ZeroDivisionError,StopIteration,
            subprocess.SubprocessError) as e:
        sys.exit(f"Review stopped. {e}")
