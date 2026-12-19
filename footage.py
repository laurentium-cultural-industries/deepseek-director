"""Local cut discovery, frame-aligned comparison and an isolated FFrames launcher."""
import argparse
import json
import math
import os
from pathlib import Path
import re
from statistics import fmean
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageOps, ImageChops
import proof


def source(path):
    p = Path(path).resolve(strict=True)
    if not p.is_file():
        raise ValueError("Expected a local video file")
    v = next((s for s in proof.probe(p)["streams"] if s["codec_type"] == "video"), None)
    if not v:
        raise ValueError("No video stream")
    return p, v


def stills(src, ids, out, prefix):
    with TemporaryDirectory(dir=out) as tmp:
        for start in range(0, len(ids), 32):
            subset = ids[start:start + 32]
            expr = "+".join(f"eq(n\\,{i})" for i in subset)
            proof.ff(src, "-map", "0:v:0", "-vf", "select=" + expr + ",scale=512:512:force_original_aspect_ratio=decrease",
                     "-fps_mode", "passthrough", "-start_number", start, "-frames:v", len(subset),
                     Path(tmp) / "%05d.png")
        images = sorted(Path(tmp).glob("*.png"))
        if len(images) != len(ids):
            raise ValueError("Incomplete extraction")
        for idx, path in zip(ids, images):
            path.rename(out / f"{prefix}-{idx:06}.png")


def strip(out, pairs, compare=False):
    if not pairs:
        return
    w, h = 408, 246
    sheet = Image.new("RGB", ((3 if compare else 2)*w, len(pairs)*h), "#0c0d10")
    pen = ImageDraw.Draw(sheet)
    for k, (i, j, title) in enumerate(pairs):
        with Image.open(out / f"a-{i:06}.png") as first, Image.open(out / f"{'b' if compare else 'a'}-{j:06}.png") as second:
            images = [first.convert("RGB"), second.convert("RGB")]
            labels = [f"A / {i}", f"B / {j}"] if compare else [f"PRE / {i}", f"POST / {j}"]
            if compare:
                images.append(ImageChops.difference(*images).point(lambda x: min(255, 4*x)))
                labels.append("ABS RGB x4")
            for col, (img, label) in enumerate(zip(images, labels)):
                img = ImageOps.contain(img, (w-12, h-32))
                sheet.paste(img, (col*w+(w-img.width)//2, k*h+4))
                pen.text((col*w+8, (k+1)*h-22), f"{label}    {title}", fill="#a6d8ef")
    sheet.save(out / "review.png")


def shots(file, out, threshold=10., limit=8):
    p, v = source(file)
    if not 0 < threshold <= 100:
        raise ValueError("Threshold must be in (0, 100]")
    data = proof.ff(p, "-map", "0:v:0", "-vf",
                    f"scdet=threshold={threshold},metadata=mode=print:file=-",
                    "-f", "null", "-").stdout.decode("ascii", errors="replace")
    frames = re.findall(r"^frame:(\d+)[^\n]*\n((?:lavfi\.[^\n]*\n?)+)", data, re.M)
    if not frames or any(int(n) != i for i, (n, _) in enumerate(frames)):
        raise ValueError("No continuous scdet metadata")
    cuts = []
    for n, block in frames:
        values = dict(re.findall(r"lavfi\.scd\.(\w+)=(\S+)", block))
        if "time" in values and int(n) > 0:
            cuts.append(dict(frame=int(n), seconds=float(values["time"]), score=float(values["score"])))
    picks = sorted(sorted(cuts, key=lambda r: -r["score"])[:limit], key=lambda r:r["frame"])
    pairs = [(c["frame"]-1, c["frame"], f"{c['seconds']:.3f}s  SC {c['score']:.2f}") for c in picks]
    if not pairs:
        pairs = [(0, len(frames)-1, "Endpoints / no cuts detected")]
    out.mkdir(parents=True)
    stills(p, sorted({i for a,b,_ in pairs for i in (a,b)}), out, "a")
    strip(out, pairs)
    return dict(source=str(p), sha256=proof.digest(p), threshold=threshold,
                frames=len(frames), cut_candidates=cuts, preview_frames=[p["frame"] for p in picks])


def compare(base, revision, out, limit=8):
    a, av = source(base)
    b, bv = source(revision)
    keys = ("width", "height", "pix_fmt", "avg_frame_rate")
    if any(av.get(k) != bv.get(k) for k in keys) or any(
        sd.get("rotation", 0) for s in (av, bv) for sd in s.get("side_data_list", [])):
        raise ValueError("Match dimensions, format, rotation and frame rate before comparing")
    ta, tb = proof.pts(a), proof.pts(b)
    if not ta or len(ta) != len(tb) or any(not math.isfinite(t) for t in ta+tb) or any(
            abs((x-ta[0])-(y-tb[0])) > .0001 for x,y in zip(ta,tb)):
        raise ValueError("Frame count or timebase differs. Align both edits first.")
    text = proof.ff(a, "-i", b, "-filter_complex",
                    "[0:v:0]setpts=PTS-STARTPTS[x];[1:v:0]setpts=PTS-STARTPTS[y];"
                    "[x][y]ssim=stats_file=-:shortest=1[v]", "-map", "[v]", "-f", "null", "-").stdout.decode("ascii")
    values = [(int(n)-1, float(s)) for n, s in re.findall(r"n:(\d+).*?All:(\S+)", text)]
    if len(values) != len(ta) or any(i != n or not math.isfinite(s) for i, (n,s) in enumerate(values)):
        raise ValueError("Incomplete SSIM measurements")
    out.mkdir(parents=True)
    (out / "ssim.txt").write_text(text, encoding="ascii")
    picks = sorted(values, key=lambda pair:pair[1])[:limit]
    ids = sorted(i for i,_ in picks)
    stills(a, ids, out, "a")
    stills(b, ids, out, "b")
    strip(out, [(n,n,f"{ta[n]-ta[0]:.3f}s  SSIM {v:.5f}") for n,v in picks], True)
    return dict(sources=[str(a), str(b)], sha256=[proof.digest(a), proof.digest(b)], frames=len(ta),
                mean_ssim=fmean(s for _,s in values),
                lowest=[dict(frame=n, seconds=ta[n]-ta[0], ssim=v) for n,v in picks])


def author_skill(assets):
    """Fetch the author's versioned guidance as data in the FFrames scope only."""
    import packs
    rev = "540036716b68d32beb0c1300b521378d61925a6a"
    src = {"repo": "dmtrKovalenko/fframes", "commit": rev, "skills": ["fframes-video"]}
    pin = "4ef9084f10a88230d892eeba92562d6081bff2fef44154eb94ecc3c353ce7539"
    root = assets / "skills"
    expected = root / "fframes-video" / "SKILL.md"
    if not root.exists():
        assets.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=assets) as tmp:
            staged = Path(tmp) / "skills"
            for rel, task in packs.plan(src).items():
                packs.download((staged / rel, task))
            if packs.manifest(staged)["sha256"] != pin:
                raise ValueError("Incomplete FFrames skill")
            staged.rename(root)
    if not expected.is_file():
        raise ValueError("Missing skill entry point")
    manifest = packs.manifest(root)
    if manifest["sha256"] != pin:
        raise ValueError("Local FFrames guides differ from the pinned revision. Preserve edits before replacing.")
    print(json.dumps(dict(path=str(expected), rev=rev, manifest=manifest)))
    return 0


def fframes(args):
    root = Path(__file__).resolve().parent
    assets = root / ".creative" / "fframes"
    if args.action == "skill":
        return author_skill(assets)
    project = (args.project or root / "fframes").resolve(strict=True)
    env = os.environ.copy()
    if (assets / "ffmpeg" / "bin").is_dir():
        cache = assets
        if os.name == "nt" and env.get("TEMP"):
            fast = Path(env["TEMP"]) / "LCI-FFrames-144-Director"
            if (fast / "cargo" / "registry" / "cache").is_dir():
                cache = fast
        sdk, clang = assets / "ffmpeg", assets / "clang" / "clang" / "native"
        if (cache / "sdk" / "bin" / "libclang.dll").is_file():
            sdk, clang = cache / "sdk", cache / "sdk" / "bin"
        if project == (root / "fframes").resolve():
            header = (root / "fframes" / "ffmpeg91.h").as_posix()
            env["BINDGEN_EXTRA_CLANG_ARGS"] = "-include " + (f'"{header}"' if " " in header else header)
        env.update(FFMPEG_DIR=str(sdk), LIBCLANG_PATH=str(clang),
                   CARGO_HOME=str(cache / "cargo"), CARGO_TARGET_DIR=str(cache / "target"))
        env["PATH"] = os.pathsep.join([str(sdk / "bin"), env["LIBCLANG_PATH"], env["PATH"]])
    elif os.name != "nt":
        # The prebuilt FFmpeg that ffmpeg-sys-fframes downloads links against x264 ABI 163 and
        # fails against a newer system libx264 (or falls back to mpeg4). Build it from source.
        env.setdefault("FFMPEG_FORCE_BUILD", "1")
    command = ["cargo", "run", "-j", "4"]
    if (project / "Cargo.lock").exists():
        command.append("--locked")
    command += ["--", args.action, *args.extra]
    return subprocess.run(command, cwd=project, env=env).returncode


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="mode", required=True)
    for mode in ("shots", "compare"):
        sub = s.add_parser(mode)
        sub.add_argument("file", type=Path)
        if mode == "compare":
            sub.add_argument("revision", type=Path)
        else:
            sub.add_argument("--threshold", type=float, default=10.)
        sub.add_argument("out", type=Path)
        sub.add_argument("--limit", type=int, default=8, choices=range(1,17))
    sub = s.add_parser("fframes")
    sub.add_argument("--project", type=Path)
    sub.add_argument("action", choices=("skill", "timeline", "inspect", "frame", "strip", "onion", "render", "audio"))
    sub.add_argument("extra", nargs=argparse.REMAINDER)
    a = p.parse_args()
    try:
        if a.mode == "fframes":
            return fframes(a)
        result = shots(a.file, a.out, a.threshold, a.limit) if a.mode == "shots" else compare(a.file, a.revision, a.out, a.limit)
        path = a.out / "analysis.json"
        path.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
        print(json.dumps({"analysis":str(path), "review":str(a.out/"review.png"), "frames":result["frames"]}))
        return 0
    except (OSError, ValueError, subprocess.TimeoutExpired) as err:
        print(str(err), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

