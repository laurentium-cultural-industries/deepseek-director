# Local creative MCP connections

Run from the Director directory on the Windows render desktop. On Dec 15, 2026 both stdio endpoints initialized, listed tools and returned real content. No account login, external model call, project creation or render was part of that check.

```powershell
python -B creative_mcp.py doctor
python -B creative_mcp.py config
python -B creative_mcp.py patch
python -B -m unittest -v test_creative_mcp
```

The doctor returns JSON and exits nonzero when either server is missing or fails a read, and reports the OpenMotion Studio daemon state alongside (see below). `python -B connections.py` is the six-server check: it also exercises expected-tool reads for `lci-director`, `eve-harness` and `eve-mix`, and asserts the full ffmpeg catalogue — at least 41 tools including `cut`, `join`, `render` and `probe` (see `connections.py`). It negotiates MCP 2025-06-18 and prints names, versions, byte counts and content hashes. Run it once per installation or after a tool change. Supervise the actual job using its existing session.

## Using the tools

| Server | First call | How to use the result |
|---|---|---|
| opendesign | search_catalog with {"kind":"systems","query":"vercel","limit":2} | Pass one returned URI to read_catalog. Extract two specific constraints for the brief. The approved typeface and project palette still govern. |
| opendesign | search_catalog with {"kind":"templates","query":"linear"} | Read one recipe for layout or pacing. Screen out unsuitable references before forwarding excerpts. |
| openmotion | openmotion_list_templates with {} | Search the returned local JSONL index for a precise templateId. Pass that ID to openmotion_get_template. Avoid loading the whole file into a model prompt. |
| openmotion | openmotion_get_project for an existing authorized project | Use its exact revision for edits. Check the available schema before calling an editing or export tool. Human playback and technical proof are separate gates. |
| ffmpeg | ffmpeg probe / edit tools from the installed ffmpeg-skill copy | Wired through studio.py, not creative_mcp.py: when `.creative/ffmpeg/skills/ffmpeg-skill` is installed, its MCP server (all tools enabled) joins the native patch and its skill joins customSkillDirs. Probe before editing; verify after. |

OpenDesign runs the official stdio implementation over a **read-only snapshot** of upstream design systems, skills and template recipes. Director exposes upstream list_skills plus search_catalog and read_catalog, two adapters for the server's native resource methods. A short-lived HTTP endpoint serves public catalog data only on 127.0.0.1 with an OS-assigned port. It closes with the child. This configuration has no personal projects, cloud generation, daemon database, login or write tools.

OpenMotion uses the existing source checkout and its own mcp.ts. The repository catalog works locally. Studio, project changes and exports can have side effects, so use only the operations requested by the brief. `MOTION_DATA_DIR` resolves by precedence: the `DIRECTOR_MOTION_DATA_DIR` environment variable, then the recorded workstation (`.state/workstation.json`, persisted by `creative_mcp.record()`), then the shared OpenMotion Studio data dir when it holds `projects.json` or `preview.json`, else the private `.creative/mcp/motion` root. The Linux installation records the shared Studio workspace, so Director teams and the Studio see the same projects. Telemetry is disabled for this launch (`OPENMOTION_TELEMETRY=0`). `creative_mcp.studio_status()` (also in `studio.py doctor` output as `motion_studio`) reads the Studio's preview file and health endpoint and reports `running` only when the answering daemon serves the same data dir and is ready; a daemon serving another directory reports `mismatch`, a live but unready one `not-ready`. The browser path resolves from `MOTION_BROWSER_PATH`, system Chrome/Edge/Chromium, then the newest Playwright Chromium build under `~/.cache/ms-playwright` — on a box whose system browser was wiped, the Playwright build keeps OpenMotion's browser tools drivable instead of the path silently disappearing. The desktop also had npm 0.6.9 without the repository catalog. Director leaves that installation and its processes alone.

## Integration and reproducibility

Append creative_mcp.patch() to the native dsh patch at job creation. It emits an insert row per installed server with toolLoading set to on-demand. Keep the saved patch unchanged through resumes. creative_mcp.servers() returns the raw stdio entries. The config command wraps those entries under mcpServers for a compatible host. These paths are machine-specific. Keep local config, caches and .creative/ out of packages and source control.

The installed desktop needs no rebuild. For another machine, provide Python 3.10+, Git, Node 24, PyYAML for preparation only, and the two upstream source trees. The OpenMotion tree must include installed dependencies, esbuild and the repository template library. The tested esbuild was 0.28.2. Point these process-local overrides at the checkouts if their locations differ.

```powershell
$env:DIRECTOR_OPENDESIGN = 'D:\SkillRepos\nexu-io_open-design'
$env:DIRECTOR_OPENMOTION = 'D:\VerstakPrivate\openmotion'
python -B creative_mcp.py prepare
python -B creative_mcp.py doctor
```

Preparation reads the pinned Git tree and fetches the SDK modules needed by the OpenDesign stdio entry point from the npm registry. It checks SHA-512 values against the upstream lock, bundles the entry with local esbuild and writes od-stdio.mjs, catalog.json and licenses.json only under .creative/mcp. Existing runtime files are preserved. On a machine without one of the installations, config omits the unavailable server and doctor reports the gap.

## Desktop evidence on Dec 15, 2026

| Read | Observation |
|---|---|
| OpenDesign list_skills, search_catalog, read_catalog | 3 exposed tools, 152 design systems, 169 skills and 115 template recipes. od://design-systems/agentic/DESIGN.md returned 3,127 bytes. The source package is 0.27.4 and the wire server identifies as 0.2.0. |
| OpenMotion tools/list, resources/list | Measured 2026-12-16 on the installed checkout `/home/hatch/workspace/tools/open-motion/mcp.ts` with a raw MCP handshake in the native.patch.yml environment: 34 tools, 81 resources, 0 resource templates. The server identifies as version 0.0.1. An earlier Dec 15 reading of 16 tools and 61 resources was stale; the workflow resource `openmotion://workflow/production/start` returned 8,845 bytes. |
| Separate OpenMotion template inventory | 395 JSONL rows comprising 287 Prism templates, 4 built-ins and 104 skills. The first process took 713.42 s while disk access was slow. Reuse the index returned by the tool. The configured tool timeout is 900 s. The doctor uses a smaller workflow read. |

## Sources

- [OpenDesign stdio server](https://github.com/nexu-io/open-design/blob/5898d2fe6b4fe3696dac5b813a52a2ddeabbff45/apps/daemon/src/mcp.ts), [lockfile](https://github.com/nexu-io/open-design/blob/5898d2fe6b4fe3696dac5b813a52a2ddeabbff45/pnpm-lock.yaml) and [content](https://github.com/nexu-io/open-design/tree/5898d2fe6b4fe3696dac5b813a52a2ddeabbff45/design-systems), Dec 10, 2026.
- [OpenMotion source setup](https://github.com/nexu-io/openmotion#manual-mcp), checked Dec 15, 2026. The local checkout has no Git metadata. On Dec 15 its mcp.ts SHA-256 was a773c6e411a30454849889469eb63d3a5edd00353da7e86a6d97329e11287e6b; the installed copy measured Dec 16 hashes d68ca4caaad8ccc888ee54622e4ab909ea80182ed8c0b58ef45f100bbc7c7ce6, so the tool and resource counts grew with the checkout.
- [DeepSeek Harness release](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.3.0-rc.2), Dec 14, 2026. The local dsh-mcp-client schema was inspected Dec 15, 2026.
