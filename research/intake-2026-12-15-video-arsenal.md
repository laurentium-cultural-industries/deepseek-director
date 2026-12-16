# Intake survey — video arsenal candidates, 2026-12-15

Surveyed by the Claude Desk (intake survey) for the DeepSeek Director harness.
Every licence below was read from the repo's own LICENSE file (via the GitHub
license API / local checkout), not from the repo blurb. Maturity = latest
release + last push as of 2026-12-15/16 UTC. Nothing was installed; the
Director tree was not modified.

## Table

| # | Item | What it is | Licence (as read) | Last activity | Route | Verdict |
|---|------|-----------|-------------------|---------------|-------|---------|
| 1 | harry0703/MoneyPrinterTurbo | Python pipeline: topic/keyword → script, stock footage, TTS, subtitles, rendered HD short video (Streamlit UI + API app + `cli.py`) | MIT | v1.3.13, 2026-12-15; pushed 2026-12-16; ~149k★ | CLI / external service | **Integrate (CLI)** — shell to its CLI/API as a topic-to-short stage |
| 2 | obsproject/obs-studio | OBS Studio: live streaming + screen/game capture, scene compositing | GPL-2.0 | 33.0.3, 2026-11-22; pushed 2026-12-16; ~81k★ | External tool | **External only** — capture appliance via its own UI/websocket; never link or embed (GPL) |
| 3 | mpv-player/mpv | Command-line media player, scriptable (Lua, JSON IPC over socket) | Dual files: LICENSE.LGPL (LGPL-2.1+) + LICENSE.GPL (GPL-2.0+ for GPL-enabled builds) | v0.42.0, 2026-11-05; pushed 2026-12-15; ~39k★ | CLI | **Integrate (CLI)** — headless preview/QA playback + frame stepping via JSON IPC, subprocess only |
| 4 | hypit-ai/hypit | TypeScript agent tool: clone a viral video — swap face, words, B-roll, batch variants | **Modified Apache-2.0 with commercial restrictions** (see below) | v0.3.8, 2026-12-07; pushed 2026-12-16; ~33k★ | Study-only | **Study-only** ⚠️ — multi-tenant/SaaS use and commercial redistribution need a paid licence; logo/branding may not be stripped |
| 5 | lemomo-ai/lemo-opuscar | Claude Code skill/plugin: 99 film styles made in code (style prompt + code-made demo film each) | **Split**: code MIT; **docs/style guides CC BY-NC 4.0**; demo films CC BY 4.0 | v2.0.0, 2026-11-12; pushed 2026-11-26; ~30k★ | Skill | **Integrate as skill, with caveat** ⚠️ — code is MIT and films you make are yours (incl. commercial), but the style docs are noncommercial-licensed; don't redistribute the docs or build a product on them without their commercial licence |
| 6 | jub0t/Concat | Open-source CapCut alternative (Rust/Tauri editor) that ships an MCP server | **AGPL-3.0** | v0.2.14, 2026-12-09; pushed 2026-12-16; ~28k★ | MCP server | **Integrate via MCP** ⚠️ — use as an external MCP server; AGPL means no modified/embedded distribution without source release |
| 7 | nexu-io/openmotion | OpenMotion: agentic video studio, reference video → editable motion graphics, 300+ Motion.md guides, MCP | Apache-2.0 | v0.2.1, 2026-11-21; pushed 2026-12-16; ~20k★ | Already wired (MCP) | **Already in — confirmed** (see paragraph) |
| 8 | rea-video → JuneYaooo/rea-video | Agent skill + Python CLI that reverse-engineers any video shot by shot (filmed / AI / 3D / code) and writes a remake plan in the open VIDEO.md format | Apache-2.0 | v0.1.0, 2026-11-11; pushed 2026-12-15; ~19k★ | Skill + CLI | **Integrate (skill + CLI)** — the analysis front-end that pairs with /reverse-any-video |
| 9 | alyssaxuu/screenity | Screenity: free, privacy-friendly screen recorder — a Chrome extension with annotation/editing | GPL-3.0 | v4.8.2, 2026-11-25; pushed 2026-11-25; ~19k★ | Skip | **Skip** — browser-extension form factor doesn't fit a headless harness; GPL-3.0 |
| 10 | ffmpeg.wasm → ffmpegwasm/ffmpeg.wasm | FFmpeg compiled to WebAssembly for in-browser transcoding (`@ffmpeg/ffmpeg`) | MIT (wrapper; the bundled FFmpeg core keeps FFmpeg's own LGPL/GPL terms depending on build) | v12.15, 2025-01-07; pushed 2026-09-29; ~18k★ | Library | **Optional library** — only for browser-side preview/transcode niches; native ffmpeg-skill already covers the server side |
| 11 | JoeanAmier/TikTokDownloader | DouK-Downloader: TikTok/Douyin work downloading + data scraping tool | GPL-3.0 | v5.8, 2026-09-13; pushed 2026-12-02; ~18k★ | CLI (arm's length) | **Optional CLI, ToS-flagged** ⚠️ — platform scraping/downloading sits against TikTok/Douyin terms; own-content use only, expect breakage and account/IP risk |
| 12 | Tyrrrz/YoutubeDownloader | Desktop app (Avalonia/C#) for downloading YouTube videos/playlists, built on YoutubeExplode | MIT | v1.17.2, 2026-11-29; pushed 2026-12-03; ~17k★ | Skip app / study library | **Skip the app, ToS-flagged** ⚠️ — YouTube's terms prohibit downloading except where a download is expressly provided; the reusable piece would be the YoutubeExplode library, not this GUI |
| 13 | VERT-sh/VERT | VERT: local-first web file converter (Svelte; media conversion runs on ffmpeg.wasm in-browser) | **AGPL-3.0** | No releases; pushed 2026-11-27; ~16k★ | Study-only | **Study-only / skip** ⚠️ — AGPL web app; duplicates what ffmpeg-skill already does natively |
| 14 | LaoFeng-mouse/flyingmouse-format | FlyingMouse Format: Windows desktop all-format converter bundling FFmpeg/LibreOffice/Poppler/Tesseract, offline + OCR + batch | **Custom non-commercial licence** (read in full, bilingual) | v0.8.3, 2026-11-04; pushed 2026-11-09; ~7.6k★ | Skip | **Skip** ⚠️ — commercial use, rebranding and resale expressly prohibited; Windows GUI duplicating the ffmpeg stack |
| 15 | leandromoreira/ffmpeg-libav-tutorial | Tutorial + C code teaching FFmpeg's libav APIs (demuxing → transcoding → streaming), many translations | BSD-3-Clause | Last push 2026-06-18; only release 1.0.0 (2020); ~11k★ | Study-only | **Study-only** — reference shelf if Director ever writes native libav code; not a runtime component |

⚠️ = flagged: noncommercial/copyleft licence or ToS sensitivity.

## Per item

**1. MoneyPrinterTurbo (MIT).** The most directly integrable generator on the
list: a mature, extremely active Python pipeline that goes from a topic to a
finished short (LLM script, stock-media search, TTS, subtitle burn, render).
It ships `cli.py` and an API-shaped app, so Director can shell to it as a
self-contained "topic → short" stage without absorbing its code.

**2. OBS Studio (GPL-2.0).** The standard capture/streaming appliance. For a
harness whose work is file-based generation, OBS's value is live capture
(screen, camera, desktop sessions) on the render box — driven as an external
application (its own UI or obs-websocket), never linked or redistributed.
GPL-2.0 is no obstacle to *using* the binary; it bars embedding its code.

**3. mpv (LGPL-2.1+ / GPL-2.0+ dual).** A scriptable player with a JSON IPC
socket: frame-stepping, screenshots, playback QA, A/B review of renders.
Director currently verifies films by extracting frames; mpv gives a real
player surface for review passes. Subprocess/IPC use keeps the copyleft at
arm's length.

**4. hypit (modified Apache-2.0) ⚠️.** Functionally the closest thing to a
"clone this viral video" agent — face/word/B-roll swaps and variant batches —
but its LICENSE is Apache-2.0 **plus** restrictions: no multi-tenant or
hosted/SaaS offering to third parties and no commercial redistribution
without a commercial licence from Hypit.AI, and its CLI/report branding may
not be removed. Single-organisation internal use is expressly permitted.
Verdict: study its workflow design now; adopt only internal-use, and get a
licence before anything user-facing or redistributed is built on it.

**5. lemo-opuscar (split licence) ⚠️.** A Claude Code-native style library —
99 coded film styles with demos — which is exactly Director's native shape
(skill + code). The code is MIT and the licence explicitly says films you
make are yours, commercial use included. But every Markdown style guide is
CC BY-NC 4.0: an extra permission covers reading/adapting the docs to make
your own films (including client films and delivered project files), while
sharing the docs beyond the film team or putting them into a product needs
their commercial licence. Adopt as a skill for production; do not mirror the
docs into anything distributed.

**6. Concat (AGPL-3.0) ⚠️.** A CapCut-class editor that already speaks MCP —
the lowest-friction editor integration on the list: run it as an external
MCP server and Director gains timeline editing without writing an editor.
AGPL-3.0 is manageable at server arm's length; it only bites if Director
modifies and distributes Concat or offers a modified version as a network
service without source.

**7. OpenMotion (Apache-2.0) — already installed, confirmed.** The local
checkout at `~/workspace/tools/open-motion` has origin
`https://github.com/nexu-io/openmotion.git` (matches), its LICENSE is
Apache-2.0 (matches upstream), and the connector wiring stands. Currency:
upstream's latest release is v0.2.1 (2026-11-21) and upstream main was pushed
2026-12-16; the local checkout is a source install (package version 0.0.1,
per upstream's own publication policy) at commit `74a3d1e` (a revert of the
Super Agent workspace PR). So: same repo, same licence, but the checkout is
behind today's upstream main — a `git pull` refresh is worth doing next time
OpenMotion work is scheduled, not as part of this survey.

**8. rea-video — resolved, with candidates.** The name resolves most
plausibly and strongly to **JuneYaooo/rea-video** (Apache-2.0, Python,
created 2026-10-29, ~19k★, pushed 2026-12-15): an agent skill + CLI that
reverse-engineers a video shot by shot — filmed vs AI-generated vs 3D vs
code — and emits a remake plan in the open VIDEO.md format. It is built to be
driven by an agent (Claude Code / Codex plugin routes exist), needs only
ffmpeg + Python 3.10+, and is the natural analysis front-end to HyperFrames'
/reverse-any-video: rea-video decides *how each shot was made*, reverse
rebuilds it. Other candidates found and discounted: (a) **PyPI `rea-video`
0.1.2** (MIT) — a different, small project: "video reasoning toolkit: frame
sampling with shot detection, OCR, timestamp-aligned transcripts, pluggable
VLM backends"; plausible if the name came from a pip context, but it has no
agent-skill surface; (b) **npm `rea-video`** — does not exist (registry 404);
(c) not to be confused with the **REA + Ghidra** reverse-engineering
connector already wired into this workspace — same initials, unrelated
(native binaries, not video).

**9. Screenity (GPL-3.0).** A good recorder trapped in the wrong form factor:
a Chrome extension. Director's capture needs are headless and file-based;
Screenity could serve manual capture on alex's desktop browser, but there is
nothing for the harness to call. Skip.

**10. ffmpeg.wasm (MIT wrapper).** Canonical repo is
**ffmpegwasm/ffmpeg.wasm** ("FFmpeg for browser, powered by WebAssembly").
Useful only where Director needs transcoding inside a browser surface (e.g.
quick in-page preview conversions in a Studio page); the native ffmpeg-skill
is faster and fuller on the server side. Keep on the shelf as a library, not
a pipeline component. Note the MIT licence covers the wrapper; the FFmpeg
core inside keeps FFmpeg's own licensing.

**11. TikTokDownloader / DouK-Downloader (GPL-3.0) ⚠️ ToS.** A capable
TikTok/Douyin downloader and data collector. Two cautions: GPL-3.0 (fine for
an arm's-length CLI), and platform terms — automated scraping/downloading of
TikTok/Douyin content sits against both platforms' terms, with the usual
breakage and account/IP-risk profile. If integrated at all: optional CLI,
own-content and research use, never a load-bearing pipeline stage.

**12. YoutubeDownloader (MIT) ⚠️ ToS.** A polished desktop downloader, but
it's a GUI app; Director would want the underlying YoutubeExplode library,
not this shell. YouTube's terms prohibit downloading except where YouTube
itself provides a download — so any use is a ToS judgement call for alex,
not a default pipeline stage. Skip the app; note the library exists.

**13. VERT (AGPL-3.0) ⚠️.** A slick local-first converter web app whose media
engine is literally ffmpeg.wasm in the browser. Director already has deeper
native coverage via ffmpeg-skill; VERT's value is UX study (converter
interaction design), not capability. AGPL makes embedding unattractive.
Study-only.

**14. FlyingMouse Format (custom non-commercial) ⚠️.** The licence was read
in full (it ships a bilingual text): personal non-commercial use only;
commercial use, resale, rebranding/re-skinning and attribution removal are
all expressly prohibited. It's also a Windows GUI bundling the same
FFmpeg/LibreOffice stack Director already drives natively. Skip on both
licence and fit.

**15. ffmpeg-libav-tutorial (BSD-3-Clause).** Not a tool — a well-kept
teaching repo for FFmpeg's C APIs, with worked code from demuxing to
transcoding. Zero runtime value, real reference value the day Director needs
native libav code (e.g. a custom probe/analysis tool beyond ffprobe). Put it
on the reference shelf next to the ffmpeg-skill contract docs.

## Bottom line for the harness

- **Integrate next:** MoneyPrinterTurbo (CLI), Concat (MCP), rea-video
  (skill + CLI), mpv (CLI/IPC), lemo-opuscar (skill, docs caveat noted).
- **External appliances:** OBS Studio (capture on the render box).
- **Already in:** OpenMotion (refresh the checkout when next scheduled).
- **Shelf:** ffmpeg.wasm (browser niches), ffmpeg-libav-tutorial (reference).
- **Study-only:** hypit (licence-restricted), VERT (AGPL, duplicative).
- **Skip:** Screenity (form factor), FlyingMouse Format (non-commercial),
  YoutubeDownloader app (GUI; ToS).
- **Optional, flagged:** TikTokDownloader (ToS + GPL-3.0) — alex's call.
