# Build log — mcp-optimise STEP 2 (Claude Desk, Muse-side)

Job: Phase 3A. The DeepSeek session froze on a 402 at step ~172; alex redirected: run the campaign Muse-side, and "make stuff, not audit first" — so the build leads, [[mcp-wiring-audit]] and [[otel-feedback-only]] are by-products.

## What the frozen team left in the working tree (uncommitted, kept and finished)
- `creative_mcp.py` — motion_data_dir precedence (env → recorded workstation → shared Studio dir → private fallback), `record()` persists DIRECTOR_MOTION_DATA_DIR, new `studio_status()` Studio-daemon probe, doctor includes `motion_studio`.
- `studio.py` — ffmpeg on `sys.executable` (was `python3`), extra_patch ffmpeg `toolCallTimeoutMs: 1800000`, health includes motion_studio, configure preserves server timeouts.
- `bridge.py` — STEP 4 landed: `ffmpeg_contract` tool (14th) serving bounded slices of `scripts/_contract.py --json --static` (list < 16 KB, per-tool slim schema, no output_schema).
- `native.py` — telemetry default-off (see [[otel-feedback-only]]), lci-director startupTimeoutMs.
- `connections.py` — six-server check incl. ffmpeg ≥41 assertion.
- `workspace_inputs.py` — recorded-workstation paths + motion_data_dir entry.
- `test_mcp_optimise.py` — 25 tests covering all of the above.

## What BUILD (Claude Desk) changed
1. **Fixed the one red test** — `StudioStatus.test_mismatched_data_dir`: `studio_status()` computed `matches_data_dir` but never used it; a Studio serving a *different* data dir reported `running`. State is now: service≠motion-preview → `unreachable`; dir mismatch → `mismatch`; not ready → `not-ready`; else `running`. 25/25 → green.
2. **Browser fallback (creator mode)** — `/opt/microsoft/msedge/msedge` is gone (VM replacement) and `creative_mcp.browser()` found nothing, so regenerated configs silently lost `MOTION_BROWSER_PATH`. Added `_playwright_browsers()`: newest Playwright Chromium under `~/.cache/ms-playwright` (full build before headless shell) joins the candidate chain after the system browsers. +4 hermetic tests (29 total in the file). Live result: `chromium-1259/chrome-linux64/chrome`.
3. **Regenerated the stale artifacts** — `studio.py configure` (install env) rewrote `.state/director.mcp.json` (ffmpeg → venv python; openmotion → shared data dir + Playwright browser path; dead Edge path gone) and `director.py doctor --native` revalidated and rewrote `.state/effective.patch.yml` (shared MOTION_DATA_DIR, ffmpeg toolCallTimeout present ×3 rows, telemetry row disabled at the tail; dsh 0.3.0-rc.2 validated on the gateway route).
4. **Doc truth** — GUIDE.md: lci-director 12 → 14 tools; server table gains ffmpeg (41) + context7 (2) rows; heading no longer says "five". MCP.md: six-server connections check; MOTION_DATA_DIR precedence + studio_status states + browser fallback documented.

## Gotchas / dead ends
- Generated artifacts are **state-dependent**: the same code produced a private-dir effective patch on Dec 16 02:20 and a shared-dir mcp.json on Dec 15 23:07. Never trust a `.state/*.json|yml` without checking its mtime against the code that wrote it — regenerate, don't hand-edit.
- `connections.py` is the six-server probe; `creative_mcp.py doctor` only covers opendesign+openmotion (+ motion_studio). Two different "doctors" — don't conflate them. `studio.py doctor` is a third (health aggregate).
- The ffmpeg connector client's ALLOWED_TOOLS lists 42 names incl. `crop`; the live server exposes 41. The client list is not the server truth.
- Full suite, first clean-env run: 1 failure + 2 errors (236 tests) — coincided with a runtime service restart that killed sibling processes in the same minutes; failure names lost with that run's output. Two later full runs on the final tree are green (below). A flake to watch, not a known defect.

## Status — DONE (2026-12-16)
- Suite gate: **240 tests OK in both envs** (clean 103 s, gateway 120 s; skipped=1 each). Logs in `.state/mcp-optimise/native/scratch/suite-clean.log` / `suite-gateway.log`.
- Live six-server `connections.py`: all ok (opendesign 3, openmotion 34, lci-director 14, eve-harness 9, eve-mix 9, ffmpeg 41).
- `studio.py doctor`: configured = all six; skills 48, pinned 24, missing []; motion_studio `unreachable` (Studio daemon down — reported, not hidden).
- Delivery: `.state/mcp-optimise/native/result.md` + BOARD.md finish post. Uncommitted — supervisor commits.
