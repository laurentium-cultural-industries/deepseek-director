# Motion review and FFrames

Run from the Director directory. Python 3.10+, Pillow, FFmpeg and ffprobe are required. All analysis stays on the machine. The commands generate review material, without invoking a model or changing a source file. Give each run a new output directory.

## Find cuts in a reference

```powershell
python footage.py shots reference.mp4 checks/ref01 --threshold 10 --limit 8
```

Open `checks/ref01/review.png`. It pairs the frame immediately before a likely hard cut with the first frame of the new shot. The strip shows the strongest candidates in timeline order. If there are no cuts, it shows the endpoints. Read `analysis.json` for the source hash, all detections, their timestamps in seconds and zero-based frame indices. Tune sensitivity on an actual reference. Lower thresholds surface smaller changes, including false positives. Check flashes, whip pans and subtle dissolves by eye. Use these timings as questions for the motion lead, never automatic edit decisions.

## Find what changed between two exports

```powershell
python footage.py compare approved.mp4 revision.mp4 checks/revision01 --limit 6
python -B test_footage.py -v
```

Use matched edits with the same pixel format, dimensions, average rate, zero rotation, decoded frame count and relative timestamps within 0.1 ms. The comparison rejects mismatches. It analyzes the first video streams. For intentional timing changes, inspect both shot lists instead.

- `review.png` shows the least similar frames first, ordered by structural similarity (SSIM). Each row has the reference, revision and 4× absolute RGB difference between the scaled previews. All source and preview indices are zero-based.
- `analysis.json` contains the hashes, frame count, mean SSIM and selected low scores. `ssim.txt` is FFmpeg’s per-frame output with one-based numbering. A small score can reflect a good intentional change. Neither an average score nor a thumbnail certifies craftsmanship.
- Check the edges of the edited region at full resolution, play the transition at speed and listen independently. Use Director’s `proof.py` for delivery checks. Preserve the review folder with the supervising agent’s decision.

## Use FFrames for a Rust-authored shot

This adapter targets Dmitriy Kovalenko’s Rust video framework `fframes` 1.4.4. Its example is a four-second orbital timing study at 1280 × 720, 30 fps. The two markers follow different phase curves, giving an easy way to inspect easing, line motion and loop continuity. Edit `fframes/main.rs`. The CPU renderer uses tiny-skia and the sample requests libx264. The separate FFmpeg command-line encoder test does not enable GPU rendering in this project.

```powershell
python footage.py fframes skill
python footage.py fframes timeline
python footage.py fframes inspect
python footage.py fframes strip 0s,1s,2s,3s
python footage.py fframes frame 1.5s
python footage.py fframes render -o phase-01.mp4
python footage.py shots fframes/phase-01.mp4 checks/phase01
```

The skill command mirrors the six authoring guides from [commit 5400367](https://github.com/dmtrKovalenko/fframes/tree/540036716b68d32beb0c1300b521378d61925a6a/skills/fframes-video) dated 2026-12-15 into `.creative/fframes/skills/fframes-video`. Read `SKILL.md` when authoring FFrames scenes, then just the appropriate reference in `references/`. It has no role in supervising unrelated tools. The installer uses the local `packs.py` downloader and leaves other skill folders alone.

FFrames commands run in the Rust project directory. Use new output names. Pass `--project PATH` before the action to select another trusted crate using the same CLI. Cargo executes project code, including its build scripts. The wrapper uses a locked build when Cargo.lock is present and propagates the child status. Start the first native build via the supervisor's long-running process path and retain stdout, stderr and exit status. Do not launch duplicate builds after the worker's shell timeout.

On the Windows desktop the adapter scopes shared FFmpeg and libclang to `.creative/fframes`. Cargo and a local copy of the development libraries use `%TEMP%\LCI-FFrames-144-Director` on the SSD when its crate cache exists. Removing that temporary directory between builds switches back to the slower `.creative/fframes` cache. No global settings are changed. The source archive excludes the dependency cache. On a fresh host, follow upstream Windows or POSIX requirements below. Windows needs an MSVC development toolchain, Rust, FFmpeg 9 shared headers, link libraries and DLLs, and libclang. Set FFMPEG_DIR to the shared distribution root, LIBCLANG_PATH to the directory with libclang.dll and add their bin/runtime directories to the child PATH. A standalone ffmpeg.exe does not supply headers or link libraries.

The desktop has shared FFmpeg 9.1. Its video headers refer to two CUDA array types absent from the bindings generator’s FFmpeg 9.0 stubs. The bundled study includes `ffmpeg91.h` when using these local libraries. The file supplies type definitions only. A fresh Windows host using the same SDK and a manually configured environment can set `$env:BINDGEN_EXTRA_CLANG_ARGS = '-include "' + ((Resolve-Path .\fframes\ffmpeg91.h).Path -replace '\\','/') + '"'` before building the study. Omit this for an SDK that already supplies the declarations.

## Sources

Accessed 2026-12-15.

- [FFrames Rust API 1.4.4](https://docs.rs/fframes/1.4.4/fframes/) and [project build requirements](https://github.com/dmtrKovalenko/fframes).
- [Author’s CLI and motion-review workflow](https://github.com/dmtrKovalenko/fframes/blob/main/skills/fframes-video/SKILL.md).
- [FFmpeg scene-change filter](https://ffmpeg.org/ffmpeg-filters.html#scdet), [SSIM filter](https://ffmpeg.org/ffmpeg-filters.html#ssim), [ffprobe](https://ffmpeg.org/ffprobe.html).
- [FFmpeg CUDA type declarations](https://github.com/FFmpeg/nv-codec-headers/blob/master/include/ffnvcodec/dynlink_cuda.h) with the upstream license retained in `ffmpeg91.h`.
- [Windows shared FFmpeg builds](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases), [libclang 18.1.1 Python distribution](https://pypi.org/project/libclang/18.1.1/).

