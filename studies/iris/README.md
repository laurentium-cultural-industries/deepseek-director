# Iris

Open **Iris.html** from [Releases](https://github.com/laurentium-cultural-industries/deepseek-director/releases/latest). Drag the timeline, switch metal at a fixed pose, or press F to expand the sculpture. See [controls](CONTROLS.md).

## What the agent made

On 15 December 2026 the native Director adapter ran one DeepSeek Flash lead through dsh 0.3.0-rc.2 using the desktop account. [Its assignment](brief.txt) was the motion equation for 64 metal ribbons around an aperture. The agent wrote [iris.js](iris.js). Its original bytes are preserved. The surrounding player, WebGL mesh, studio lighting, software renderer and verification scripts were separate supervisor work. The job had no approved memories or external creative tools attached.

| Recorded value | Result |
|---|---|
| Invocation | 14:40:21–14:42:27 UTC, one session, four completed lead steps |
| Tools | One read, two writes, zero tool errors |
| Lead input per step | 7,200 → 7,367 → 33,513 → 34,029 tokens |
| Aggregate input | 7,869 fresh + 74,240 cache reads + 0 cache writes, 90.42% hits |
| Output | 26,728 reported tokens. No cost inferred. |
| Checks | Syntax, geometry and diff commands all exited 0. The supervisor opened the source and the rendered result before accepting it. |
| Motion | 261,120 sampled positions. The measured inner radius ranged from 0.160 to 0.543. The maximum position seam error was below 2 × 10⁻¹⁵. The velocity difference was below 5 × 10⁻¹². |
| Release film | 240 decoded frames, 30 fps, 1280 × 800, eight seconds. Silent H.264. |

The run used the first focused profile at max effort. Its second step alone generated 26,099 output tokens. The release switches new focused jobs to high effort and earlier compaction. That change has configuration and offline coverage. This run measures the original setting.

## Reproduce

Use Python 3.10+, Node 24, Playwright for Node, FFmpeg with libx264 and ffprobe. Start in this folder. Open the JS before running the local geometry checker. Supply a Chromium or Edge path in CHROME if needed. Use a fresh output file.

```sh
node --check iris.js
node contract.cjs
python -B build.py
node film.cjs Iris.mp4
```

The HTML builder shares the licensed fonts from the adjacent Trace folder. The MP4 recorder drives the actual player, then writes a JSON receipt. Browser and GPU differences affect reflections and compression. A URL ending in `?renderer=cpu` uses the software path. It can skip frames during live playback. The release film used Edge WebGL 2.

Agent source SHA-256 is `1d9ebcb546f86e1a573153b23866479f0f6aa0fe5dc74d8bf132deee1be46312`. Release HTML SHA-256 is `e3408e4dbdc8c75215ff2f2decec5988c1338991b9a0a9aeba361066527295a5`.
