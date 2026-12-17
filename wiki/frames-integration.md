# Frames integration — fframes

Alex's word (2026-12-17): "try and down set up and integrate frames". Identification by full-stack search (web, Context.dev, social; Exa REST returned 402 — out of credits).

## What "Frames" is

**fframes** — [dmtrKovalenko/fframes](https://github.com/dmtrKovalenko/fframes), MIT, ~5.9k stars. "Video vibe coding framework that is actually fast": a video is a Rust function from frame index to an SVG tree (`svgr!` macro), rendered by Skia on GPU (Metal/Vulkan) or a CPU backend (tiny-skia), encoded by statically linked ffmpeg libav. Claims ~30× Remotion render speed (one synthetic scene, per an independent read — treat as directional). Ships an official agent skill (`npx skills add https://fframes.studio`) and a per-project CLI: `timeline`, `inspect`, `strip`, `frame`, `onion`, `preview`, `render`, `audio`.

Candidates weighed and set aside, plainly:
- **Runway Frames** — real product, but renamed **Gen-4 Images** (2025); hosted, paid credits, API-key gate.
- **Keyframes (getkeyframes.com)** — "KEY FRAMES" packs for Claude Code/Codex; a paid download ($29–249, all sales final), no API/MCP/CLI surface. A purchase — outside a crew's authority.
- **Frames Studio** (frames-studio.com) — internal-apps platform, tenant + API key by request. Wrong world.
- **Frames** (useframes.app) — browser screenshot-mockup toy, no integration surface.
- **framesmith** — an MCP UI-design server, but its name is framesmith, not Frames.

## The surprise: Director was already built for it

- `catalog.py` pins skill `fframes-video` to `dmtrKovalenko/fframes@540036716b68d32beb0c1300b521378d61925a6a` and reads it from `.creative/fframes/skills` — the skill mirror is already on disk (SKILL.md + 6 references), hash-pinned in `footage.py: author_skill()`.
- `studio.py: extra_patch()` already appends the `.creative/fframes/skills` root to `customSkillDirs` when the SKILL.md exists.
- `footage.py` carries a full `fframes` adapter (`skill|timeline|inspect|frame|strip|onion|render|audio`) that runs `cargo run --locked` in a project dir.
- A bundled study crate lives at `fframes/` in the repo: package `lci-kinetic`, `fframes = "=1.4.4"` (feature `cli`), a 4 s 1280×720@30 orbital phase study (`main.rs`), CPU renderer + libx264. `FOOTAGE.md` documents the lane (authored against the Windows desktop: MSVC + FFmpeg 9 SDK + libclang under `.creative/fframes`).

So "integrate" on this VM = supply the missing machine side (Rust toolchain + ffmpeg/codec dev libraries per the skill's Debian list), build the study, and prove the lane end-to-end. No Director code changes were needed for the wiring itself.

## Machine setup (this VM, 2026-12-17)

- Rust via rustup (stable, minimal profile) → `~/.cargo/bin`.
- Debian packages per the skill's install section: `yasm nasm ffmpeg libx264-dev libx265-dev libopus-dev libclang-dev clang ninja-build libvpx-dev libasound2-dev` (+ the libav*-dev set).
- All downloads routed through the house relay (127.0.0.1:8899).
- Upstream source mirrored at `~/workspace/tools/fframes` for docs/reference.

## Proof (2026-12-17, all in `.state/frames-01/`)

- Toolchain live: rustc/cargo 1.100.1; Debian dev set installed; `cargo fetch --locked` banked (~535 MB registry). First build 21 m 36 s on this VM (ffmpeg-sys tree compiles once); later commands are seconds.
- `footage.py fframes inspect` → **checked 18 frames: no problems found**, exit 0.
- `timeline` → 1280×720 @ 30 fps, 120 frames (4.00 s).
- `strip 0s,1s,2s,3s` → `strip.png`, visually verified: the two orbital markers at four phases on the guide circles, exactly the study's design.
- `frame 1.5s` → `frame-1.5s.png`. `render -o phase-01.mp4` → 120 frames encoded in 6.1 s; ffprobe: 1280×720, 30 fps, 120 frames, 4.000 s, 571,514 B.
- Wiring confirmed live: `studio.py configure` regenerated the state artifacts; `studio.py doctor` → skills 48, pinned 24, **missing []**. Suite gate after the work: **240 tests OK in both envs** (supervisor logs in `~/workspace/gatecheck/frames-*.log`). No Director code was changed — the integration is machine setup + regenerated state + this record.
- Connector written up: `custom.fframes` with a working `bin/fframes_lane.py` wrapper (timeline verified through it).

Honest limits: the study requests libx264 but the ffmpeg build inside ffmpeg-sys-fframes lacks it → renders fall back to **mpeg4** (valid MP4; the desktop lane's shared-FFmpeg route is the x264 path). No GPU on this VM → CPU backend only, no `preview` window. One benign usvg font-fallback warning in `strip` (the study draws no text; inspect is clean). A 1.9 GB upstream clone was removed the same day (disk quota) — the pinned skill in `.creative` is the working reference.

## Related

- [[00-index]] · [[mcp-wiring-audit]] · connector: `custom.fframes`
