"""Make a standalone Director review board. Uses local capture files only."""
import argparse, base64, csv, hashlib, json, re, struct
from pathlib import Path


def png(root, name, digest=None):
    f = (root / name).resolve(strict=True)
    if not f.is_relative_to(root) or f.suffix.lower() != ".png":
        raise ValueError("Expected a local PNG")
    data = f.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or data[-8:] != b"IEND\xaeB\x60\x82":
        raise ValueError("Invalid PNG")
    if digest is not None and hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Screenshot hash mismatch")
    w, h = struct.unpack(">II", data[16:24])
    return dict(src="data:image/png;base64," + base64.b64encode(data).decode(), w=w, h=h)


def collect(path, kind):
    path = path.resolve(strict=True)
    root = path.parent
    d = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = []
    if kind == "Web":
        checks = {x["id"]: x for x in d["checks"]}
        for c in d["captures"]:
            width, theme, state = int(c["width"]), c["theme"], c["state"]
            if not re.fullmatch(r"[a-z0-9_-]+", theme) or not re.fullmatch(r"[a-z0-9_-]+", state):
                raise ValueError("Bad capture label")
            key = f"{width}-{theme}"
            check = checks.get(key, {})
            details = check.get("textChecks", {})
            notes = []
            for k, label, unit in [("low", "Contrast", "∶1"), ("small", "Type", " px"), ("smallTargets", "Target", " px")]:
                if details.get(k):
                    node, *v = details[k][0]
                    notes.append(f"{label} · {node} · " + " × ".join(map(str, v)) + unit)
            if check.get("overflow"):
                notes.append(f"Overflow · {check['overflow']} px")
            if check.get("auth") or check.get("empty"):
                notes.append("Check access and page content")
            if check.get("errors"):
                notes.append(f"{len(check['errors'])} browser error(s)")
            if not re.fullmatch("[0-9a-f]{64}", c["sha256"]):
                raise ValueError("Missing screenshot hash")
            img = png(root, c["file"], c["sha256"])
            if (img["w"], img["h"]) != (width, c["height"]):
                raise ValueError("Viewport mismatch")
            rows.append(dict(**img, key=width, theme=theme, state=state,
                             notes=notes, loc=f"{width} × {img['h']} / {theme} / {state}"))
    else:
        groups = {}
        for sheet, frames in d["sheets"].items():
            for n in frames:
                if type(n) is not int or n < 0:
                    raise ValueError("Bad frame index")
                groups.setdefault(n, "Overview")
                if re.fullmatch(r"scene-\d+\.png", sheet):
                    groups[n] = f"Scene {sheet[6:-4]}"
        table = (root / "frames.tsv").resolve(strict=True)
        if not table.is_relative_to(root):
            raise ValueError("Frame table outside report directory")
        with table.open(encoding="utf-8-sig") as f:
            pts = {int(r["index"]): float(r["pts_seconds"]) for r in csv.DictReader(f, delimiter="\t")}
        for n, group in sorted(groups.items()):
            img = png(root, f"phone/f{n:04d}.png")
            rows.append(dict(**img, key=n, group=group,
                             loc=f"{group} / f{n:04d} / {pts[n]:.3f} s"))
    if not rows:
        raise ValueError(f"No {kind} captures")
    return dict(rows=rows, ok=d.get("ok") is True and not d["failures"], flags=len(d["failures"]))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--web", type=Path)
    cli.add_argument("--film", type=Path)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    if not (args.web or args.film) or args.out.suffix.lower() != ".html":
        cli.error("Supply --web or --film and a new --out file ending in .html")
    data = {k: collect(p, k) for k, p in [("Web", args.web), ("Film", args.film)] if p}
    payload = json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    with args.out.open("x", encoding="utf-8") as f:
        f.write(HTML.replace("__DATA__", payload))
    print(args.out, {k: len(v["rows"]) for k, v in data.items()})


HTML = r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<title>Director · Visual review</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#111;background:white;font:14px Geist,Arial,sans-serif;--ink:#101111;--a:#36e6cf;--line:#dedede}
header,nav,.row,.bar,#size,.strip{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
header{background:var(--ink);padding:0 24px;color:white;gap:24px}
strong{font-size:20px;letter-spacing:-.9px;display:flex;align-items:center;gap:12px}
strong:before{content:"";width:22px;height:21px;background:repeating-linear-gradient(90deg,var(--a) 0 5px,transparent 5px 8px);transform:skew(-16deg)}
button,select,input,textarea{font:inherit;border:1px solid #ccc;background:white;color:#111;border-radius:4px}
button,select{cursor:pointer;padding:8px 12px;font-weight:600;font-size:13px;min-height:34px}
button:hover{background:#ddd}button:disabled{opacity:.48;cursor:default}button[aria-pressed=true]{background:#111;color:white;border-color:#111}
nav button,nav button:hover{background:none;color:#bbb;border:none;border-radius:0;padding:20px 14px 17px;border-bottom:3px solid transparent}
nav button[aria-pressed=true],nav button:hover{color:white;border-bottom-color:var(--a)}
small,.meta,#pos{font:11px/1.5 Consolas,monospace;letter-spacing:.04em;text-transform:uppercase}
header small,#zoom,#pos{margin-left:auto}header small{color:var(--a)}
main{display:grid;grid-template-columns:minmax(0,1fr) 346px;min-height:calc(100dvh - 56px)}
section{display:flex;flex-direction:column;border-right:1px solid var(--line);min-width:0}
.bar,.strip{padding:12px 18px;gap:10px;border-bottom:1px solid var(--line)}
#view{height:max(390px,calc(100dvh - 232px));overflow:auto;display:flex;background:radial-gradient(#d9d9d9 .8px,transparent 1px) 0 0/14px 14px,#f3f4f4;padding:22px;flex:1 1 auto;min-height:0}
#asset{margin:auto;display:block;max-height:100%;max-width:100%;object-fit:contain;box-shadow:0 4px 16px #0002;cursor:zoom-in}
#view.actual #asset{max-width:none;max-height:none;flex-shrink:0;cursor:zoom-out}
#asset.film{width:100%}#view.actual #asset.film{width:auto}
.strip{border-block:1px solid var(--line);flex-wrap:nowrap}#range{flex:1;min-width:40px;accent-color:#111}
#loc{font-weight:600;letter-spacing:-.2px;font-variant-numeric:tabular-nums}
footer{padding:12px 18px;font-size:12px;color:#545454;line-height:1.5}
aside{min-width:0;padding:22px;overflow-wrap:anywhere}h1{font-size:27px;letter-spacing:-1px;margin:6px 0 12px}
.meta{font-weight:600;color:#555}p{font-size:13px;color:#525252;line-height:1.45;margin:8px 0 14px}
#notes div{font:12px/1.55 Consolas,monospace;padding:5px 0;border-top:1px solid var(--line)}
hr{border:0;border-top:1px solid var(--line);margin:20px 0}
label{display:block;font-size:13px;font-weight:bold;margin:13px 0 5px}
textarea{width:100%;padding:10px;resize:vertical;line-height:1.4;font-size:14px;min-height:68px;display:block}
#copy{margin-top:14px;width:100%;border:none;background:var(--a);font-size:14px;min-height:41px}
#copy:hover{box-shadow:inset 0 0 0 1px black}
summary{cursor:pointer;margin:12px 0;font-size:13px}#msg{margin-top:8px;font-size:13px}
:focus-visible{outline:3px solid black;outline-offset:2px}nav :focus-visible{outline-color:var(--a)}
@media(max-width:950px){main{display:block}#view{height:59dvh}aside{border-top:1px solid var(--line)}header{gap:12px;padding:0 16px}}
@media(max-width:600px){header small{display:none}.strip{flex-wrap:wrap}.strip #loc{width:100%;order:-1}.bar{gap:6px;padding:10px}#size{gap:4px}button,select{padding-inline:8px}#view{padding:10px}}
</style>
<header><strong>Director</strong><nav id="tabs"></nav><small>Local review / manual decision</small></header>
<main><section>
<div class="bar"><div id="size"></div><div id="modes" class="row"></div><button id="zoom">1:1</button></div>
<div id="view"><img id="asset" alt="Selected capture"></div>
<div class="strip"><button id="back" aria-label="Previous capture">←</button><button id="next" aria-label="Next capture">→</button>
<b id="loc"></b><input id="range" aria-label="Capture" type="range" min="0"><span id="pos"></span></div>
<footer id="hint"></footer></section>
<aside><div class="meta" id="meta"></div><h1 id="title"></h1><div id="notes"></div><p id="detail"></p>
<hr><div class="meta">Steer the current team</div>
<label for="issue">Observed defect</label><textarea id="issue" rows="3" placeholder="Where does the result miss the brief?"></textarea>
<label for="fix">Smallest repair</label><textarea id="fix" rows="3" placeholder="Name the change and what must stay intact."></textarea>
<button id="copy">Copy steer ↗</button><div id="msg" role="status"></div>
<details id="draft"><summary>Review message</summary><textarea id="preview" rows="8" readonly aria-label="Steer text"></textarea></details>
<p>Notes stay in this tab until reload. Copying sends nothing. Acceptance stays with the supervisor.</p></aside></main>
<script type="application/json" id="data">__DATA__</script>
<script>
const $=id=>document.getElementById(id), data=JSON.parse($('data').textContent)
let tab=Object.keys(data)[0], at=0, rows, film, current
const positions={}
function button(parent,label,active,fn){
 const b=document.createElement('button')
 b.textContent=label;b.onclick=fn;b.setAttribute('aria-pressed',active);$(parent).append(b)
}
function select(values,value,fn,label){
 const s=document.createElement('select');s.setAttribute('aria-label',label)
 for(const v of new Set(values))s.add(new Option(v,v,false,value===v))
 s.onchange=()=>fn(s.value);$('modes').append(s)
}
function show(i){
 const d=data[tab]; rows=d.rows; film=tab==='Film'
 at=positions[tab]=Math.min(rows.length-1,Math.max(i,0))
 const c=current=rows[at]
 for(const id of ['tabs','size','modes','notes'])$(id).replaceChildren()
 for(const t in data)button('tabs',t,t===tab,()=>{tab=t;show(positions[t]||0)})
 if(film){
   $('size').textContent='Phone preview'
   select(rows.map(x=>x.group),c.group,g=>show(rows.findIndex(x=>x.group===g)),'Scene')
 }else{
   function pick(w,t){
     let indices=rows.map((r,j)=>j).filter(j=>rows[j].key===w)
     show(indices.find(j=>rows[j].theme===t&&rows[j].state===c.state) ??
          indices.find(j=>rows[j].theme===t) ?? indices[0])
   }
   for(const w of new Set(rows.map(x=>x.key)))button('size',w,c.key===w,()=>pick(w,c.theme))
   const xs=rows.filter(x=>x.key===c.key)
   select(xs.map(x=>x.theme),c.theme,t=>pick(c.key,t),'Theme preference')
   select(xs.filter(x=>x.theme===c.theme).map(x=>x.state),c.state,
      s=>show(rows.findIndex(x=>x.key===c.key&&x.theme===c.theme&&x.state===s)),'State')
 }
 $('asset').className=film?'film':''
 $('asset').src=c.src;$('asset').alt=tab+' · '+c.loc
 $('view').scrollTo(0,0)
 $('range').max=rows.length-1;$('range').value=at
 $('back').disabled=!at;$('next').disabled=at===rows.length-1
 $('pos').textContent=(at+1)+' / '+rows.length
 $('loc').textContent=c.loc
 $('meta').textContent=tab+' report / '+rows.length+(film?' samples':' captures')
 $('title').textContent=d.ok?'Technical checks passed':d.flags?d.flags+' flags to review':'Technical check failed'
 for(const line of c.notes||[]){
   const div=document.createElement('div');div.textContent=line;$('notes').append(div)
 }
 $('detail').textContent=film?'Inspect legibility and transitions. Play the source at normal speed for rhythm, sound and continuity.':
 'Counts span the report. Samples above refer to the page at this width and theme preference. Confirm each in context, including below the fold.'
 $('hint').textContent='← →   Browse samples   /   '+c.w+' × '+c.h+' px   /   '+(film?'Sampled stills at decoded timestamps.':'Theme follows browser preference. Select 1:1 to inspect pixels.')
 $('issue').value=c.issue||'';$('fix').value=c.fix||'';update()
}
function update(){
 const c=current
 c.issue=$('issue').value;c.fix=$('fix').value
 const ready=c.issue.trim()&&c.fix.trim()
 $('copy').disabled=!ready;$('msg').textContent=''
 $('preview').value=ready?['Continue in this session with the same team and file ownership.',
 tab+' · '+c.loc,'Observed: '+c.issue.trim(),'Smallest repair: '+c.fix.trim(),
 'Keep unrelated work intact. Repeat the relevant gates and return '+(film?'the same frame and adjacent frames.':'this viewport and neighboring widths.')+' Include actual results and any remaining gaps.'].join('\n'):''
}
$('copy').onclick=async()=>{
 const text=$('preview').value
 try{await navigator.clipboard.writeText(text);$('msg').textContent='Copied to clipboard.'}
 catch{$('draft').open=true;$('preview').select();$('msg').textContent='Press Ctrl+C or ⌘C to copy the selected text.'}
}
$('issue').oninput=$('fix').oninput=update
$('back').onclick=()=>show(at-1);$('next').onclick=()=>show(at+1)
$('range').oninput=e=>show(+e.target.value)
$('asset').onclick=$('zoom').onclick=()=>{
 $('zoom').textContent=$('view').classList.toggle('actual')?'Fit':'1:1'
}
document.addEventListener('keydown',e=>{
 if(e.target.matches('input,select,textarea')||e.ctrlKey||e.metaKey||e.altKey)return
 if(e.key==='ArrowRight'||e.key==='ArrowLeft')show(at+(e.key==='ArrowRight'?1:-1))
})
show(0)
</script></html>"""

if __name__ == "__main__":
    main()
