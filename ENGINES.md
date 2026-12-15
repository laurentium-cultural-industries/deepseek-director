# Local motion engines

Run from the Director directory. Only supply trusted local projects. JSX, HTML and project build scripts execute code with the permissions of the current Windows user. Each render uses one worker. Queue full renders sequentially. No model key, hosted render, registration or upload is needed for the included study.

## First run

```powershell
python engines.py doctor
python -B -m unittest test_engines
```

Doctor resolves the command paths and package versions. On a new machine with Python 3.10+, Node 24, npm, FFmpeg and ffprobe, install the engine dependencies into Director’s own directory once. Skip this while installation is already running.

```powershell
New-Item -ItemType Directory -Force .creative/engines | Out-Null
Push-Location .creative/engines
if (!(Test-Path package.json)) { '{"name":"director-engines","private":true}' | Set-Content -Encoding ascii package.json }
npm.cmd install --save-exact --no-audit --no-fund hyperframes@0.10.46 @remotion/cli@4.0.550 @remotion/player@4.0.550 remotion@4.0.550 react@19.3.1 react-dom@19.3.1 gsap@3.15.1 @fontsource-variable/geist@5.3.1
Pop-Location
python engines.py doctor
```

The installer writes a local package lock. Keep the lock for repeat deployments and use npm ci against it. Node modules, downloaded browsers and renders stay outside the source archive. The desktop also has HyperFrames 0.10.45 under the adjacent Motion-21-1215 directory. The adapter can use that existing installation while its private copy is absent. DIRECTOR_HF_MODULES can point at a different trusted node_modules directory for the same fallback. Remotion checks the cached Windows headless Chrome under HyperFrames and Puppeteer. Set DIRECTOR_CHROME to a full executable path to choose another browser. If no cached or explicit path is available, the renderer may download a compatible browser on first use.

## Render an original study

```powershell
python engines.py render hyperframes --out review/phase-hf.mp4
python engines.py render remotion --out review/phase-remotion.mp4
python engines.py reverse review/phase-hf.mp4 --out review/cross-engine --compare review/phase-remotion.mp4
```

Phase is a four-second silent 960 × 540 loop at 30 fps. A projected field of 76 contours turns through a cycle. The amber ring and instrument marker track the phase. Both renderers share the geometry in compositions/phase.js. Edit the source there. The HTML host uses a paused GSAP timeline. The React host uses the integer frame index. Local Geist font files come from Fontsource. Generated copies under .creative/engines/phase are refreshed for the next sample run.

Use an existing project by passing its directory or JS/TS entry point. Remotion requires its source dependencies and a case-sensitive composition ID. The nearest package.json determines its working directory.

```powershell
python engines.py render hyperframes --source .\my-film --out review/custom-hf.mp4
python engines.py render remotion --source .\my-app\src\index.ts --composition Opening --out review/custom-react.mp4
```

The CLI refuses to overwrite an existing film. It captures separate stdout and stderr logs, lints HyperFrames first, then probes, fully decodes and hashes the finished video. A successful command prints JSON and saves a render receipt next to the film. Inspect the first frame, fastest motion, last frame, wrap point and any unexpected differences. Use Director’s normal film checks and supervisor review before accepting. On a long render, follow the render log and the existing process instead of launching a second copy.

## Reverse analysis

```powershell
python engines.py reverse D:\render\out\demo-04-v2-desk.mp4 --out review/desk
python engines.py reverse review/phase-hf.mp4 --out review/parity --compare review/phase-remotion.mp4
```

Use a fresh directory each time. The local measurement path follows the analysis stage of **reverse-any-video**. Open .creative/packs/reverse-any-video/SKILL.md and its references/animated.md or references/people.md as relevant. For close matching read references/match.md. The adapter deliberately calls local measure commands directly. Account, cloud draft, source upload and generation steps stay outside this workflow.

1. Open REVIEW.md, the half-second overview sheets and the strip linked from events.json. Probe records duration, picture size, frame rate and audio presence. Cuts and events use different detectors. Inspect disagreements and short flashes at native frame spacing.
2. Mark the subject, motion direction, peak displacement and settling frame per shot. Use integer frame indices for constant-rate video. For variable-rate sources inspect frame timestamps. Use local CLI measure frames --range for a consecutive strip and measure curve on an isolated moving mark.
3. Build the pivotal change as editable motion in the chosen engine. The analysis command emits measurements and review material. A person or agent still authors the scene.
4. Supply --compare to run HyperFrames diff against a real rebuild. Read diff.json and the error sidecar even on a nonzero exit. An intentional re-interpretation can score low. Playback, typography, framing and the supervisor’s decision remain independent checks.

Desktop observation on 15 December 2026 with HyperFrames 0.10.45. The 30-second Demo-04 source had 900 frames at 30 fps, 1920 × 1080 H.264 and no sound. The cuts pass proposed 13 boundaries and events labelled 9 cuts. Inspect frames 719–720 and 855–856 before inferring the exact timing. Evidence lives under .creative/engines/proofs/desk-analysis on this desktop. A same-file diff on the original Phase render scored mean SSIM 1 across 120 frames. This is a positive control for the comparator.

## Upstream references

Checked 15 December 2026. [HyperFrames CLI](https://github.com/heygen-com/hyperframes/blob/main/docs/packages/cli.mdx), [reverse-any-video](https://github.com/heygen-com/hyperframes/blob/main/skills/reverse-any-video/SKILL.md), [Remotion render](https://www.remotion.dev/docs/cli/render) and [Remotion telemetry](https://www.remotion.dev/docs/telemetry). The adapter sets HYPERFRAMES_NO_TELEMETRY and DO_NOT_TRACK. Projects with external references can still request their own resources.
