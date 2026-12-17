# MCP wiring audit — 2026-12-16 (by-product of [[build-mcp-optimise-log]])

Measured, not doc-trusted. Probes by AUDIT (Claude Desk) Dec 16 evening unless noted; the frozen DeepSeek team's own probes (`.state/mcp-optimise/native/scratch/`, Dec 16 ~03:00 UTC) agree where they overlap.

| Server | Wired via | Target on disk | Tools (measured) | Notes |
|---|---|---|---|---|
| lci-director | native.py insert + studio.sources() → bridge.py | ✓ | **14** (probe today) | GUIDE.md said 12, team probe said 13, today 14 — the +1 is `ffmpeg_contract` (STEP 4). v2.0.0 |
| opendesign | creative_mcp.patch() → `creative_mcp.py design` bridge | ✓ od-stdio.mjs + catalog.json | **3** (list_skills, search_catalog, read_catalog) | NOT the OpenDesign daemon and NOT 22 tools — that figure is the full daemon's surface in the connector doc. Bridge is a read-only catalog shim over a pinned bundle (ref 5898d2fe); 152 systems, 284 skills+recipes. Daemon itself: not part of this wiring; not running |
| openmotion | creative_mcp.patch() → tools/open-motion/mcp.ts | ✓ | **34 tools / 81 resources** (fresh probe today, ok) | v0.0.1. Matches GUIDE/MCP.md (round-2 correction holds) |
| eve-harness | studio.extra_patch() → eve-kit/mcp.mjs --read-only | ✓ | 9 (probe today) | v1.0.0, separate EVE_HOME store |
| eve-mix | studio.extra_patch() → eve.mjs mix-mcp | ✓ dist/index.js gate | 9 (probe today) | server identifies as "eve-kit" v0.1.0 |
| ffmpeg | studio.extra_patch() → .creative/ffmpeg/.../mcp/server.py, FFMPEG_SKILL_MCP_FULL=1 | ✓ | **41** (connector client, today) | FULL set; client's ALLOWED_TOOLS names 42 incl. `crop`, which the server does not expose. FFMPEG_SKILL_ROOTS deliberately unset (access fence, not capability) |
| context7 | ~/.dsh/cordis.patch.yml home-level insert, streamable-http, keyless | n/a (hosted) | **2** (resolve-library-id, query-docs; connector client, today) | The only wiring that lives outside the repo — survives in ~/.dsh, applies to every dsh profile |
| hyperframes root | skill-filesystem customSkillDirs → .creative/hyperframes/skills | ✓ | 10 skill dirs | gated on reverse-any-video/SKILL.md existing; reverse-any-video visible to the dsh worker |

## Dead / stale things the audit found
- `.state/effective.patch.yml` (Dec 16 02:20 generation) pointed OpenMotion at the **private** `.creative/mcp/motion` dir (only a template-cache in it) while `.state/director.mcp.json` (Dec 15 23:07) pointed at the shared Studio workspace — two generated artifacts disagreeing because generation is state-dependent (env → recorded → shared-probe → private fallback). Regenerated in the build; see [[build-mcp-optimise-log]].
- `director.mcp.json` carried `MOTION_BROWSER_PATH=/opt/microsoft/msedge/msedge` — Edge was wiped by a VM replacement; path dead. Regeneration silently *dropped* the key (no candidate existed) until the Playwright-Chromium fallback was built.
- `director.mcp.json` had ffmpeg on `python3` while studio.sources() now uses `sys.executable` — artifact predated the fix.
- GUIDE.md: "five MCP servers" table omitted ffmpeg + context7; lci-director count stale at 12.
