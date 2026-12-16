# 01 — dsh CODE deep-dive: architecture, Cordis patches, providers, MCP, sessions/steering, skills

**Worker leg 1 (CODE), dsh research swarm. Written for the "ultimate design harness" synthesis inside Director.**

## Provenance — what was actually read

- **PRIMARY SOURCE (local package):** the complete installed build Director pins —
  `~/workspace/deepseek-director/.runtime/node_modules/@deepseek-ai/`, i.e. `@deepseek-ai/dsh@0.3.0-rc.2`
  (`.runtime/package.json` pins exactly `"@deepseek-ai/dsh": "0.3.0-rc.2"`) plus its ~340 sibling
  `@deepseek-ai/*` packages. Every package ships **both** compiled `lib/` and the original TypeScript
  `src/`; all citations below are to `src/` files read end-to-end unless noted. Below, `R/` =
  `.runtime/node_modules/@deepseek-ai/`.
- **Clone (secondary):** `~/workspace/tools/deepseek-harness-src` was still an **empty working tree**
  at first check and at the mid-work re-check — no HEAD sha could be read. No claim below rests on it.
- **Web:** not needed; the local package is the literal harness Director runs and is newer/more
  relevant than repo HEAD for our purposes.
- **Licence:** **MIT**, Copyright (c) 2026 DeepSeek — read verbatim from `R/dsh/LICENSE` (identical
  LICENSE files ship in essentially every package). Code, designs and patterns are all takeable with
  attribution notice retained.

Repository identity (from `R/dsh/package.json`): `git+https://github.com/deepseek-ai/deepseek-harness.git`,
the CLI package living at monorepo path `apps/cli`; Cordis at `vendor/cordis`. Node engines:
`^24.22.3 || >=26.13.1`. The npm tarball is a **flattened monorepo**: each monorepo package
(`packages/…`, `apps/…`, `vendor/…`) becomes one `@deepseek-ai/<name>` package, versioned
`0.3.0-rc.2` for dsh packages, with Cordis-family packages on their own lines (cordis `~4.2.0`,
cosmokit `~1.10.1`, schemastery `~3.20.0`, cordis-plugin-loader/include `~1.2.0`, timer `~1.3.0`).

---

## 1. The one-sentence architecture

**dsh is not an agent with plugins; it is a plugin *tree* (Cordis) that happens to contain an agent.**
There is no hard-coded composition anywhere: the entire harness — LLM adapters, session store, tools,
skills, sandbox, UI, even the agent loop itself — is a list of *entries* (`{id, name, config, disabled?,
inject?}`) produced by stacking YAML **patch layers** over an empty root list, then mounted by the
Cordis Loader, which starts each plugin when its injected services become available. Change the patch
stack and you get a different product (web app, headless one-shot CLI, ACP server, minimal SDK) from
the same ~340 packages.

### 1.1 Layer cake

| Layer | What it is | Key files (local package) |
|---|---|---|
| **cosmokit** | Utility belt (deepEqual, Dict, interpolate…) | `R/cosmokit/src/` |
| **schemastery** | Schema/validation DSL (`z`-like), incl. **volatile** config values that update in place without remount | `R/schemastery/src/` |
| **cordis** | DI/plugin kernel: proxied `Context`, `Fiber` lifecycle, `Service`, event bus with dispatch modes, registry, effects/disposers | `R/cordis/src/{context,fiber,registry,service,events,reflect}.ts` |
| **cordis-plugin-loader** | Mounts an *entry tree* from config: imports each entry's module, applies it with its config, hot-updates/disposes on change | `R/cordis-plugin-loader/src/index.ts`, `…/src/config/{entry,group,tree,diff,isolate}.ts` |
| **cordis-plugin-include** | File-backed entry tree (YAML/JSON) + the **patch algebra** (`applyPatches`) + journal routing so runtime changes write back to the file *or* the patch layer that owns them | `R/cordis-plugin-include/src/{index,patch,journal}.ts` |
| **cordis-plugin-group / -timer** | Group entries (nested entry lists as one plugin); timers as a service | `R/cordis-plugin-group/`, `R/cordis-plugin-timer/` |
| **dsh-app-boot** | Profile discovery, bundle resolution, runtime module resolution, compatibility preflight, config-schema projection | `R/dsh-app-boot/src/{profile,index,profile-resolution/*,config-schema/*}.ts` |
| **dsh (apps/cli)** | The only launcher binary: arg grammar, profile boot, plugin management, config dumps | `R/dsh/src/{bin,args,profile-boot,plugin,dump-config*}.ts`, `R/dsh/README.md` |
| **dsh-base** | A *bundle* whose entire substance is one patch file inserting ~110 core rows | `R/dsh-base/cordis.patch.yml`, `R/dsh-base/src/index.ts` (explicitly "carries no runtime API") |
| **Mode bundles** | `dsh-web-app`, `dsh-headless`, `dsh-acp-app`, `dsh-sdk-app`, `dsh-sdk-minimal`, `dsh-cua-mcp` — each a patch file (or several, incl. agent presets) layered over base | `R/dsh-web-app/cordis.patch.yml` + `R/dsh-web-app/presets/*.patch.yml`; `R/dsh-headless/cordis.patch.yml`; `R/dsh-acp-app/cordis.patch.yml` |
| **Service-definition packages** | Pure contracts, no implementation: `dsh-agent`, `dsh-session`, `dsh-session-data`, `dsh-llm`, `dsh-tools`, `dsh-skill`, `dsh-subagent`, `dsh-fs`, `dsh-mcp-*` (defs), `dsh-compaction`, `dsh-sandbox`, `dsh-credentials`, `dsh-storage`, `dsh-system-prompt`, `dsh-typert-protocol`… | e.g. `R/dsh-session/src/index.ts` header: "This package provides no service: the Session Store plugin provides `ctx.sessions`" |
| **Implementation packages** | One concern each, named `<def>-<impl>`: `dsh-session-persistence-jsonl` / `-sqlite`, `dsh-llm-deepseek-api-key` / `-account` / `dsh-llm-pi-ai`, `dsh-subagent-spawn-in-process` / `-fork-in-process`, `dsh-fs-local` / `-sandbox` / `-exec-host`, `dsh-bash-local` / `-sandbox`, `dsh-skill-filesystem` / `-office`, `dsh-storage-json`, `dsh-tool-registry-native` / `-ptc` | passim |
| **Tool packages** | One model-facing tool (or family) per package: `dsh-tool-bash`, `-fs`, `-fs-search`, `-skill`, `-subagent`, `-subagent-control`, `-todo`, `-goal`, `-jobs`, `-schedule`, `-web`, `-ask-user`, `-present`, `-document`, `-str-replace-editor`, `-cordis`, `-workflow`, `-session-control`, `-session-query`, `-agent-team`, `-terminal`, `-exec-host`, `-ralph`, `-workspace-dependencies` | `R/dsh-tool-*/src/` |
| **Client packages** | ~90 `dsh-client-*` / `dsh-client-ui-*` packages: the browser half — each is simultaneously a Loader entry on the node host (which scans/serves it) and a module in the browser's own Cordis tree | `R/dsh-client-modules/`, `R/dsh-cordis-client-runner/`, `R/dsh-client-connection/` |
| **Typert** | Typed Remote RPC layer (`@Remote` methods on services) carrying host↔client traffic; services that are also Remotes extend `TypertRemoteService` | `R/dsh-typert-protocol/`, `R/dsh-typert-{loader,registry}/` |
| **Experimental / bundles-of-bundles** | `dsh-experimental-*` features ship as *optional bundles* (a patch file + icon + docs), off by default, installable per profile | `R/dsh-official-bundles/src/bundles.ts` (`OPTIONAL_BUNDLES`) |

### 1.2 The Service-Definition / implementation split (the load-bearing pattern)

Almost every capability is **two+ packages**: a definition package that declares the Cordis service
interface, its events, its config vocabulary and its error codes — and interchangeable implementation
packages that provide it. Peers, not dependencies: `dsh-app-boot/src/profile.ts` notes "Service
Definition packages (dsh-subprocess, dsh-compaction, …) are peers of their implementations, never
plain dependencies, yet out-of-tree plugins import them directly" — which is why runtime resolution
walks peerDependencies too. Consequences:

- Swap persistence (JSONL ↔ SQLite), execution (local ↔ sandbox ↔ SSH exec-host), LLM backend
  (native DeepSeek ↔ pi-ai), or tool execution (native registry ↔ PTC programmatic registry) by
  changing **one patch row's `name`**, nothing else.
- A definition can be mounted with **no** implementation: consumers use `ctx.get('…')` and degrade
  (e.g. agent-loop `resume()` throws a precise error only when actually called without a
  `sessionPersistence` backend — `R/dsh-agent-loop/src/index.ts`).

### 1.3 Cordis kernel essentials (`R/cordis/src/`)

- **`Context` is a Proxy** (`context.ts`, `reflect.ts`): property reads resolve services;
  `ctx.<name>` is declaration-merged by every package (`declare module '@deepseek-ai/cordis' {
  interface Context { llm: LlmRuntime } }`). Child contexts via `extend()` (prototype shadowing),
  `isolate(name, label)` (independent service scope — used so e.g. plan-mode and compaction get
  private service instances inside a preset group), and `intercept(name, config)` (metadata merged
  into a service for plugins mounted below).
- **`Fiber`** (`fiber.ts`): one plugin activation = one fiber, with states, an effect/disposer stack
  (`ctx.effect(...)` — every registration returns its own undo), config validation against the
  plugin's Schemastery `Config`, and update-in-place. Disposal is ordered and total: a service's
  registrations die with its fiber. Nearly every subsystem below is built from "register inside an
  effect, get teardown for free."
- **Events with dispatch modes** (`events.ts`): the same bus carries `emit` (fire-and-forget,
  failures contained), `parallel`, `serial`, and **`waterfall`** (middleware chain — the harness's
  main extension seam: `llm/stream`, `agent/pre-step`, `agent/request`, `agent/request-error`,
  `loader/patch-context`, `llm-pi-ai/request-headers` are all waterfalls any plugin can intercept).
- **Registry / Inject** (`registry.ts`): `ctx.plugin(fnOrClass, config)`; plugins declare
  `static inject = [...]`; activation is **service-availability driven** — a fiber stays pending
  until its injections exist, which is why patch-file row order "carries no load semantics"
  (`R/dsh-base/cordis.patch.yml` header comment).
- **Schemastery volatile values**: a config field marked `.volatile()` can be committed into a
  *running* fiber without remount; the Loader diffs old/new config (`config/diff.ts`,
  `equalExceptVolatile`) and dispatches `loader/volatile-update` with changed paths instead of
  restarting the plugin (`R/cordis-plugin-loader/src/config/entry.ts`, `Entry._commitVolatile`).
  Settings pages, MCP server lists and pi-ai provider profiles all ride this.

---

## 2. The Cordis patch / config system (the heart of dsh)

### 2.1 Vocabulary

- An **entry**: `{ id, name, config?, group?, disabled?, inject?, isolate?, intercept? }`
  (`R/cordis-plugin-loader/src/config/entry.ts`, `EntryOptions`). `name` is a module specifier
  (usually a package name, sometimes `package/subpath` like `@deepseek-ai/dsh-web-app/startup`,
  or the builtin `cordis:group`).
- A **patch**: either `{ insert: EntryOptions[] }` (append rows, optionally into a named group) or
  `{ id, name?, config?, disabled?, inject?, … }` targeting an existing row by id
  (`R/cordis-plugin-include/src/patch.ts`, `PatchOptions`, `applyPatches`).
- A **bundle**: an npm package whose `package.json` declares
  `"dsh": { "bundle": { "patch": "./cordis.patch.yml" } }` (string or ordered list of files)
  (`R/dsh-app-boot/src/profile.ts`, `bundlePatchFiles`).
- A **profile**: a directory `$DSH_HOME/profiles/<name>/` with a `package.json` carrying
  `dsh.profile.bundles: [...]` (ordered) plus the user's own `cordis.patch.yml`, and a generated
  `cordis.yml` root that is **always just `[]`** — "the whole composition is patch layers"
  (`R/dsh/src/profile-boot.ts`, `PROFILE_ROOT_CONFIG`).

### 2.2 Layer order (last write wins, per row, per key)

From `R/dsh/src/profile-boot.ts` (`composeProfile`, `readProfilePatches`) and
`R/dsh-app-boot/src/profile.ts` (`loadProfile`, `composeEntries`):

1. **Bundle layers** in the profile's `dsh.profile.bundles` order (e.g. `dsh-base`, then `dsh-web-app`;
   a bundle may contribute several patch files in declared order — web-app's own patch, then its
   `presets/*.patch.yml` files).
2. **The profile's own `cordis.patch.yml`** (hot-reloaded on long-lived surfaces; also the file the
   in-app config/plugin editors write back to).
3. **The home layer** `$DSH_HOME/cordis.patch.yml` — machine-local preferences that apply to *every*
   profile; it deliberately **outranks** the per-profile layer.
4. **`--patch <file>` overlays**, in argv order (one-off composition changes from the command line).
5. **Flag-derived patches** (e.g. the telemetry switch: a non-empty `DSH_TELEMETRY_DISABLED` patches
   the OTel row disabled — "config cannot disable a row", only the launcher layer can).

Composition is a single pure function: `applyEntryPatches([], layers.flat())`
(`composeEntries` in `profile.ts`), the *same* call boot makes — so `dsh --dump-config` shows
exactly what would mount, and `--dump-config-schema` projects the composed tree's plugin schemas.

### 2.3 Patch semantics (`R/cordis-plugin-include/src/patch.ts`, read in full)

- **Insert** appends cloned rows to the root list (or into a target group row's `config` list);
  inserting into a missing/non-group id warns and skips — never throws.
- **Override** replaces **each named key wholesale** on the target row. There is *no deep merge*:
  a patch that sets `config` replaces the row's entire config object. This is a stated design law,
  repeated in both big patch files: "A patch replaces the targeted row's whole `config` rather than
  merging into it, so a row whose value differs by mode does NOT live here [base]: it belongs to
  each mode bundle… each mode bundle restates its complete configuration"
  (`R/dsh-base/cordis.patch.yml` header; same text in `R/dsh-web-app/cordis.patch.yml`).
  A `name` in an override must match the target's name or the patch is skipped with a warning
  (typo armour). Setting a key to `null` deletes it (`Entry.merge`).
- **Disable** is just the `disabled` key — including `disabled: !!js "<expression>"` (below).
  Mode bundles prefer disabling base rows over deleting them: "a row absent from a surface overlay
  would silently reappear the day someone reorders the composition" (`R/dsh-web-app/cordis.patch.yml`,
  agent-plane section).
- **Ownership tracking**: `applyPatches` builds a `PatchIndex` recording, per entry and per key,
  which layer owns it (file / patch #n / embedded insert). That index powers (a) source locations
  for config-validation errors ("invalid config … at cordis.patch.yml:line:col" via
  `Entry.traceValidation`), and (b) **journal routing** (next point).
- **Write-back routing** (`routeJournal` in `patch.ts`, `Include.commit/_write` in `index.ts`):
  when something at runtime changes the tree (a plugin self-disposes, a settings form edits a row,
  the plugin manager disables a bundle), the change is journaled and routed **back to the layer
  that owns that key** — file-owned changes rewrite `cordis.yml`, patch-owned changes rewrite the
  owning patch entry in the profile's `cordis.patch.yml`. The root file is therefore regenerated
  empty at every boot so write-backs can't bake composed bundle rows into it (profile-boot.ts).
  Writes are atomic (temp file + rename with stale-content check and bounded retries).

### 2.4 `!!js` — expressions inside YAML

Patch/config YAML is YAML 1.2 core schema **plus a custom `!!js` tag**
(`R/cordis-plugin-include/src/index.ts`, `JsExpr`): a tagged scalar becomes `{__jsExpr}` and is
evaluated **lazily, per entry, against that entry's own injected context** at activation time
(`Entry.evaluate` → `interpolate` in the Loader). This is how one static file expresses:

- platform gates — `disabled: !!js process.platform === 'win32'` (bash vs pwsh rows in base);
- presence gates — `disabled: !!js "!ctx.get('profileContext')"` (rows that only make sense in a
  real profile boot: plugin-manager, settings, config-editor, HMR);
- environment/config derivation — sandbox mode from `DSH_PERMISSION_MODE`, workspace root from
  `process.cwd()`, paths from a provided `dshHomePath()` helper, ports/hosts from an injected
  startup service (`!!js ctx.webStartup.port ?? 3080` in web-app);
- cross-service config — headless rows read `ctx.headlessStartup.task` etc., with
  `inject: [headlessStartup]` on the row so the Loader waits for that service before evaluating.

Because expressions evaluate against injections, **row order doesn't matter but the inject graph
does** — the Loader's `internal/config` waterfall interpolates after validation of the raw shape,
and group entries preserve their children's expressions unevaluated until each child mounts.

### 2.5 Live reload

- `dsh-hmr` watches the profile patch file (profile config reloads by default; module roots are
  opt-in, `root: []` in base) and re-applies the tree through the same Include machinery: the file
  tree diffs, changed entries `update()` (volatile-only changes commit in place; other changes
  remount just that fiber), new entries mount, removed ones dispose. Editing `cordis.patch.yml`
  in a running web profile reconfigures the live harness.
- Plugin **code** HMR works the same way at module level (`Entry.moduleNamespace` is replaced after
  a successful reload; self-dispose persists `disabled: true` back through the journal).

### 2.6 Profiles that ship (`R/dsh-official-bundles/src/bundles.ts`)

`PROFILE_TEMPLATES`: `acp` = base+acp-app · `web` = base+web-app · `headless` = base+headless ·
`sdk` = base+sdk-app · `sdk-preset` = +sdk-preset · `sdk-minimal` = sdk-minimal alone (no base) ·
`cua-mcp` = cua-mcp alone. Custom profiles default to `[dsh-base]`. Plus three catalogues:
`OPTIONAL_BUNDLES` (19 experimental/feature bundles offered off in the plugin manager),
`ON_DEMAND_BUNDLES` (`dsh-subagent-claude-code`, `dsh-subagent-codex` — external CLI agents as
subagent providers), and `CONNECTOR_BUNDLES` (Feishu, WeCom, DingTalk, Tencent Meeting/Docs,
Notion, Linear — installed separately, not shipped). Retired bundles are auto-removed from stored
profiles; exact old installation-owned tuples are auto-normalized to current templates
(`loadProfile`/`normalizeShippedProfile` in `profile.ts`). Bundle resolution is **two-anchor**:
installation first, then the profile dir — so in-box bundles always come from the running
installation, while out-of-tree plugins install into the profile with pnpm
(`dsh plugin --profile <name> <pnpm args…>` forwards to pnpm under a profile write lock).

**Compatibility gate:** bundles/plugins declare `engines.dsh`/peer ranges; boot enforces them
against the running version, with explicit per-version exemptions a user must acknowledge
(`R/dsh-app-boot/src/{plugin-compatibility,profile-compatibility,compatibility-preflight}.ts`).

---

## 3. Boot sequence (`R/dsh/src/bin.ts`, `args.ts`, `profile-boot.ts`)

1. `runCli()` parses only launcher flags (`parseDshArgs`); **everything after the first unrecognized
   token is the app's arguments**, handed to the tree as an immutable `ctx.cmdlineArgs` snapshot
   (`dsh-cmdline`) — apps parse their own flags from it (that's how `dsh --profile web --port 8080`
   and `dsh --profile headless "<task>"` work with one binary).
2. Layered env is loaded (`loadLayeredEnv`: managed credentials file, environment, project `.env`,
   user `.env`) and the proxy is installed from that snapshot *before any plugin mounts*
   (`dsh-http-proxy`) — Node's fetch would otherwise ignore proxy env.
3. `prepareProfile` loads the profile, reports skipped bundles, and rewrites `cordis.yml` to `[]`.
4. `createRuntimeResolution` BFS-walks the installation's + bundles' dependency graphs (deps +
   peers + optional) into an immutable package table; `PluginPackages` installs it as the module
   resolution layer so every plugin shares **one** Cordis instance and profile-local plugins
   resolve installation packages (and vice versa) without duplicate copies.
5. `boot()` mounts the Include tree over the root config with all patch layers; the host provides
   `profileContext` (name, dir, patchPath, installAnchor, startedBundles, cwd, home, overlays) and
   the launch-environment snapshot before any entry mounts.
6. Fail-loud + bounded shutdown are installed up front: SIGTERM → exit 0, SIGINT → 130, root fiber
   disposal drains everything; startup failures produce a diagnostics report
   (`startup-diagnostics.ts`) rather than a bare stack.

Modes: `profile` (boot), `plugin` (pnpm forwarding), `dump-config`, `dump-config-schema`, `exit`
(--help/--version). The Desktop app reuses the same `runProfile` via the `./profile-boot` export
with its own installation anchor.

---

## 4. Provider routing — the LLM layer

### 4.1 The registry (`R/dsh-llm/src/index.ts`, read in full)

`ctx.llm` (`LlmRuntime`, a Typert remote service) is a **route registry**, not a client:

- `registerAdapter(providers: string[], adapter: LlmAdapter)` — one adapter instance claims one or
  more **provider route names** (strings like `deepseek-official`). All-or-nothing validation,
  duplicate routes throw `DUPLICATE_ADAPTER`, disposal is effect-scoped. The returned handle has
  **`.replace(providers)`**: an atomic, pre-validated swap of the route set with no observable gap
  — the mechanism that lets settings changes re-route live.
- `LlmAdapter` (abstract) has exactly one required method, `stream(options) → AsyncIterable<StreamChunk>`,
  plus overridable `providerInfo`, `listModels` (advisory catalog — **core routing accepts unlisted
  model ids**; only catalog-driven UIs restrict), `resolveModel` (exact metadata: context window,
  default maxTokens, reasoning efforts + default, input modalities, system-prompt/tool update modes),
  `prepareCall` (bind metadata + dispatch to one adapter *generation*), `providerRetryPolicy`,
  and image pricing/target hooks.
- `prepareCall(config, signal, configure?)` is the serious path: it captures the registration,
  resolves exact model info, validates reasoning effort (**unsupported explicit effort rejects
  before any I/O — no clamping/aliasing**), materializes adapter defaults and records *which*
  fields were adapter-defaulted (`adapterDefaults`), deep-freezes the config, and returns a
  **single-use** `PreparedLlmCall` whose `stream()` re-checks the request still matches the
  prepared config (`INVALID_PREPARED_CALL` otherwise). The agent loop logs the request header from
  the prepared call, so what was logged is provably what was dispatched, even across HMR.
- Dispatch (`adapterStream`) normalizes everything at the boundary: adapter failures become one
  terminal failure chunk with a shared error taxonomy (`LlmError` codes: `NO_ADAPTER`, `AUTH`,
  `RATE_LIMIT`, `INVALID_CREDENTIAL`, `IMAGE_OFFLOAD_REQUIRED`, …); **files are never sent
  natively** (projected to handle text), images are projected out for text-only models, tool-list
  changes are projected per the route's declared `toolUpdate` mode, and **replay state is stripped
  from assistant messages whose originating adapter isn't the current one** (`forAdapter`) — so a
  mid-session provider switch never leaks DeepSeek reasoning replay blobs to another vendor.
- The whole call is interceptable: `'llm/stream'` is a **waterfall event** — retry (`dsh-llm-retry`),
  replay recording, and routing middleware are just listeners that call `next()` or short-circuit.
- A parallel **configurable-provider directory** (`registerConfigurableProviders`) lists routes an
  adapter *could* serve (with settings namespace + path), so the Models page can offer providers
  that aren't live yet; `registerModelDiscovery` lets a plugin interrogate a *draft* endpoint
  (endpoint + one-shot credential) for its model list before anything is stored.

### 4.2 The two adapter families

**(a) Native DeepSeek** (`R/dsh-llm-deepseek/src/`, 29 files): a direct-fetch adapter for DeepSeek's
Messages-style API — own SSE parser (`sse.ts`), wire translation (`translate.ts`, `serialize.ts`),
reasoning **replay** state (`replay.ts`), a Files API client + content-addressed upload index
(`files-api.ts`, `file-store.ts`, `upload-index.ts`), image token accounting and per-request image
targets (`image-tokens.ts`, `request-pricing.ts`), and a **live model listing** fetched from the
endpoint with a cache (`listing*.ts`, `listed-catalog.ts` — a listed model can be *refused* if the
listing's client requirements aren't met). It is mounted as **two separate provider routes** from
two thin host packages: `dsh-llm-deepseek-api-key` (route backed by an API key) and
`dsh-llm-deepseek-account` (route backed by the DeepSeek account sign-in) — same adapter code,
different credential source, both resolved **per request** through `dsh-deepseek-auth` /
`dsh-authorization` + `dsh-credentials-local` (managed `$DSH_HOME/.credentials.yaml` → env →
`.env` files; the managed file "is never materialized into the process environment",
base patch comments). `dsh-deepseek-llm-api-extensions` adds DeepSeek-specific request extensions
on top. Base-patch default selection: `provider: deepseek-official, model: deepseek-flash`
(`dsh-agent-default-model` row).

**(b) pi-ai twin** (`R/dsh-llm-pi-ai/src/`, read in full at `index.ts`): one generic adapter over
the pi-ai library's provider catalog. A route naming a pi-ai provider inherits its endpoint,
protocol and catalog; a route pi-ai doesn't know is **declared outright** in config (displayName,
`api:` protocol — e.g. `openai-completions`, baseURL, per-model context/maxTokens, a
`reasoningEfforts` map from selectable level → wire spelling, even a `compat.thinkingFormat`
dialect override). Profiles can come from (i) the plugin's `providers` dict in its row config,
(ii) the `llm-pi-ai:` **user settings section** (what the web Models page writes), or (iii) separate
`@deepseek-ai/dsh-llm-pi-ai/provider` **rows** added by later patch layers — last declaration of a
route wins, dict positioned at the plugin's own row. Per-request facts (key via `apiKeyEnv`,
endpoint, knobs) resolve fresh for every request; only route-set/retry-policy/displayName changes
trigger the atomic re-registration. Credential discipline is explicit: if a profile names
`apiKeyEnv` and it resolves empty, the call **fails loud** rather than letting pi-ai fall back to
an ambient key for a different tenant. It also registers pi-ai's OAuth **login flows** (when an
authorization service is present) and model discovery for its whole settings namespace.
In base it is mounted **dormant**: zero routes, zero picker entries, until a settings section
supplies profiles (base patch comment, `llm-pi-ai` row).

### 4.3 Who chooses the model

Selection is **data in the session log**, not loop state: `model/selection` events fold through the
session-projection registry into `lastUsed` / `next` (`R/dsh-agent/src/{types,model-selection}.ts`,
`R/dsh-agent-loop` registers `modelSelectionProjectionDefinition`). `AgentModel.current()` reads
the projection; `agent.model.select()` before step preparation is the only legal way to change
route mid-agent — the loop *throws* if an `agent/request` waterfall tries to change provider/model/
effort after preparation fixed them (`R/dsh-agent-loop/src/agent.ts`, `prepareRequest`). The
transport-independent default lives in the `agent-default-model` row; settings may override it;
consumers read it at agent-creation time.

---

## 5. MCP wiring

MCP is **not in dsh-base**. Base mounts only `dsh-mcp-resources` (MCP *resources* surfaced as
harness resources). The client fleet is a mode-layer choice:

- **`dsh-mcp-client`** (`R/dsh-mcp-client/src/`, 20 files) — one plugin instance = one server.
  Transports: `stdio` (command/args/env/cwd, env scrubbed) and `streamable-http` (url/headers,
  optional OAuth). On activation it connects, syncs tools, and registers them on `ctx.tools` under
  **`mcp__<serverName>__<rawName>`** (`serverName` must match `[A-Za-z0-9_-]{1,32}`, unique per
  registration scope — agent-scoped servers may reuse a name in another agent). Config includes
  per-call/startup/close timeouts, a reconnect policy (validated fail-loud at load), server
  instructions capture (byte-capped, attributed), credential **template expansion**
  (`${credential:…}` resolved at runtime, redacted from diagnostics), and
  `toolLoading: 'eager' | 'on-demand'` — on-demand servers don't register tools; their catalog
  (name + ≤160-char summary) goes into the prompt for the agent to load explicitly.
  Disposal disconnects, unregisters the generation's tools, and releases the name; incomplete
  cleanup is a hard error ("restart the Host"), never silently leaked.
- **`dsh-mcp-manager`** (`R/dsh-mcp-manager/src/index.ts`, read in full) — the fleet service
  (`ctx.mcpManager`, Typert-remote). Mounted by the **web bundle** (`mcp-manager` row,
  `inject: [credentials]`) and by connector/UI layers. Two entry sources reconcile continuously:
  (1) its own volatile `Config.servers` dict (what Settings edits, with profile inheritance and
  revision checks), and (2) `register(name, entry)` — any plugin contributes a server for its own
  lifetime (a dedicated `@deepseek-ai/dsh-mcp-manager/server` row package exists so a patch file
  can declare one). Every change reconciles: new → mount, removed/disabled → unmount, changed →
  rebuild, all serialized on one operation tail; statuses (`connecting/failed/disabled/…` with
  attempt counts and retained cleanup failures) stream to surfaces via `@Remote watch()`, plus
  `restart`, `probe` (connect + list tools + close *without* touching the live instance — how a
  UI tests a disabled entry), and full OAuth lifecycle (`startAuthorization`, `cancelAuthorization`,
  `signOut` with grant deletion through the credentials service). Entry validation is aggressive
  and early: cross-transport field contamination (e.g. `url` on a stdio entry), duplicate OAuth
  credential keys, OAuth on stdio — all rejected where written, not at connect time.
  `dsh-mcp-account` adds connector-account UI state on top; `dsh-cua-mcp` shows the pattern from
  the other side — a bundle whose patch exposes an in-harness capability *as* an MCP server for
  external clients.
- Because MCP tools land in the ordinary `ctx.tools` registry, they inherit everything in §8
  (scoping, step capture, presentation, timeouts) with no special-casing in the agent loop.

---

## 6. Sessions and steering

### 6.1 The session is an append-only event log; everything else is a fold

`R/dsh-session/src/` is definitions only: the event vocabulary (`SessionEventMap`, declaration-merged
by plugins — core types include `turn/start|end`, `step/start|end`, `user/message`,
`assistant/message`, `assistant/attempt`, `system/message`, `developer/message`, `tool/result`,
`request/header`, `request/context`, `agent/inbox/spliced`, `model/selection`, compaction and
plugin-owned types), the `Session`/`SessionStore` interfaces, surface derivation, fork seeds, and
log validation/repair (`checkSessionLog`, `ToolCallRecovery`, `interruptedTurnClosers`).

- **Surface derivation** (`surface.ts`): the model-visible conversation is a *derived fold* over
  the log — events carry surface ops (`append`, replacements/folds from compaction), and
  `session.deriveMessages()` reconstructs the exact request messages. The agent loop's invariant,
  stated in `R/dsh-llm`'s `llm/stream` docs: a loop-built request "is a pure function of the
  session log (the reconstructability Agent Note)" and arrives **deep-frozen** — middleware may
  read it, never rewrite it.
- **Projections** (`dsh-session-projection` + per-feature definitions): registered folds over the
  log producing live state — inbox, model selection, token meter, session stats, turn outline,
  projection cache persisted write-behind (`writeEveryEvents: 200, writeIntervalMs: 5000` in base).
  Any plugin can register a projection; UIs and the loop read the same folds.
- **Persistence**: `dsh-session-data` (service def) + `dsh-session-data-persisted`; backends
  `dsh-session-persistence-jsonl` (base default, root `$DSH_HOME/sessions`) and
  `dsh-session-persistence-sqlite` (in the CLI package's dependency set). Format migrations are
  separate tiny packages (`dsh-session-format-v0-to-v1` … `v3-to-v4`) chained by
  `dsh-session-format-catalog`. Images/attachments live **outside** the log in
  `dsh-attachment-local`, content-addressed; messages keep references resolved at request time.
  Full-text search is a separate opt-in SQLite index (`dsh-session-query-sqlite`, base default
  `openAt: never`, `:memory:`) — exact reads/titles/lineage work without it.
- **Checkpoints & repair**: `dsh-session-checkpoint-policy` forces durability checkpoints before
  each model request and top-level dispatch. On resume, SessionData open "closes an interrupted
  final turn" and stores the closers; `ToolCallRecovery` synthesizes results for tool calls whose
  execution was interrupted (`TOOL_NOT_STARTED` vs `TOOL_OUTCOME_UNKNOWN` are distinguished —
  the loop also does this live when a step throws mid-batch).
- **Forking**: `buildForkSeed` creates a child session inheriting a log prefix; a fork inherits
  the parent's inbox *queue* but never an unclaimed claim (inbox projection, `session/end-seed`).

### 6.2 The agent loop (`R/dsh-agent-loop/src/{index,agent,inbox}.ts`, read in full)

`dsh-agent` is the contract (factory `ctx.agents`, `Agent` handle, event vocabulary);
`dsh-agent-loop` is the one implementation: `ReactLoopAgent`. Structure:

- **Factory** (`index.ts`): `createAgent` / `resume` / `createFromData` under a factory-ownership
  regime — caller abort, owner-fiber disposal and factory teardown are fused into one abort;
  creation takes **write ownership of the session id first** (concurrent resume of the same id is
  excluded), runs an optional `setup(ctx, agent)` hook whose returned commit is applied
  transactionally, publishes into `ctx.sessions` + `ctx.agents`, and tears down in exact reverse
  (cancel → scope dispose → data close/drain → registry detach) collecting failures into
  `AggregateError`s rather than swallowing them. Agents are created **through the registry by
  entry points** — the loop's old `agents:` config is deprecated/ignored.
- **Driver phases**: `idle | maintenance | running{turn, step}`. `runMaintenance()` lets host code
  do log work (creation, compaction, resume fixups) inside the same phase discipline.
- **Turn/step loop** (`agent.ts`): a turn claims input, then steps until done. Each step:
  1. **claim** inbox input for the step (§6.3);
  2. capture the tool surface (`ToolStep.capture(ctx.tools, agent)` — the step executes *only*
     the tool generation it declared, so mid-step registry changes can't leak in);
  3. assemble the system prompt (`ctx.systemPrompt.assemble` with provider/model/toolStep context);
  4. run the **`agent/pre-step` waterfall** — plugins may enter, rewrite the claimed messages, or
     `reject` (turn ends `blocked`); the default decision appends the runtime-context projection;
  5. log `step/start`, system updates, and claimed user messages (runtime-context admitted once);
  6. `prepareRequest`: seed config from the logged request header (adapter-defaulted fields are
     *removed* from the proposal so they re-resolve), run the **`agent/request` waterfall**, then
     `llm.prepareCall` (§4.1) and log `request/header` whenever the canonical header changes —
     including explicit `tool-addition`/`tool-removal` developer messages so history explains
     catalog changes to the model;
  7. stream via the prepared call, folding chunks through `AssistantStreamAttempt` (live frames
     emitted as `agent/assistant-stream`); on interruption, partial content is settled into the
     log as an interrupted `assistant/message` or an `assistant/attempt` record — never lost,
     never half-written;
  8. on a terminal error chunk, the **`agent/request-error` waterfall** decides: `retry` loops the
     step (used by retry policy and by image-offload compaction, which replaces oldest images
     with placeholders and retries), anything else raises `LlmError` from the failure;
  9. execute tool calls through `ctx.tools.execute` with the loop's `maxParallelToolCalls`
     (a **volatile** config — changeable live from settings), append results, splice any
     tool-produced additional contexts into `next-step`; a step with no tool calls completes
     the turn; sticky `max-tokens` turn outcome is preserved across later steps.
- **Hooks are the steering API for plugins**: `agent/pre-step`, `agent/request`,
  `agent/request-error`, `agent/turn-stopping` (serial — fired when a turn would stop but
  `next-step` input exists), `agent/status`, `agent/error`, `agent/inbox/{inserted,claimed,discarded}`,
  `agent/assistant-stream`. Plan mode, goal mode, compaction, repeat-tool reminders
  (thresholds [3,5,8] with exclusion/restart lists, base patch) are all just plugins on these seams.

### 6.3 Steering = the durable inbox (the part to steal first)

There is no "interrupt the HTTP request" steering. Steering is **queue surgery on a durable,
log-backed inbox** (`R/dsh-agent-loop/src/inbox.ts`, `R/dsh-agent/src/types.ts`):

- Two queues, both folds of `agent/inbox/spliced` events in the session log:
  **`next-turn`** and **`next-step`**. Every mutation is a normalized splice event
  (`{target, start, removedCount?, inserted, outcome?}`) appended to the log *before* it takes
  effect — so pending input survives crashes, is inspectable, and replays identically on resume.
- The `Agent` handle exposes exactly three verbs (`R/dsh-agent-loop/src/agent.ts`):
  - **`followup(msg)`** → splice into `next-turn`, wake the driver. Runs after the current turn.
  - **`steer(msg)`** → splice into `next-step`, wake. Claimed at the **next step boundary** of the
    running turn — the model sees it as the next step's input, mid-task, without aborting the
    in-flight step.
  - **`inject(msg)`** → splice into `next-step`, **no wake** (silent context for whenever the
    next step happens).
- Claiming: a step first drains all of `next-step`, plus **one** `next-turn` message if the step
  opens a turn. Claims are tracked in the projection (`claim.pending`); if the turn ends before
  `step/start`, claims return to the head of `next-turn`; if the turn ends *interrupted*, they
  park in `claim.interrupted` and are restored by the next agent instance on the session
  (`restoreInterrupted()` at creation). `cancel(cause)` clears the queues (splices with
  `outcome: 'canceled'`) and aborts the phase signal with a closed cause union
  (`user | parent | disposed | hook{reason}`) that is copied into `turn/end` — cancellation is
  itself durable data. A wake arriving after abort is reclassified to `next-turn` so it can't be
  swallowed by a dying turn.
- The same splice API (`append/prepend/replace/remove/splice`, id-addressed) is what UIs use to
  let a human edit queued messages before they're claimed.

### 6.4 Subagents, teams, workflows

- `dsh-subagent` (def) + providers: **`spawn`** (`dsh-subagent-spawn-in-process` — fresh session,
  own model selection allowed) and **`fork`** (`dsh-subagent-fork-in-process` — inherits the
  parent's log prefix; its tool row *omits model-selection arguments deliberately* "for KV Cache
  reuse" — parent and child share the prompt prefix). Out-of-process providers exist for external
  CLIs (`dsh-subagent-claude-code`, `dsh-subagent-codex`, on-demand bundles). One global
  `send_message` follow-up tool (from `dsh-tool-subagent-control`) continues background children;
  `list_agents` reads the subagent catalog folded through the session-projection registry.
- `dsh-agent-team` + `dsh-tool-agent-team`: a shared task board (base config `maxTasks: 256`) with
  `team_task_*` tools — multi-agent coordination as data, distinct from spawn/fork delegation.
- **Workflows/PTC**: `dsh-workflow` + `dsh-ptc-runtime-node` + `dsh-workflow-ptc` +
  `dsh-tool-registry-ptc` — a second tool registry whose "tools" are programs: the model writes
  code that calls tools inside a Node PTC runtime instead of emitting one call per round-trip.
  It mounts beside the native registry (base has it disabled by default; presets enable it),
  which is the cleanest possible A/B seam.
- **Goals & schedule**: `dsh-goal` + `dsh-goal-round-driver` (persisted same-session goals that
  re-drive rounds), `dsh-schedule` (durable tasks delivered as follow-ups to a target session —
  i.e. scheduling is implemented *on top of* the inbox).

---

## 7. Skills loading

Three packages, same def/impl split (`R/dsh-skill/src/index.ts`, `R/dsh-skill-filesystem/src/{index,discover}.ts`, all read in full):

- **`ctx.skills` (def + registry)**: providers register candidates
  `{name, description, whenToUse?, invocation{modelInvocable, userInvocable}, source, provider, rank, locator, resourceBase?, metadata?}`.
  Names are strict kebab-case (`/^[a-z0-9]+(?:-[a-z0-9]+)*$/`). The registry is **layered by scope**
  (the tools-registry shape): a global layer plus per-agent-scope layers; a read merges global →
  scope chain, **nearest layer wins a duplicate name outright; rank decides only within a layer**
  (lower rank wins, then registration order). `list()` returns invocation-neutral summaries
  (consumers apply model/user policy at their boundary); `get(name)` loads the full body **on
  demand** from the winning provider via its opaque locator. Catalogs are cached per
  (cwd, scope-chain, revision) with bounded size; any registration/disposal bumps the revision
  and emits `skills/change`. Runtime skills can also be registered in code (`ctx.skills.register`,
  rank 250) — that's how app plugins inject virtual skills.
- **Filesystem provider**: discovers from roots in strict rank order —
  project `.dsh/skills` (100) and `.agents/skills` (200) found by walking up to the `.git` root,
  custom dirs (300), `$DSH_HOME/skills` (400, `.system` child skipped), `~/.agents/skills` (500),
  bundled (600). Two file shapes: flat `*.md` and directory bundles with `SKILL.md`. Frontmatter
  (YAML) requires `name` + `description`; optional `whenToUse`, `metadata`, and invocation flags
  in canonical spelling only (`disable-model-invocation`, `user-invocable` — legacy spellings are
  *rejected* with a rename hint). Bad files are warned-and-skipped, never fatal; a failed root
  marks the observation *incomplete* (not cached) rather than empty. Discovery is one self-contained
  function (`scanSkillRoots`) that also runs **inside remote execution hosts** via
  `ctx.execHosts.define()` — the same code scans a remote machine's project. Roots are watched
  (chokidar, stability-gated, ≤128 projects) and first-party file-tool mutations invalidate the
  catalog immediately. Bodies load through `ctx.fs`, so sandboxed/remote filesystems just work.
- **Consumption**: `dsh-tool-skill` gives the model the catalog + a load tool; the loaded body is
  rendered in one canonical `<skill_content>` wrapper (name attribute, `<skill_resources>` with
  the resource base — directory path / URL / opaque — then `<skill_instructions>`) shared verbatim
  by the tool result and by user-explicit invocation, where the body enters as an injected
  user message whose source is typed `skill-invocation` (`R/dsh-skill` declares it into the
  message-source map, so transcripts render it from metadata, not by re-parsing text).
  `dsh-upstream-skills` lets CLI-app plugins register an entry skill + pinned upstream files
  (downloaded lazily); `dsh-skill-office` / `dsh-skill-badge` are packaged skill bundles;
  agent presets carry their own `skills/` dir wired in as a custom root (see §8).

---

## 8. Tools, presets, and the host/agent plane split

- **Tools registry** (`R/dsh-tools/src/`): service-def package; tools register into scoped layers
  like skills. Execution goes through a pipeline (`pipeline.ts`, `step.ts`, `batch.ts`):
  `ToolStep.capture` freezes the catalog generation for a step; the batch executor enforces
  parallel-safety and `maxParallelToolCalls`, collects `additionalContexts`, and supports a
  `concluded` short-circuit. Presentation is separate (`dsh-agent-tool-presentation`,
  `dsh-client-ui-tool`) — the model-facing definition and the human-facing rendering are different
  packages. Timeout policy, spill (oversized results to disk, base `maxInlineTokens: 12500`),
  and tool-result pruning are cross-cutting plugins, not tool code.
- **Agent presets** (`R/dsh-agent-preset{,-registry}`, `R/dsh-web-app/presets/*.patch.yml`):
  a preset is a *named, declarative entry list* (`{id, name, description, order, plugins: [...]}`)
  registered as data. The web bundle **disables all agent-plane rows in the host tree** (tools,
  skill tool, subagent tools, workflow, plan-mode, compaction, todo, web…) and each *session*
  mounts its chosen preset in its own isolated realm instead; host-plane services that preset
  rows need to *read* (jobs registry, skills registry, token meter, goal/schedule services) stay
  global — the web patch comments codify the rule: "a Service a row outside its realm READS
  belongs to the plane both can see." Shipped presets: `standard` (default), `chat`, `cordis`,
  `ptc`, `minimal` — same host, five different agents, purely by entry list. Preset groups use
  `isolate:` (e.g. plan-mode and compaction get private service scopes inside the preset).
  Web-editor edits to a preset write back as patch overrides of the preset row's `config.plugins`
  by id — the patch system all the way down.
- **System prompt** (`dsh-system-prompt` + contributors): assembled from sections owned by
  plugins (persona prefix with `{{model}}`/`{{provider}}` variables resolved from the live model
  selection, plan-mode section, agent instructions from `AGENTS.md`-style files —
  `dsh-agent-instructions`, `maxBytes: 65536` — time context, working-directory context, harness
  dev context). Prompt changes between steps are logged as `system/message` *updates* through the
  surface, so history stays reconstructable; models whose adapter declares
  `systemPromptUpdate: 'in-history'` receive them as history, others as a fresh system block.
- **Permissions/sandbox**: `dsh-sandbox-policy` modes `read-only | workspace-write |
  danger-full-access` (env `DSH_PERMISSION_MODE`, default workspace-write) composed with
  `dsh-user-approval` policy (`ask`, or `never` under danger-full-access) via
  `dsh-permission-presets`; bash/pwsh run under `dsh-bash-sandbox`/`dsh-pwsh-sandbox` (bwrap on
  Linux via `dsh-util-bwrap`), the fs tool under `dsh-fs-sandbox`. Every shipped CLI mode starts
  from the same file-effect boundary (base patch).

## 9. Transports and other surfaces

- **Typert Remote**: services double as RPC endpoints (`@Remote`, streaming remotes like
  `watch()`); the web gateway (`dsh-api-gateway`, `dsh-client-connection`) carries them to the
  browser's own Cordis tree with per-method access control for non-owner peers
  (`dsh-api-remote-access`). Controllers are separate thin packages per domain
  (`dsh-api-{session,job,settings,terminal,workspace}-controller`, `dsh-api-workspace-files`).
- **ACP**: `dsh-acp` + `dsh-acp-app` expose the same agent core over the Agent Client Protocol —
  a profile, not a fork.
- **Headless**: `R/dsh-headless/cordis.patch.yml` is the minimal demonstration of the whole
  thesis — over base it changes the persona, enables the preset registry, disables HMR and the
  interactive credential store, restates sandbox-policy with startup-service injections, and
  inserts two rows (startup + runner). One-shot agent execution with durable results, ~40 lines
  of YAML.

## 10. Honest limits / risks for us

- **Scale of machinery**: the patch/loader/include stack (ownership index, journal routing,
  volatile diffing, two-anchor module resolution) is a *lot* of infrastructure to keep a YAML
  tree hot-editable. It pays off only because dsh ships many surfaces from one tree. A design
  harness with one surface should steal the *semantics* (layered patches, whole-config replace,
  per-key ownership) before the full write-back machinery.
- **Whole-config replace** is disciplined but verbose: every mode bundle restates every key it
  owns (the web patch is ~600 lines, much of it restatement). Expect patch files to grow
  linearly with surfaces.
- **`!!js` is code execution in config by design** — fine for a local harness, a hard boundary
  if patch files ever become untrusted input (the schema-dump docs already warn about importing
  untrusted plugins).
- **DeepSeek-centrism**: the native adapter, account route, web search/fetch providers and
  telemetry are DeepSeek-shaped; the pi-ai twin is the escape hatch and is visibly the second
  citizen (dormant by default, settings-driven).
- Everything is **event/waterfall-mediated**, so behaviour is emergent across plugins; the
  codebase compensates with extremely disciplined doc comments (nearly every file above carries
  a contract-grade header — the comments *are* the spec, and several design laws exist only there).

---

## Steal this

Concrete transfers into Director's design harness, in rough order of leverage:

1. **Patch-layer composition as the product definition.** Define the design harness as an empty
   root + ordered patch layers (engine bundles → mode bundle → project layer → user layer →
   CLI overlays), applied by one pure `applyPatches` function shared by boot and by a
   `--dump-config` inspector. Semantics worth copying exactly: id-targeted rows, insert-into-group,
   **whole-key replace (no deep merge)**, name-match typo armour, warn-and-skip on missing targets,
   and per-key ownership tracking so runtime edits write back to the layer that owns them.
   (Source: `R/cordis-plugin-include/src/patch.ts`, `R/dsh-app-boot/src/profile.ts`.)
2. **Steering as a durable two-queue inbox.** `followup → next-turn`, `steer → next-step`,
   `inject → next-step (no wake)`, every mutation a splice event in the session log, claims that
   return-to-queue on abort and park as `interrupted` across restarts. This is a complete,
   crash-safe steering design for design agents (e.g. "steer" a rendering fleet mid-run without
   killing the in-flight step) in two files: `R/dsh-agent-loop/src/{agent,inbox}.ts`.
3. **Service-Definition / implementation package split.** For every design-harness capability
   (renderer, reference store, critique, export), publish a contract package (service interface +
   events + errors) and swap implementations by patch row. Director already half-does this with
   its MCP composition; dsh shows it working at 340-package scale, peers-included.
4. **Prepared-call generation binding for model routing.** Capture adapter + resolved model
   metadata + validated config in a single-use frozen `PreparedCall`; log the header from it;
   refuse dispatch if the request drifted. Eliminates a whole class of "logged one model, ran
   another" bugs when routes change live. (`R/dsh-llm/src/index.ts`.)
5. **Route registry with atomic `replace()` + a dormant configurable-provider directory.**
   Providers register route *names*; settings/profile changes swap the set atomically with
   pre-validation (a conflicting candidate leaves the old routes serving). The directory of
   *possible* providers (with settings namespace/path) is what makes a Models UI possible
   before any route is live. Steal both halves.
6. **Replay-state hygiene on provider switch**: strip another adapter's replay blobs from history
   at the dispatch boundary (`forAdapter`). Any multi-model design harness that reuses one
   session across Claude/GPT/DeepSeek needs exactly this.
7. **Fork-for-cache subagents**: two delegation flavours — `spawn` (fresh, model-selectable) and
   `fork` (inherits log prefix, model args *removed* to preserve KV/prompt-cache reuse). For
   fleets of design legs sharing a big canon prefix, fork semantics are the cheap-multiplication
   trick. (`R/dsh-base/cordis.patch.yml` subagent rows; `R/dsh-subagent-*/`.)
8. **Agent presets as data.** A preset = a named entry list registered as data and mounted per
   session in an isolated scope; host plane keeps only services that cross realms. Director's
   pipeline stages (Canon → Reference → Sketch → Direction → Build → Motion → Critique → Ship)
   map 1:1 onto presets: same host, different tool/prompt/skill rows per stage, switchable per
   session, editable from a UI that writes patch overrides. (`R/dsh-web-app/presets/standard.patch.yml`.)
9. **Skills: layered registry + rank-ordered filesystem roots + on-demand body loading.**
   Copy the precedence model (project `.dsh/skills` 100 / `.agents/skills` 200 / custom 300 /
   user 400–500 / bundled 600; nearest scope layer beats rank), the strict frontmatter contract,
   warn-and-skip discovery with incomplete-observation semantics, and the single canonical
   `<skill_content>` render shared by tool-load and explicit invocation. The self-contained
   `scanSkillRoots` that also runs inside remote hosts is a bonus for desktop-side scanning.
   (`R/dsh-skill/src/index.ts`, `R/dsh-skill-filesystem/src/`.)
10. **MCP fleet manager pattern**: one manager service reconciling *configured* (volatile settings)
    + *plugin-registered* entries, serialized lifecycle ops, retained cleanup failures,
    probe-without-mount for testing disabled entries, and `mcp__<server>__<tool>` namespacing
    with eager/on-demand tool loading. Directly applicable to Director's six-server creative-MCP
    composition — especially probe and on-demand loading for heavy servers.
    (`R/dsh-mcp-manager/src/index.ts`, `R/dsh-mcp-client/src/index.ts`.)
11. **Session log as the only state; projections for everything else.** Turn/step/request/inbox/
    model-selection events in one append-only log; inbox, model selection, token meter, stats as
    registered folds; derived messages as a pure function of the log, deep-frozen before dispatch.
    If the design harness adopts this, replay, audit ("why did the agent see *this* brief?"),
    and resume all become the same code path. (`R/dsh-session/src/`, `R/dsh-session-projection/`.)
12. **Compaction as composable plugins, incl. failure-driven compaction**: basic summarizer,
    tool-result pruner (threshold/head/tail chars), and image-offload that triggers from a typed
    provider error (`IMAGE_OFFLOAD_REQUIRED` → replace oldest images → `agent/request-error`
    waterfall returns `retry`). Design work is image-heavy; this exact loop is the fix for
    image-budget blowups. (Base patch rows; `R/dsh-compaction-*/`.)
13. **`!!js`-style lazy config expressions, gated by injection.** Platform/presence/env conditions
    inside declarative config, evaluated per-row against injected services, remove an entire
    class of launcher special-cases. Steal the mechanism; keep the trust boundary (local files only).
14. **Fail-loud credential discipline**: a named-but-missing credential errors with the exact fix
    ("store X through the credentials service or export it") instead of silently falling back to
    an ambient key. One paragraph in `R/dsh-llm-pi-ai/src/index.ts` (`resolveApiKey`) — copy the
    policy wholesale.
15. **Optional features as bundles, not flags.** Experimental capabilities ship as patch files
    with icons/docs, off by default, installable per profile, auto-retired by the installer when
    upstream drops them (`OPTIONAL_BUNDLES` / `RETIRED_BUNDLES`). A clean growth path for the
    design harness's arsenal without config-flag sprawl.
16. **Headless profile as the test of the architecture**: if your composition system can't produce
    a one-shot CLI agent in ~40 lines of patch over the shared base, the layers are wrong. Use
    `R/dsh-headless/cordis.patch.yml` as the acceptance test for whatever Director builds.
