"""Inspect one delivered cut. A technical pass never substitutes for opening the film.
Python 3.10+, Pillow, FFmpeg/ffprobe. All output goes into one new directory.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
from fractions import Fraction
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

SHAPES = {"wide": (1920, 1080), "tall": (1080, 1920), "square": (1080, 1080)}
# motion-foundry/knowledge/wiki/vault/wiki/demo-04-v2.md
# motion-foundry @889ae0a films/film-90s/PLAN.md
# verstak/film/odyssey-workbench/plan.ts
PLANS = {
    "demo04": (30, 30, [0, 2, 5, 10, 13.5, 16.5, 18, 19.5, 21, 22.5, 24, 25.5, 27, 28.5]),
    "one-turn": (30, 90, [0, 6, 12, 20, 32, 44, 54, 66, 76, 84]),
    "odyssey": (60, 24, [0, 4, 8, 12, 16, 20]),
    "free": (None, None, [0]),
}
CUES = {
    "demo04": [9.5, 16.2, 17, 17.5, 29.5],
    "one-turn": [2, 4, 8, 10, 11.5, 14, 16, 18, 24, 28, 36, 40, 46, 48, 50, 52,
                 *range(55, 66), 70, 74, 80, 82, 86, 88],
}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def run(*args):
    p = subprocess.run([str(x) for x in args], capture_output=True, timeout=900)
    if p.returncode:
        raise ValueError(f"{args[0]} exit {p.returncode} {p.stderr.decode(errors='replace')[-800:]}")
    return p


def ff(path, *args):
    return run("ffmpeg", "-nostdin", "-n", "-hide_banner", "-v", "error",
               "-xerror", "-i", path, *args)


def probe(path):
    out = run("ffprobe", "-v", "error", "-show_entries",
              "stream=index,codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,"
              "duration,nb_frames,channels,start_time:stream_side_data=rotation:format=duration,format_name",
              "-of", "json", path)
    return json.loads(out.stdout)


def hashes(path):
    # The hashes cover each decoded native video frame, independent of the MP4 container.
    raw = ff(path, "-map", "0:v:0", "-fps_mode", "passthrough", "-f", "framehash",
             "-hash", "sha256", "-").stdout.decode("ascii")
    return [s.split(",")[-1].strip() for s in raw.splitlines() if s and s[0] != "#"]


def differences(left, right):
    spans = []
    for n in range(max(len(left), len(right))):
        if n < min(len(left), len(right)) and left[n] == right[n]:
            continue
        if spans and spans[-1][1] == n - 1:
            spans[-1][1] = n
        else:
            spans.append([n, n])
    return spans


def pts(path):
    data = run("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
               "frame=best_effort_timestamp_time", "-of", "json", path)
    return [float(f["best_effort_timestamp_time"]) for f in json.loads(data.stdout)["frames"]]


def sample_ids(preset, count):
    fps, _, scenes = PLANS[preset]
    starts = [round(t * (fps or 1)) for t in scenes]
    ids = {round((count - 1) * k / 15) for k in range(16)}
    for ref in starts + [round(t * fps) for t in CUES.get(preset, ())]:
        ids.update((ref - 1, ref, ref + 1))
    groups = {}
    for idx, (start, stop) in enumerate(zip(starts, starts[1:] + [count]), 1):
        if start >= count:
            break
        stop = min(stop, count)
        inside = [start + round((stop - 1 - start) * n / 5) for n in range(6)]
        ids.update(inside)
        groups[f"scene-{idx:02d}"] = (start, stop)
    return sorted(n for n in ids if 0 <= n < count), groups


def sheets(src, out, preset, times):
    ids, groups = sample_ids(preset, len(times))
    phone = out / "phone"
    phone.mkdir()
    with TemporaryDirectory(dir=out) as tmp:
        # Keep expressions short enough for Windows FFmpeg filter parsers.
        for start in range(0, len(ids), 40):
            subset = ids[start:start+40]
            selector = "+".join(f"eq(n\\,{i})" for i in subset)
            ff(src, "-map", "0:v:0", "-vf", f"select={selector},scale=390:-1:flags=lanczos",
               "-fps_mode", "passthrough", "-start_number", start, "-frames:v", len(subset),
               Path(tmp) / "%05d.png")
        images = sorted(Path(tmp).glob("*.png"))
        if len(images) != len(ids):
            raise ValueError("incomplete still extraction")
        for n, image in zip(ids, images):
            image.rename(phone / f"f{n:04d}.png")
    overall = sorted({round((len(times)-1)*k/15) for k in range(16)})
    sets = {"overview": overall}
    sets.update({k: [n for n in ids if start <= n < stop] for k,(start,stop) in groups.items()})
    with Image.open(phone / f"f{ids[0]:04d}.png") as first:
        width = 312
        height = round(width * first.height / first.width)
    result = {}
    for name, group in sets.items():
        for offset in range(0, len(group), 20):
            frames = group[offset:offset + 20]
            sheet = Image.new("RGB", (4 * (width+8)+8, math.ceil(len(frames)/4)*(height+32)+8), "#080b10")
            d = ImageDraw.Draw(sheet)
            for i,n in enumerate(frames):
                x, y = 8 + (i%4)*(width+8), 8 + (i//4)*(height+32)
                with Image.open(phone / f"f{n:04d}.png") as img:
                    sheet.paste(img.resize((width, height), Image.Resampling.LANCZOS), (x,y))
                d.text((x+4,y+height+5), f"F{n:04d}    {times[n]:08.3f} s", fill="#8deaff")
            filename = name + (f"-p{offset//20+1}" if offset else "") + ".png"
            sheet.save(out / filename)
            result[filename] = frames
    return result


def loudness(path):
    output = run("ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-xerror", "-i", path,
                 "-map", "0:a:0", "-af", "loudnorm=I=-14:TP=-1:print_format=json",
                 "-f", "null", "-").stderr.decode(errors="replace")
    data = json.loads(output[output.rindex("{"):output.rindex("}")+1])
    i, tp = float(data["input_i"]), float(data["input_tp"])
    if not math.isfinite(i) or not math.isfinite(tp):
        raise ValueError("no finite integrated audio measurement")
    return {"integrated_LUFS": i, "true_peak_dBTP": tp}


def inspect(a, r):
    fail = r["failures"].append
    src = a.file.resolve(strict=True)
    r["source_sha256"] = digest(src)
    r["probe"] = meta = probe(src)
    v = [s for s in meta["streams"] if s["codec_type"] == "video"]
    audio = [s for s in meta["streams"] if s["codec_type"] == "audio"]
    if len(v) != 1:
        raise ValueError("expected one video stream")
    v = v[0]
    size = (v["width"], v["height"])
    fps = Fraction(v["avg_frame_rate"])
    if fps <= 0:
        raise ValueError("invalid frame rate")
    duration = float(v.get("duration", meta["format"].get("duration", 0)))
    if not 0 < duration < math.inf:
        raise ValueError("invalid duration")
    expected, seconds, _ = PLANS[a.preset]
    requested = SHAPES.get(a.cut)
    if requested and size != requested:
        fail(f"expected {requested}, got {size}")
    if expected:
        if a.preset != "one-turn" and a.cut != "wide":
            fail("preset requires wide cut")
        if fps != expected:
            fail(f"expected {expected} fps, got {fps}")
        if any(s.get("rotation", 0) for s in v.get("side_data_list", [])):
            fail("unexpected rotation")
        if abs(duration - seconds) > .001 or abs(float(meta["format"]["duration"]) - seconds) > .001:
            fail("video or container duration differs from plan by more than 1 ms")
    if a.preset in ("one-turn", "demo04") and (v["codec_name"] != "h264" or
            "mp4" not in meta["format"]["format_name"] or src.suffix.lower() != ".mp4"):
        fail("expected H.264 MP4")
    if a.preset == "demo04" and audio:
        fail("demo04 must be silent with no audio stream")
    if a.preset == "one-turn" and (len(audio) != 1 or audio[0].get("channels") != 2):
        fail("One Turn needs one stereo mix")
    if audio:
        ff(src, "-map", "0:a", "-f", "null", "-")
        if a.preset == "one-turn":
            r["audio"] = loudness(src)
            if abs(r["audio"]["integrated_LUFS"] + 14) > 1 or r["audio"]["true_peak_dBTP"] > -1:
                fail("mix outside -14 +/- 1 LUFS or above -1 dBTP")
            if abs(float(audio[0]["duration"]) - seconds) > 1/expected:
                fail("stereo duration differs by more than one frame")
    base = hashes(src)
    r["decoded_frames"] = len(base)
    if not base:
        raise ValueError("no decoded frames")
    if expected and len(base) != seconds * expected:
        fail(f"expected {seconds*expected} decoded frames")
    if "nb_frames" in v and int(v["nb_frames"]) != len(base):
        fail("container frame count disagrees with decoder")
    times = pts(src)
    if len(times) != len(base) or not all(math.isfinite(t) for t in times):
        raise ValueError("missing frame timestamp")
    if expected and any(abs(t - i/expected) > .001 for i,t in enumerate(times)):
        fail("frame clock differs from plan by more than 1 ms")
    with (a.out / "frames.tsv").open("x", encoding="ascii") as f:
        f.write("index\tpts_seconds\tdecoded_sha256\n")
        for n,h in enumerate(base):
            f.write(f"{n}\t{times[n]:.6f}\t{h}\n")
    if a.preset == "one-turn":
        r["hold_2640_2699_unique"] = len(set(base[2640:2700]))
        if len(base) < 2700 or r["hold_2640_2699_unique"] != 1:
            fail("decoded hold differs or incomplete; inspect pre-encode PNGs for codec drift")
    if a.compare:
        other = a.compare.resolve(strict=True)
        if other.samefile(src):
            raise ValueError("comparison must use a separate render path")
        sha = digest(other)
        alt = hashes(other)
        spans = differences(base, alt)
        r["compare"] = {"source_sha256": sha, "frame_count": len(alt),
                        "mismatch_ranges_inclusive": spans,
                        "mismatch_frames": sum(b-a+1 for a,b in spans)}
        if spans:
            fail("decoded frame differences")
        if times != pts(other):
            fail("presentation timestamps differ")
        if digest(other) != sha:
            fail("comparison changed during inspection")
    r["sheets"] = sheets(src, a.out, a.preset, times)
    if digest(src) != r["source_sha256"]:
        fail("source changed during inspection")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--preset", choices=list(PLANS), required=True)
    p.add_argument("--cut", choices=list(SHAPES))
    p.add_argument("--compare", type=Path)
    a = p.parse_args(argv)
    if a.preset != "free" and a.cut is None:
        a.cut = "wide"
    start = time.monotonic()
    try:
        a.out.mkdir(parents=True, exist_ok=False)
    except OSError as e:
        p.error(f"use a new output directory ({e})")
    r = dict(inspected_at=datetime.now(timezone.utc).isoformat(),preset=a.preset, cut=a.cut, source_sha256=None, failures=[],
             human_review_required=True, comparison_requested=a.compare is not None)
    try:
        inspect(a, r)
    except Exception as e:
        r["failures"].append(f"{type(e).__name__}: {e}")
    r["ok"] = not r["failures"]
    r["elapsed_s"] = round(time.monotonic()-start, 3)
    with (a.out / "proof.json").open("x", encoding="utf-8") as file:
        json.dump(r, file, indent=2, allow_nan=False)
    print(json.dumps({k:r[k] for k in ("ok", "failures", "elapsed_s", "human_review_required")}))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
