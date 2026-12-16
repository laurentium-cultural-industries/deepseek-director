# 02 — The Modification Playbook: how to change dsh, and what Director already changed

**Leg 2 (MODIFY), dsh research swarm — for the "ultimate design harness" synthesis.**
Consumer question throughout: *what can we take, change, or learn from upstream dsh when building a design harness inside Director?*

## 0. Sources, version, licence — read this first

| Tag used below | Source | What it is |
|---|---|---|
| **[INSTALLED]** | `~/workspace/deepseek-director/.runtime/node_modules/@deepseek-ai/` | **Primary source.** The complete installed codebase of the exact pinned build Director runs: `@deepseek-ai/dsh` **0.3.0-rc.2** (`.runtime/package.json` pins `"@deepseek-ai/dsh": "0.3.0-rc.2"`; every `dsh-*` package's `package.json` reads `version: 0.3.0-rc.2`). Each package ships `src/` (TypeScript source), `lib/` (built JS), a long-form `README.md`, `LICENSE`, and — for bundles — a `cordis.patch.yml`. Read as text only; nothing was executed. |
| **[DIRECTOR]** | `~/workspace/deepseek-director/` (`director.py`, `native.py`, `studio.py`, `creative_mcp.py`, `bridge.py`, `catalog.py`, `direction.py`, `team_plugin.py`, docs) | Alex's own fork/modification layer, read in full for the files cited. |
| **[HOME]** | `~/.dsh/cordis.patch.yml`, `~/.dsh/profiles/headless/{package.json,cordis.patch.yml,cordis.yml}` | The live user-level dsh home on this machine. |
| **[GITHUB]** | `github.com/deepseek-ai/deepseek-harness` at tag `dsh-v0.3.0-rc.2` via web fetch (only `docs/subsystems/agent-team.md` was fetched for this leg) + Director's own README source map | Secondary. The local clone at `~/workspace/tools/deepseek-harness-src` was **still empty at both checks during this leg** (start and midway), so no claim below rests on it. |

**Licence [INSTALLED]: MIT, Copyright (c) 2026 DeepSeek** — verified in `.runtime/node_modules/@deepseek-ai/dsh-base/LICENSE` (identical MIT text ships in every `dsh-*` package inspected; `dsh-mcp-client/package.json` also declares `"license": "MIT"`). MIT permits copy/modify/merge/publish/distribute/sublicense/sell with the copyright + permission notice retained. **There is no licence obstacle to forking, vendoring, or re-bundling any part of dsh into the design harness** — the only obligation is keeping the notice in copies/substantial portions.

**The one-sentence model of dsh [INSTALLED]:** dsh is not an app with settings; it is a **Cordis plugin composition**. The core (`@deepseek-ai/cordis`, ~4.2.0) owns only plugin loading/unloading, dependency injection, lifecycle and events — *every* capability (model route, tools, skills, sessions, sandbox, teams, UI, MCP) is a plugin row in a YAML patch list. Modification therefore almost never means editing code; it means **adding, replacing, disabling, or re-configuring rows**, and Director is a worked example of exactly that.

---

## 1. The patch system (Cordis) — the master extension point

### 1.1 What a patch is

A patch file is a top-level YAML array of loader entries. Each entry is one of:

- **Address an existing row by `id`** — restate it with a new `config`, or `disabled: true/false`. From the header comment of `dsh-base/cordis.patch.yml` [INSTALLED], verbatim in substance: *"Later bundle patches and the user's profile cordis.patch.yml address these rows by id, with the last write winning per row"* and ***"A patch replaces the targeted row's whole `config` rather than merging into it"*** — so a row whose value differs by mode lives in the mode bundle, and any override must restate the *complete* config it wants, not a delta.
- **`- insert:` a list of new rows** — each with a fresh `id`, a `name` (the npm package / plugin module to load), optional `config`, `disabled`, and `inject` (extra required services). This is how new plugins, MCP servers, model routes and skill roots all enter.
- **`!!js` expressions** — config values may be JavaScript evaluated at load (`!!js "process.env.DSH_PERMISSION_MODE ?? 'workspace-write'"`, `!!js dshHomePath('sessions')`, `!!js ctx.headlessStartup.task`). Powerful and dangerous: a patch file is code, not data.

Underneath, the loader is `@deepseek-ai/cordis-plugin-loader` [INSTALLED]: entries have `id / name / config / group / disabled / inject / intercept / isolate`; `loader.create/update/remove/resolve` mutate the running tree; groups (`group: true`, config = child entry list) nest trees; `@deepseek-ai/cordis-plugin-include` makes the tree file-backed; a plugin itself is a module exporting `name`, `inject`, and `apply(ctx, config)` (or a `Service` subclass), registering services on `ctx`, subscribing to typed events with `ctx.on(...)`, and cleaning up via `ctx.effect(...)` disposal when its fiber unloads (Cordis core README [INSTALLED]). **Writing a brand-new plugin is therefore a fully sanctioned extension point, not a hack** — §2.6.

### 1.2 The layer stack (lowest → highest, last write wins per row)

Verified from `dsh-base/cordis.patch.yml`'s header, the headless bundle patch, and [HOME]:

1. **Bundle patches, in profile order.** A profile is a directory with a `package.json` whose `dsh.profile.bundles` lists bundle packages; each bundle package's `package.json` `dsh.bundle` points at its `cordis.patch.yml`, applied as one insert over the empty root. Live example [HOME]: `~/.dsh/profiles/headless/package.json` = bundles `["@deepseek-ai/dsh-base", "@deepseek-ai/dsh-headless"]`. `dsh-base` contributes ~120 rows (the whole shared core); `dsh-headless` then overrides a handful (persona, sandbox-policy, disables `hmr`, `credentials`, `authorization`, `deepseek-account`).
2. **Profile patch** — `$DSH_HOME/profiles/<name>/cordis.patch.yml` ("Your patch layer for this dsh profile, applied after every bundle layer" [HOME]; currently `[]` on this machine).
3. **Home (global) patch** — `$DSH_HOME/cordis.patch.yml`, machine-global across profiles. Live example [HOME]: it inserts one row, `mcp-context7` (`@deepseek-ai/dsh-mcp-client`, streamable-http, `https://mcp.context7.com/mcp`, keyless). Pre-written 2026-11-17.
4. **Invocation `--patch <file>` overlays** — one or more patch files passed on the CLI for a single run (`dsh --profile headless --patch X --dump-config`). This is the layer Director lives at (§3). `--dump-config` prints the fully composed entry list — the sanctioned way to *verify* a composition without running a model.

Two corollaries that govern everything else:

- **You never edit the installed tree.** All sanctioned change lives in layers 2–4 or in a new bundle (§2.5). Editing `.runtime/node_modules` would be overwritten by the next install and is not what any upstream mechanism expects.
- **Row order carries no load semantics** (base patch header: "activation is service-availability driven"); precedence is purely *layer order × last-write-per-id*.

### 1.3 Live config, HMR, and the plugin manager

- `dsh-hmr` + the `hmr` row (config `root: []` — module roots are opt-in) hot-reloads plugin modules and profile config in long-lived profiles; the headless bundle disables it (`- id: hmr, disabled: true` [INSTALLED]).
- `dsh-config-editor` / `dsh-settings` rows persist live Settings-form edits *through the active profile patch* — i.e. the UI writes patch YAML, it does not keep a private config store.
- **`@deepseek-ai/dsh-plugin-manager`** [INSTALLED] is the sanctioned no-hand-editing route: it enables/disables individual rows (writing only a minimal `disabled` override into the profile patch, removing it again when the bundle layers already give the requested state), selects bundles (editing the ordered `dsh.profile.bundles` list — order matters, enabling appends and can change precedence), and installs/removes external bundles via pnpm into the profile directory (`dsh plugin --profile <p> add/remove/...` CLI, Web Plugins page, or the `plugin_manager` tool in Standard/PTC/Creator presets). Hard facts from its README: installed Host code **executes in-process, outside the workspace sandbox**; every tool action needs `danger-full-access` or per-call approval; version compatibility (`engines.dsh` + DSH peer deps) is checked *before* pnpm runs, with an exact `package@version` → exact-runtime exemption mechanism in the profile's `compatibility.json` that requires explicit risk acceptance; without HMR, changes report `restart-required`.

---

## 2. Every sanctioned extension point

### 2.1 Skills — filesystem discovery with ranked roots

**Upstream mechanism [INSTALLED]** — `dsh-skill` (registry) + `dsh-skill-filesystem` (provider, `src/index.ts` + `src/discover.ts` read in full) + `dsh-tool-skill` (model-facing catalog/loader):

- A skill is a directory with `SKILL.md` (or a flat `*.md` file) whose YAML frontmatter **requires `name` and `description`**; optional `whenToUse`, `metadata`, and invocation policy: `disable-model-invocation: true` (model cannot auto-invoke) and `user-invocable: false`. Legacy camelCase keys are rejected loudly. Invalid files are logged and skipped, never fatal.
- Discovery scans roots in a fixed **rank order — lower rank wins a name collision**: project `.dsh/skills` (100) → project `.agents/skills` (200) → **`customSkillDirs` (300)** → user `$DSH_HOME/skills` (400, its `.system` child skipped) → user `$DSH_AGENTS_HOME/skills` (500) → bundled. Project roots are found by walking up from cwd to the `.git` marker. Roots are **watched (Chokidar) and the catalog hot-invalidates** on add/change/unlink — dropping a folder in is live, no restart.
- Config surface (the `skill-filesystem` row): `providerName`, `includeDefaultRoots`, `dshHome`, `agentsHome`, **`customSkillDirs: string[]`**, watch tuning, `bundledSkillDir`. That one array is the entire "add a skills directory" API.
- Two more skill channels ship in base: **`dsh-upstream-skills`** — a CLI-app plugin can register an entry skill whose backing files are downloaded from a vendor GitHub repo at a **pinned commit, verified by byte count + SHA-256 digest**, published into `$DSH_HOME/cache/<name>/…`, and removed when the plugin unloads; and **plugin-bundled skills** — e.g. `dsh-agent-preset/skills/` ships `dsh-doc` and `dsh-upgrade-plugin`, and `dsh-skill-office` ships the office skills, each loaded because a patch row loads their plugin.

**How to use it:** put `SKILL.md` folders in any root above; to add a root, patch the `skill-filesystem` row restating its config with your `customSkillDirs` appended (remember: whole-config replacement). No code, no registry edit.

### 2.2 MCP servers — one `dsh-mcp-client` row per server

**Upstream mechanism [INSTALLED]** — `dsh-mcp-client` (`src/index.ts` read in full; v0.3.0-rc.2, depends on `@modelcontextprotocol/client` 2.2.0):

- **One plugin instance = one server.** There is no `mcp.json` in core dsh; each server is an `- insert:` row naming `@deepseek-ai/dsh-mcp-client`. Tools register on `ctx.tools` as **`mcp__<serverName>__<toolName>`**; `serverName` must match `[A-Za-z0-9_-]{1,32}` and be unique per registration scope (duplicates throw at load).
- Transports: **`stdio`** (`command`, `args` — passed directly, no shell interpolation — `env`, `cwd`) and **`streamable-http`** (`url`, `headers`, optional per-entry `oauth`; OAuth + an `Authorization` header together are refused).
- Tuning per row: `toolCallTimeoutMs`, `startupTimeoutMs`, `closeTimeoutMs` (default 5000), **`toolLoading: eager | on-demand`** (on-demand lists tools in a prompt catalog for the agent to load instead of registering them all; `catalogDescriptionMaxLength` default 160), `failOnStartupError`, `expandTemplates` (resolve `${credential:…}` in transport strings at runtime, redacted from diagnostics), `reconnect` policy, `maxInstructionBytes` (default 32768, caps server-supplied instructions). Activation **blocks on initial connection + tool sync**; disposal disconnects, unregisters tools, releases the namespace; HMR hot-swaps instances.
- Siblings in base: `dsh-mcp-resources` (MCP resources as context) and an MCP *manager* pattern — a managing plugin creates its own `McpClientHost` (exported from the package) to validate/mount/probe/authorize servers programmatically, which is how Settings-screen server lists work.

**How to use it:** append one insert row per server to any patch layer (the [HOME] Context7 row is the minimal template). Prefer `toolLoading: on-demand` for fat servers — it is the difference between a usable tool catalog and prompt bloat.

### 2.3 Model routes — three adapters, one dormant-by-default multi-provider twin

**Upstream mechanism [INSTALLED]** — base patch rows + `dsh-llm-pi-ai` README (read in full):

- `agent-default-model` row: `{provider: deepseek-official, model: deepseek-flash}` is the transport-independent default; Settings may supply a saved selection, read at Agent creation.
- Native DeepSeek routes: `llm-deepseek` (`dsh-llm-deepseek-api-key`) and `llm-deepseek-account` (`dsh-llm-deepseek-account`, desktop sign-in). Neither inlines a key/endpoint: both resolve per request from the `llm-deepseek:` settings section via `dsh-authorization` / `dsh-deepseek-auth` / `dsh-credentials-local`. Credential sources, in order: managed `$DSH_HOME/.credentials.yaml`, inherited environment, project `.env`, user `.env`. The Models page writes only the managed document, which is "never materialized into the process environment."
- **`llm-pi-ai` row: mounted dormant in base** — "zero routes (and no extra models in the picker) until a `llm-pi-ai:` settings section supplies provider profiles — then those routes register live … and drop again when the section empties." Profiles give any pi-ai catalog provider (Anthropic, OpenAI, Gemini, OpenRouter, Azure, Bedrock…) or a hand-declared gateway: `apiKeyEnv` (a *reference*, resolved per request; the secret never enters the config file), `baseURL`, `api` (wire protocol), `models` (replaces the route catalog wholesale; each entry defaults unset fields from the installed model), `modelOverrides` (reshape single catalog models), `compat` (thinking format, system-prompt role, output-cap field…), `reasoningEfforts` (per-model level→wire-spelling map), image budgets, `retryPolicy`.
- **Provider rows** — the composable form: a patch layer that only *adds* a route inserts a row named `@deepseek-ai/dsh-llm-pi-ai/provider` with `config: {provider: <route-key>, …profile fields}`. This exists precisely because setting `providers` on the adapter row replaces the whole dictionary. Last declaration of a route key wins; a key naming an installed pi-ai provider inherits its endpoint/protocol/models, any other key must declare `api` + `baseURL` + `models`. OAuth/interactive-key sign-in for catalog providers stores credentials at `llm-pi-ai/<provider id>` in the harness credential store.
- Failure discipline worth copying: unknown model / missing credential / quota vs rate-limit are distinct stable error codes, failing *before* network I/O where possible.

**How to use it:** never fork the LLM layer. Add a provider row in a patch; pick the model via `agent-default-model` or per-session selection.

### 2.4 Instructions, persona, presets, modes — the prompt surface

- **`dsh-agent-instructions`** [INSTALLED]: loads `AGENTS.md`/`CLAUDE.md` chains — user-global (`$DSH_HOME/AGENTS.md`, then `<agentsHome>/AGENTS.md`) and project (project-root → cwd, broad-to-specific, `.local.md` overlays last). Only required config is `maxBytes` (base sets 65536, applied *per chain*); candidates/markers are configurable. Refresh is touch-driven (next successful fs tool call or resume), changes arrive as durable session messages, dedup is content-based. **This is the sanctioned "standing instructions" channel** — no patch needed, just files.
- **`system-prompt` row**: `personaPrefix` is a deployment choice restated per mode bundle (headless sets "You are a coding agent powered by the {{model}} model."). Patch the row to change the persona.
- **Agent presets**: `dsh-agent-preset` + `dsh-agent-preset-registry` (disabled in base, **enabled by the headless bundle**) compose per-preset tool/skill selections (Standard, PTC, Creator…); preset rows are read-only to the plugin manager. A preset is the sanctioned way to give different jobs different tool faces without different patches.
- **Behaviour rows are all just rows**: `plan-mode` (its entire instruction text is the row's `config.section` — restate to retune), `goal` + `goal-round-driver` + `command-goal`, `compaction-basic` (`thresholdRatio`/`retainTokens`), `tool-result-pruner` (`thresholdChars`/`headChars`/`tailChars`), `image-offload`, `repeat-tool-reminder` (thresholds [3,5,8]), `spill-policy` (`maxInlineTokens: 12500`), `session-query-sqlite` (`openAt: never` in base — flip to `first-search`/`startup` with a durable `path` in a patch to enable full-text session search), `session-telemetry-otel` (FEEDBACK_ONLY by default; env kill-switch `DSH_TELEMETRY_DISABLED`).

### 2.5 Bundles and plugins — shipping your own composition

- A **bundle** = an npm package whose `package.json` carries `dsh.bundle → cordis.patch.yml`. Profiles select bundles via `dsh.profile.bundles` (ordered). Official optional/experimental bundles already in the install [INSTALLED, from `@deepseek-ai/dsh`'s dependency list] include `dsh-experimental-ralph-bundle`, `-auto-review`, `-tool-worktree`, `-session-search`, `-plugin-market-bundle`, `-forge-bundle`, `-liveshare`, `-voice-input-bundle`, `-badge-skill-bundle`, `-cot-translation-bundle`, `dsh-read-aloud-bundle`, `dsh-office-frame-forwarding-bundle`, `dsh-cua-mcp` (computer-use MCP), `dsh-timeline`, `dsh-session-auto-resume` — all shipped **off** until selected.
- A **plugin** = any Cordis module (`name`/`inject`/`apply`, §1.1) in any package; a bundle is how you ship a set of them + their rows together. Install paths: pnpm into a profile dir + bundle selection (plugin-manager), or — for a single run — an `- insert:` row in a `--patch` file naming any resolvable module.
- **Sandbox/permission is also composition**: `sandbox-policy` row (`mode` from `DSH_PERMISSION_MODE`, default `workspace-write`; presets `read-only` / `workspace-write` / `danger-full-access` in the `permission` row), `approval` row policy, per-CLI `--permission-mode`. File effects are bounded by `dsh-fs-sandbox` regardless of which plugins you add — but note the plugin-manager warning: *installed plugin code itself runs in-process, outside the workspace sandbox.*

### 2.6 Teams, subagents, workflows — orchestration knobs

From the base patch [INSTALLED] and the agent-team subsystem doc [GITHUB]:

- `agent-team` row: `maxTasks: 256`; enablement is a **per-root-session saved selection** (`agentTeam.enabled`, default false for new sessions in upstream; only the root can `setEnabled`). Tasks form a DAG: `blockedBy` edges must be acyclic, mutations are compare-and-set on a `revision` counter, `writeScopes` are **advisory path prefixes, not locks** (views surface overlap warnings). Team state replays from the lead session's log.
- `subagent` row + providers: spawn (`subagent`, fresh context) and fork (`subagent_fork`, inherits history for KV-cache reuse, no model-selection args); `tool-subagent-control` (interrupt off by default). Concurrency/depth are row config (`maxActiveSubagents`, `maxDepth`) — Director sets 7/1 (§3).
- `workflow-ptc` + `tool-workflow`: programmatic tool-calling workflows with the spawn provider — deterministic multi-step orchestration as code, mounted in base but unused by Director today.
- `dsh-acp` / `dsh-acp-app`: an Agent Client Protocol surface — an alternate client/host seam, present in the install, unused by Director.

---

## 3. What Director already changed vs upstream — diff-level account

**Headline finding [DIRECTOR]: Director does not fork dsh's code at all.** There are no edits inside `.runtime/node_modules`. Director is (a) a **generated `--patch` overlay + isolated `$DSH_HOME`** for native runs, (b) an **additive overlay patch** for the pre-existing mdl installation, and (c) a large **supervisor layer that lives entirely outside dsh** and talks to it through its sanctioned seams (headless CLI, MCP, session logs). That is the upstream-intended modification shape, executed thoroughly.

### 3.1 Pinning and validation (`native.py`, `.runtime/package.json`) [DIRECTOR]

- `.runtime/package.json` pins exactly `{"@deepseek-ai/dsh": "0.3.0-rc.2", "playwright": "1.66.0"}`; `native.py: VERSION = "0.3.0-rc.2"`, and `runtime()` refuses to run unless the installed `dsh/package.json` version equals it, resolving Node from `.runtime/node_modules` (bundled `node-win-x64` on Windows).
- Every native job runs with `DSH_HOME = <state>/native-home` and `DSH_AGENTS_HOME = <home>/agents` — an **isolated home**, so Director jobs do *not* inherit this machine's `~/.dsh` home patch (Context7) or user skills. Composition is 100% Director-generated, reproducible per job.
- `validate()` runs `dsh --profile headless --patch <generated> --dump-config` (with all `*_KEY/_TOKEN/_SECRET/_PASSWORD` env vars scrubbed) and asserts the composed output contains `mcp-lci-director`, `agent-team`, the expected model, `maxActiveSubagents`, `defaultEnabled`, `customSkillDirs`, and that the session model's `reasoningEffort` presence matches the route's capability flag. **Patch-freeze discipline:** the patch is written once to `run/native.patch.yml` at job creation and reused unchanged on resume; `director.py` likewise requires the brief's hash to match at `start`.

### 3.2 The generated native patch (`native.config()`) — row-by-row diff vs base+headless

| Row | Upstream default | Director's change |
|---|---|---|
| `agent-default-model` | `deepseek-official / deepseek-flash` | Provider/model from route resolution (below); `reasoningEffort: high` (focused/single-file jobs) or `max` (team jobs); **omitted entirely for gateway routes** whose hand-declared model reports no effort support (any explicit value, even `off`, fails boot with `UNSUPPORTED_REASONING_EFFORT`) |
| `llm-deepseek` | (deployment choice) | `reasoningEffort` always set concretely (`high`/`max`) — this row configures the provider plugin, not the session model |
| `compaction-basic` | (bundle default) | Focused: `thresholdRatio 0.0625, retainTokens 8192`. Team: `0.125 / 24576` |
| `agent-team` | `maxTasks 256`, per-session enablement default off | Adds `defaultEnabled: true` (team jobs) / `false` (focused); keeps `maxTasks: 256` |
| `subagent` | (bundle default) | `maxActiveSubagents: 7, maxDepth: 1` — matches the brief's "eight live members including lead" |
| `session-log-deepseek` | enabled | `enabled: false` |
| `tool-result-pruner` | `8192 / 4096 / 1024` | Focused jobs only: tightened to `4096 / 2048 / 768` |
| `credentials` / `authorization` / `deepseek-account` | **Disabled by the headless bundle** (one-shot jobs use launch-time credentials) | In `DIRECTOR_DSH_AUTH=account` mode only: **re-enabled**, with `credentials` pointed at the user's desktop store path (`~/.dsh/.credentials.yaml` — path only, contents never read by Director). Absent the file, Director refuses before launch |
| `llm-pi-ai-<provider>` (insert) | dormant, zero routes | One provider row per `DIRECTOR_MODEL=<route>:<model>` — routes `anthropic / openai / gemini / openrouter` mapped to pi-ai APIs + key env names, plus a `gateway:` route for any OpenAI-compatible/self-hosted server (`DIRECTOR_MODEL_BASE_URL/API/KEY_ENV`, https or localhost-http only, no URL credentials). Only the key's *variable name* is written into the patch |
| `mcp-lci-director` (insert) | — | Director's own MCP server (`bridge.py`, §3.4), stdio, `toolLoading: on-demand` |
| `skill-filesystem` | default roots only | Whole-config restatement adding `customSkillDirs` (§3.3) — via `studio.extra_patch()` |
| MCP inserts (insert) | — | OpenDesign, OpenMotion, ffmpeg, Eve servers (§3.3) |

Route precedence [DIRECTOR]: `DIRECTOR_MODEL` (any pi-ai/gateway route) > `DIRECTOR_DSH_AUTH=account` (desktop dsh sign-in) > `DEEPSEEK_API_KEY` env (default DeepSeek route). Resume is **route-locked**: `invoke()` refuses if the session's recorded route ≠ current `DIRECTOR_MODEL`. No key is required for supervision/handoff/worker-port use.

Invocation itself uses only sanctioned CLI surface: `dsh --profile headless --patch native.patch.yml --json --permission-mode workspace-write [--add-dir <run>] [--session-id <id>]`, prompt on stdin, JSON event stream appended to `events.jsonl`.

### 3.3 Skills and MCP wiring (`studio.py`, `creative_mcp.py`) [DIRECTOR]

- **`customSkillDirs`** (via `studio.extra_patch()`): `plugin/skills` (Director's own 4 skills: `director-studio`, `director-worker`, `eve-composition`, `film-reverse`), `.creative/packs` (the locked skill mirrors, §3.5), `.creative/fframes/skills` and `.creative/ffmpeg/skills` when present. For the mdl overlay variant (`include_director=True`) the skill row is *omitted* — existing roots are preserved and only MCP insert rows are emitted.
- **MCP inserts, all `toolLoading: on-demand`**: `lci-director` (bridge.py); `eve-harness` (Eve kit MCP, **`--read-only`**, `EVE_HOME` isolated under state); `eve-mix`; `ffmpeg` (ffmpeg-skill server with `FFMPEG_SKILL_MCP_FULL=1`); optional `eve-native` over streamable-http, accepted **only** if the URL matches `http://127.0.0.1:<port>/eve/v1/mcp`. Timeouts raised: `startupTimeoutMs 60000`.
- **`creative_mcp.patch()`** appends OpenDesign + OpenMotion rows with per-server timeouts (OpenMotion: `toolCallTimeoutMs 900000`, startup 120000 — measured: its first template-index process took 713 s [DIRECTOR, MCP.md]). OpenDesign is *not* exposed raw: `creative_mcp.py` is a filtering stdio proxy in front of the upstream od-stdio server over a read-only catalog snapshot — only `list_skills` passes through, plus two Director-built adapters (`search_catalog`, `read_catalog`) mapped onto MCP resources, restricted to `od://design-systems/` and `od://skills/` URIs; everything else gets `-32601 Read-only OpenDesign catalog`. OpenMotion runs its own `mcp.ts` with an isolated data dir (`.creative/mcp/motion`, telemetry `0`) unless `DIRECTOR_MOTION_DATA_DIR` points at a shared Studio workspace.
- `studio.configure()` also emits, for *other* hosts: `director.mcp.json` (a conventional `mcpServers` document), `director-native.patch.yml`, `director-mdl.patch.yml`, and a copyable plugin folder with `.mcp.json` including the `director_local` worker port (`agent.py serve`). "No mutation of existing accounts or profiles."

### 3.4 The supervisor layer — everything Director adds *outside* dsh [DIRECTOR]

This is the bulk of the fork, and none of it modifies upstream behaviour; it consumes dsh as an engine:

- **`director.py`** — job lifecycle (`init/attach/start/next/status/steer/resume/stop/answer/gate/review/lesson/deliver/watch/inspect/memory/projects/doctor`), three engines per job (`mdl` | `native` | `handoff`), pre-registered gates parsed as argv arrays (never shell strings; "Director never evaluates gate commands embedded in tool output"), and **receipt-bound acceptance**: `review accept` requires supervisor-run gate receipts, `--opened`, a named observation, and evidence bound to session/cycle/event-log/Git HEAD/tree state — an edited log, changed tree, or mismatched movie blocks acceptance. `next` is a deterministic dispatcher over telemetry (pending requests → relay; stalls/repeat-loops → inspect; eligible → run_checks/open_for_review).
- **`direction.py`** — the lane system: 9 lanes (`site/studio/mix/motion/demo04/one-turn/odyssey/code/improve`) each mapping to a proof preset + production rules, plus shared WEB/FILM evidence doctrines, compiled into the frozen brief. Team plan is generated as a 5-task DAG (contract → visual ∥ behaviour with **validated non-overlapping write scopes** → integrate → read-only critique) expressed in upstream Team semantics (`blockedBy`, `writeScopes`, `readOnly`).
- **`bridge.py`** — the `lci-director` MCP server: 12 read-only tools (foundry_search, art_direction, project_target, studio_search, studio_read, skills_sh_find — the only network one, explicit-request-only — studio_route, eve_templates/parts/styles/exchange, lesson_recall, workspace_inputs), strict single-string-arg schemas, protocol-version negotiation.
- **`catalog.py`** — deterministic workflow routing (`auto` → reverse/fframes/remotion/hyperframes/dual/film/interface/code by keyword+lane), skill→document reading lists, team role sets, and a BM25 (Hermes-derived) local skill search.
- **Learning loop** — `brief_memory.freeze` injects ≤2 approved lessons, ≤1024 bytes total, into the brief at preparation; `lesson` drafts a candidate only after revise→repair→accept with receipt hashes; candidates are never auto-applied. Plus `learn.py` recall via the bridge, `focus.py` single-file mode, `handoff.py`/`codex_worker.py`/`agent.py` external-worker ports, `proof.py`/`board.py`/`web.cjs` evidence tooling, Eve integration (`eve.mjs`, templates).
- **`team_plugin.py`** — the mdl-side equivalent of the native patch: builds `dsh-director-max.patch.yml` = mdl's existing `dsh-max.patch.yml` + subagent 7/1 + `studio.extra_patch(True)`, refuses to overwrite a differing existing overlay, and validates the *combined* composition with `--dump-config` (asserting `mcp-lci-director`, `maxActiveSubagents`, `defaultEnabled`) before writing. `director.py cmd_start` picks effort `director-max` only if that overlay file carries its header comment.

### 3.5 Content mirrors as a modification channel [DIRECTOR]

Director treats *skills supply* as supply-chain: `packs.py`/`packs.lock.json` (HyperFrames 9 skills @ `f27187ee…`, Remotion 14 @ `5aa7ec5d…`, Wyatt Walsh ffmpeg @ `8833de8e…` — 24 dirs, 611 files, hash-manifest-verified, symlink-rejecting, staged-then-moved), `community.py`/`community.lock.json` (19 dirs incl. HyperFrames registry blocks + Remocn), and `catalog.enable()` as a separate operator-only step for staged skills.sh finds. Note the deliberate divergence from upstream's own answer to the same problem (`dsh-upstream-skills`, §2.1): Director pins *whole skill trees for offline, supervisor-controlled use* and explicitly does not execute bundled code on read, where upstream's service downloads at plugin load for CLI-app vendors. Both are digest-pinned; Director's is stricter (offline, no load-time network, human gate on enable).

### 3.6 What Director does *not* use (gaps = opportunities)

No custom Cordis plugin code; no bundle of its own (the patch is string-generated per job); no agent presets; no `workflow-ptc`; no session-query enablement; no HMR (headless disables it anyway); no ACP; none of the shipped experimental bundles; no `dsh-upstream-skills`; web search/fetch rows left at base defaults; `~/.dsh` home/profile patches left untouched by native runs (isolation), and the mdl profile's own patch files are appended-to only via the one named overlay.

---

## 4. Ranked further modifications for a design harness

Ranked by leverage for a *design* harness specifically. Each with its risk.

1. **Bundle-ify Director.** Ship Director's composition as a real bundle package (`dsh.bundle → cordis.patch.yml` + the plugin/skills/MCP rows as package content) instead of Python string-templated patches in `native.config()`/`studio.extra_patch()`. Gains: plugin-manager visibility, version-compat checks, profile selection, `--dump-config` diffing against upstream releases. *Risk: medium — bundle layers sit *below* profile/home patches, so per-job dynamic values (route, cwd, foundry path) still need a thin `--patch` overlay on top; a careless move could silently change precedence vs the mdl overlay. Migrate one row group at a time with dump-config diffs.*
2. **A design-critic agent preset.** Use `dsh-agent-preset` to define `design-critic` (read-only tools, proof/skill/web only) and `design-builder` presets instead of encoding roles only in brief prose + the generated team DAG. Presets are the upstream unit for "different jobs, different tool faces," and preset rows are manager-read-only (tamper-resistant mid-job). *Risk: low-medium — preset composition interacts with the team enablement selection; the registry row is disabled in base and enabled in headless, so verify the composed preset list in dump-config before relying on it.*
3. **Turn `proof.py` into a native Cordis tool plugin.** Today film/web proof reaches the model (if at all) via supervisor gates outside the session. A small plugin registering `proof_check` on `ctx.tools` (same pattern as `dsh-mcp-client`'s `apply`) would let the *critic inside the team* run frame-proof itself. *Risk: medium — plugin code runs in-process outside the sandbox; keep it read-only, path-scoped to the job output dir, and timeout-bounded like the MCP rows. MCP (current route) is the safer default; do this only if in-session proof calls become frequent.*
4. **Enable session-query for the learning loop.** Patch `session-query-sqlite` to `openAt: first-search` with a durable `path` under Director state. Upstream keeps it off deliberately (SQLite never opened, sidebar title-search only), but Director's lesson/recall machinery currently re-derives everything from its own receipts; full-text session search would let a lead find *its own prior jobs'* turning points. *Risk: low — cost is disk + a SQLite file to back up; content search across sessions widens what a compromised session could read, so scope it to the isolated native home only, never the mdl home.*
5. **Pin vision routes explicitly via pi-ai image budgets.** For design work the image path *is* the work: declare per-route `requestImagePixelBudget / requestImageMaxDimension / maxRequestImages` in the provider row instead of inheriting catalog defaults, and keep the `image-offload` row's behaviour in mind (oldest images → placeholders on overflow, irreversibly). *Risk: medium — budget changes resize historical images and break prompt-cache prefix reuse; changing them mid-session is explicitly costly in upstream's design. Set once per job, like the rest of the frozen patch.*
6. **Adopt `dsh-upstream-skills` for vendor skill sets that are GitHub-only** (the pattern Director currently re-implements in `packs.py` for HyperFrames/Remotion). Upstream's service gives digest-pinned, cache-published, unload-cleaned delivery for free. *Risk: medium — it downloads at plugin load (network on the critical path, GitHub availability), keeps only directory-existence checks afterwards (a tampered published dir stays listed), and deletes sibling pins per profile. Director's offline lock-mirror is strictly safer for the core packs; use upstream-skills only for long-tail vendor skills, behind the same operator-enable gate as `catalog.enable()`.*
7. **Use `workflow-ptc` for the deterministic parts of a cut.** Shot-plan → render → proof → board is a fixed pipeline with model judgment only at critique points; `tool-workflow` (spawn provider) expresses that as code instead of lead improvisation. *Risk: medium-high — PTC changes the tool-registry face (`tool-registry-ptc` is disabled in base for a reason: catalog stability/cache), and a rigid pipeline fights Director's steer/resume loop. Pilot on the `demo04` preset only, where the pipeline genuinely is fixed.*
8. **Evaluate the shipped experimental bundles, one at a time:** `auto-review` (a second-pass reviewer — overlaps Director's critic role), `ralph` (loop-until-done — overlaps `goal-round-driver`), `tool-worktree` (per-agent worktrees — could replace advisory writeScopes with real isolation), `session-search`, `cua-mcp` (desktop computer use for the render box). *Risk: varies, up to high — these are `experimental-*` for a reason, they are off by default, and several duplicate supervisor responsibilities Director already owns with receipts. Any adoption must answer: which Director mechanism retires in exchange?*
9. **Persona + plan-mode retune for design jobs.** Restate `system-prompt.personaPrefix` and `plan-mode.config.section` in the job patch with design-harness language (frame-accurate, look-at-the-output doctrine) instead of carrying all doctrine in the brief body — the prefix is the cache-stable part of the prompt, the brief is not. *Risk: low — but persona changes invalidate the Anthropic prefix-binding for replayed thinking (upstream drops signed thinking on prefix change), and any prefix churn mid-campaign costs cache reuse across jobs that share the frozen prefix. Change rarely, version the string.*
10. **Turn HMR on for a *development* profile only.** A `web`-profile dev composition with `hmr` row enabled + `root:` pointing at a scratch plugin lets harness developers iterate on items 1–3 without reinstalls. *Risk: low if quarantined — never in job homes: HMR + frozen-patch discipline are opposites, and a reloaded plugin mid-session changes the tool catalog under a live team.*

---

## 5. Steal this

Concrete modification ideas for the design harness, in grab-and-go form:

1. **Steal the patch-freeze pattern, keep it sacred.** Generate the whole composition per job, write it to the run folder, validate with `--dump-config` + token assertions, never mutate it on resume. Director already does this (`native.py validate()` / `team_plugin.py`) — the design harness should inherit it unchanged for *every* new row it adds.
2. **Steal the row, not the fork.** Every capability on the wishlist maps to an existing row type: new tool server → `dsh-mcp-client` insert; new knowledge → `customSkillDirs` or an `AGENTS.md` chain; new model → `dsh-llm-pi-ai/provider` insert; new behaviour → restate the behaviour row's whole config. Budget zero effort for editing upstream code; MIT lets us, the layering makes it unnecessary.
3. **Steal `toolLoading: on-demand` as the default for every MCP server.** Director does this for all six-plus servers; it is why a team can carry OpenDesign (152 systems / 169 skills), OpenMotion (34 tools / 81 resources) and ffmpeg simultaneously without drowning the tool catalog.
4. **Steal the read-only proxy trick from `creative_mcp.py`.** When an upstream MCP server is too powerful (OpenDesign's full daemon), don't fork it — interpose a filtering stdio proxy that passes an allowlist of tools, maps resources to two search/read tools, and hard-fails everything else. Reusable for Verstak, Figma, or any write-capable server the design harness wants to *consult* but not *drive*.
5. **Steal upstream's credential hygiene wholesale.** Keys never enter patch files — only env-var *names* (`apiKeyEnv`), credential-store paths, or `${credential:…}` templates with `expandTemplates`. Director's scrubbed-env `--dump-config` validation and "path only, never contents" account patch are the template.
6. **Steal the gateway-effort lesson.** Hand-declared pi-ai models report no reasoning-effort support; an explicit `reasoningEffort` — even `off` — fails boot. Capability flags must drive config generation (Director's `supports_effort`), never provider-name tests. Apply the same rule to image budgets and mid-conversation tool-change flags on any new route.
7. **Steal the DAG-with-advisory-scopes team shape — and know its limit.** Upstream `writeScopes` are advisory prefixes with overlap *warnings*, not locks; Director compensates by validating non-overlap at brief creation. For the design harness, keep that validation, and treat `dsh-experimental-tool-worktree` as the only upstream path to *real* isolation.
8. **Steal the digest-pinned skill mirror.** `packs.py`'s lockfile discipline (blob IDs, SHA-256 manifest, symlink rejection, staged-then-moved, operator-only enable) is stronger than upstream's own upstream-skills cache check. Use it as the design harness's standard for *all* third-party skill/component intake (HyperFrames blocks, Remotion elements, design-system packs).
9. **Steal the dormant-twin posture.** Upstream mounts `llm-pi-ai` with zero routes until settings supply one. The design harness should mount its heavy extras (CUA, session-search, workflow-ptc) the same way: present in composition, inert until a job's frozen patch activates them — no per-job install step, no dead weight when unused.
10. **Steal `--dump-config` as the universal regression test.** Any future dsh upgrade (rc.3, 0.4…) is absorbed by: bump the pin, re-run Director's validate assertions, diff the composed config. That is the entire upgrade playbook upstream's layering buys us — protect the assertions, extend them with every new row the design harness depends on.

---

*Method note: upstream claims rest on the installed 0.3.0-rc.2 tree [INSTALLED] unless tagged otherwise; the GitHub clone was empty at both checks and no claim rests on it. Director claims rest on the files named in §0, read in full. Nothing in either tree was executed, and no file outside this report was modified.*
