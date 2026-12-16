# 07 — Eve SDK and its two Laurentium implementations

Worker leg 7 (EVE) · Research swarm for the "ultimate design harness" inside Director
(`~/workspace/deepseek-director`, a fork/modification of deepseek-ai/deepseek-harness, hereafter **dsh/Director**)
Date of inspection: 2026-12-15 · Read-only; no agent was run, no code executed from these repos.

> **Naming trap, read first.** There are *three different things* all called "Eve" in this tree, and most
> confusion in Director comes from conflating them:
>
> 1. **Eve the framework** — Vercel's `eve` npm package (Apache-2.0, v1.11.0 pinned everywhere here):
>    a filesystem-first framework for *durable backend agents*. Sessions are workflows; they survive
>    crashes, redeploys and days-long human waits.
> 2. **Eve Harness (the kit)** — Laurentium's own local SDK in
>    `~/workspace/deepseek-director/.creative/eve/eve-kit/`: a *project assembler* over 22 pinned Eve
>    templates. Its tools are also named `eve_*`, but `eve_run` there means "compile files locally,
>    no model call". It is **not** the framework.
> 3. **Eve Mix** — Laurentium's second kit in `~/workspace/deepseek-director/.creative/eve/tools/eve/`
>    (`@laurentium/eve-kit`): brief → template/design match → native Eve starter + React panel.
>    Its `eve_run` is *also* a local, model-free pipeline, with a **different input schema** from (2).
>
> Director wires (1) as a live agent, and (2)+(3) as MCP servers that dsh jobs call. §4 maps exactly
> which surface does what; §5 lists where the seams leak.

---

## 1. Sources read in full

| Source | Path / URL |
|---|---|
| Eve connector doc (house record, verified live 2026-12-13) | `~/workspace/custom-connectors/custom.eve/CONNECTOR.md` |
| Verstak Eve agent (framework consumer #1) | `~/workspace/tools/eve-rig/verstak-eve-agent/` — `package.json`, `agent/agent.ts`, `agent/instructions.md`, `agent/connections/verstak.ts`, `agent/tools/door_overview.ts`, `agent/channels/eve.ts`, `AGENTS.md`, `README.md` |
| Bundled, version-matched framework docs (authority for 1.11.0) | `~/workspace/tools/eve-rig/verstak-eve-agent/node_modules/eve/docs/` — `README.md`, `concepts/execution-model-and-durability.mdx`, `concepts/sessions-runs-and-streaming.md`, `concepts/state.md`, `human-in-the-loop.md`, `schedules.mdx`, `dynamic-schedules.mdx`, `agent-config.md`, `skills.mdx`, `subagents/index.mdx`, `tools/index.mdx`, `tools/workflows.mdx`, `connections/mcp.mdx`, `channels/mcp.mdx`, `memory/index.mdx` |
| Official docs site | https://eve.dev/docs (Getting Started, crawled 2026-12-16) — matches the bundled docs' model |
| Context7 | Resolved `eve` → `/vercel/eve` (8,901 snippets, High reputation, benchmark 73.13); `query-docs` returned the upstream `docs/tools/workflows.mdx`, `docs/tools/human-in-the-loop.md` and `docs/concepts/state.md` excerpts from github.com/vercel/eve — consistent with the bundled 1.11.0 docs. Route: `~/workspace/custom-connectors/custom.context7/CONNECTOR.md` |
| Director's Eve doc | `~/workspace/deepseek-director/EVE.md` (15 Dec 2026) |
| Director Eve runtime agent (framework consumer #2) | `~/workspace/deepseek-director/.creative/eve/runtime/` — `package.json`, `agent/agent.ts`, `agent/instructions.md`, `agent/channels/{eve,mcp}.ts`, `agent/sandbox.ts`, `agent/tools/{design,recipe,template,schedule_cut,director_cue}.ts`, `agent/lib/{contract,index,director_cue}.ts`, `agent/skills/{director-studio,eve-composition,film-reverse}.md` |
| Eve Harness kit | `~/workspace/deepseek-director/.creative/eve/eve-kit/` — `README.md`, `MCP.md`, `HTTP.md`, `SKILL.md`, `web/contract.mjs` (tool registry), `native/README.md`, `mcp.mjs` |
| Eve Mix kit | `~/workspace/deepseek-director/.creative/eve/tools/eve/` — `README.md`, `AGENTS.md`, `package.json`, `src/actions.ts`, `src/client.ts`, `src/native/{actions,runtime}.ts`, `src/transport/{http,mcp}.ts` |
| Director assembly glue | `~/workspace/deepseek-director/eve.mjs`, `eve_install.py`, `Setup-Eve.cmd`, `Start-Eve.cmd`, `full/agent-host.mjs`, `full/start.mjs` |
| Composed dsh config (the wiring that actually reaches jobs) | `~/workspace/deepseek-director/.state/director.mcp.json`, `~/workspace/deepseek-director/.state/effective.patch.yml` (= `director-native.patch.yml` modulo model route), and the home patch `~/.dsh/cordis.patch.yml` (Context7 only — *no* Eve in it) |
| Director plugin skill | `~/workspace/deepseek-director/plugin/skills/eve-composition/SKILL.md` (+ `film-reverse`) |

---

## 2. Eve the framework — core model

### 2.1 Filesystem-first authoring: the directory *is* the agent

An agent is files under `agent/`; eve discovers, validates, compiles a manifest and serves it.
Name comes from path everywhere — a tool file's filename is the tool name, a skill directory's name
is the skill name, a subagent directory's name is its tool name.

```
agent/
  agent.ts            defineAgent({ model, reasoning, approval, limits, … }) — runtime config
  instructions.md|.ts always-on system prompt (or instructions/ for composed/dynamic)
  tools/*.ts          one defineTool / defineWorkflowTool per file
  connections/*.ts    defineMcpClientConnection / OpenAPI connections to external servers
  channels/*.ts       eveChannel (HTTP), Slack/Discord/…, mcpChannel, a2a, custom
  skills/<name>/SKILL.md   Agent-Skills-standard procedures, loaded on demand
  subagents/<name>/   declared specialists: own agent.ts + any of the above except channels/schedules
  schedules/*.md|.ts  cron jobs (markdown prompt form or defineSchedule handler form)
  sandbox.ts          defineSandbox override; agent/sandbox/workspace/** seeds /workspace
  memory/<slot>.ts    defineMemory slots (cross-session recall)
  hooks/*.ts          defineHook on session events (call.settled, turn.started, …)
  lib/                shared authored code
```

Scaffold, don't hand-write: `eve init <name> --non-interactive` writes `package.json`, `tsconfig.json`,
starter `agent/`, `AGENTS.md` and installs deps **with version-matched docs at `node_modules/eve/docs/`**.
CLI: `eve dev` (local server, default `127.0.0.1:2000`, TUI, hot reload), `eve build`, `eve start`
(self-hosted Nitro Node server), `eve deploy` / `eve link` (Vercel), `eve eval`, `eve registry search|view`,
`eve add <item> --non-interactive` (install integrations/skills instead of hand-rolling them).

Models: a string ID (`"anthropic/claude-sonnet-5"`) routes through **Vercel AI Gateway** (OIDC token
from the linked project, no provider key in the project); a model *instance* (any AI SDK
`EveLanguageModel`, e.g. `deepseek('deepseek-flash')` from `@ai-sdk/deepseek`) calls the provider
directly. `defineDynamic(fn)` can re-select the model per call from `ctx.session.auth`.
Default if no `agent.ts`: `openai/gpt-6-luna-fast`, `reasoning: "high"`.

### 2.2 Durable execution — session / turn / step on the Workflow SDK

The load-bearing idea. From `docs/concepts/execution-model-and-durability.mdx`:

- **Session** — the whole conversation/task; spans days/weeks, survives restarts and redeploys.
- **Turn** — one inbound message plus all model/tool work it triggers.
- **Step** — a checkpoint inside a turn; by default one model call + its inline tool calls.
  (`experimental.workflow.modelCallsPerStep > 1` batches several cycles into one replay unit.)

Every session runs as **one workflow on the open-source Workflow SDK** (Vercel Workflow on Vercel;
the SDK's *local world* for self-hosted `eve start`, persisting under `.eve/.workflow-data`;
in-memory under `eve dev`). Nitro hosts HTTP routes/workflow entrypoints only — workflow state
lives in the *world*, the filesystem/processes live in the *sandbox*; the two have separate lifetimes,
so a parked workflow holds **no compute**.

Crash semantics (precise, and worth stealing verbatim as a contract):

- Completed steps never re-run; their recorded result replays.
- An interrupted step re-runs from its prior checkpoint; a tool call whose *start* is already in the
  recovered stream does **not** re-run — the model sees its name/input/known status (e.g. "completed,
  result lost") and decides whether to call again. Open work from the interrupted attempt ends
  `abandoned`; the model re-asks if it still needs it.
- A turn fails `STEP_INTERRUPTED` after >3 interrupted steps, `TURN_FAILED` if a step fails every retry.
  The session stays open either way.
- **Recovery is not exactly-once for external effects.** Docs are explicit: give irreversible tools a
  stable operation/idempotency key or a check-before-write. Eve never retries a plain tool itself.

Deployment/compaction **handoffs**: an idle session's next delivery can move it to a newer deployment
(same `sessionId`, same stream, new deployment's model/tools/instructions); after compaction the session
moves to a fresh workflow run on the same deployment to bound run history. Both need a world supporting
`hookForceClaim` + `hookRetention` (Vercel Workflow, local world, `@workflow/world-postgres ≥5.0.4`).

**Steering**: deliveries default to `turnPolicy: "steer"` — a message arriving before assistant output
begins stops pending generation and folds into the *same* turn; after output starts it applies at the
next step boundary. `turnPolicy: "queue"` holds it for the next turn. Each session remembers its last
1,024 delivery idempotency keys across restarts/handoffs.

### 2.3 Session HTTP contract and streaming

Stable, ID-addressed, identical on every eve app (`docs/concepts/sessions-runs-and-streaming.md`):

```
POST /eve/v1/session                 → 202 { sessionId, deliveryId }   (omit message = prewarm)
POST /eve/v1/session/:id             → follow-up delivery
GET  /eve/v1/session/:id/stream      → NDJSON, stream version 27
```

Stream lines are `{at, facts:[…]}` event lines (all events from one state change land atomically) or
`{progress}` records (text/reasoning deltas). Transport records: `{"$eve":"heartbeat"}`,
`{"$eve":"stream.lease-ended"}` (reconnect and replay; dedupe by `(sessionId, line, index)` position),
`{"$eve":"stream.ended"}`. Sessions idle-expire after 30 days by default (`limits.sessionTimeoutMs`,
`false` disables). Inspect state with `eve/events` selectors over a `SessionView` rather than
re-folding the stream by hand.

### 2.4 Tools — three grades

1. **`defineTool`** (`eve/tools`): Zod/Standard-Schema/JSON-Schema `inputSchema`, optional
   `outputSchema`, `execute(input, ctx)`. Runs in the *app runtime* (full Node, `process.env`, `lib/`
   imports), never in the sandbox. `ctx` gives `session`, `callId`, `toolName`, `messages`,
   `abortSignal`, `getSandbox()`, `conversation`, `channel`, `to(channel, target)`.
   Options that matter: `approval`, `toModelOutput` (e.g. `offloadContent()` to keep large results
   out of context), `deferred` (discoverable via `eve__search`/`eve__tool` instead of always listed),
   `endsTurn`, `availableInSubagents`.
2. **`defineWorkflowTool`**: exactly one entry point — `execute` (turn waits, waits hold no compute),
   `task` (receipt now, result later; model can `eve__task_wait`), or `serve` (resumable, addressed by
   `taskId`). Body starts `"use workflow"`; side effects go in `"use step"` functions. Adds
   `ctx.ask(...)` (ask a person mid-call) and `ctx.agent(name, …)` (open another agent's session).
   This is the primitive for "wait for a webhook / timer / human / render for hours".
3. **Built-ins**: default sandbox tools `bash`, `read_file`, `write_file`, `edit_file` (opt-in `glob`,
   `grep`); discovery tools `eve__search`, `eve__tool`, `eve__skill`; task controls; opt-in
   `ask_question`, `no_reply`, `sleep`. `defaultTools: false` in `defineAgent` turns the defaults off
   (Director's runtime does this — §3.2).

### 2.5 Human-in-the-loop — approvals and questions, both durable

`docs/human-in-the-loop.md`. A pause emits `turn.paused`, holds no compute, survives restarts, and can
last days; the answer resumes the run exactly where it stopped.

- **Approval policies** on any tool/connection, or one agent-wide policy in `agent.ts` (stricter wins;
  an agent policy can add a gate, never remove one). Helpers from `eve/tools/approval`:
  `never()` (the default — note this), `once()` (remembered per tool for the session), `always()`,
  `auto()` (a decision model — default `typesafe-ai/jev` — classifies `clear`/`caution`; caution,
  error or >64 KB input ⇒ ask a person), `steered()` (ask the caller when someone else's message
  steered the turn). Or a function policy receiving `{session, toolName, toolInput, toolAnnotations,
  callId, abortSignal}` returning `"user-approval" | "not-applicable" | "approved" | "denied" |
  {type:"denied", reason}`. Object form customises the prompt text. Approval is *consent only* — the
  call still runs as the requesting user, never the approver; approval does not confer idempotency.
  Not gated: `eve__search`, `eve__skill`, `ask_question`, connection sign-in, provider-executed tools.
- **Questions**: opt-in `ask_question` tool (`eve add tool/ask_question`) — `{question, options?}`
  (2–3 labelled options; free text always allowed). Custom variants via `ctx.ask()` in a workflow tool.
  Clients/channels render interactions natively (Slack cards, frontend `openInteractions(view)` +
  `respond([{interactionId, optionId?, text?}])`).

### 2.6 Connections, channels, skills, subagents, schedules, memory, sandbox

- **Connections** (`agent/connections/`): `defineMcpClientConnection({url, description, auth?,
  tools:{allow|block}, listingTimeoutMs, toolCall:{toModelOutput}})`. Model discovers tools with
  `eve__search`, calls with `eve__tool`; events report them as `<connection>__<tool>`. Auth via Vercel
  Connect OAuth (interactive sign-in parks the turn), static token/headers, per-caller resolvers, or
  none for public/loopback. OpenAPI connections exist alongside MCP. **Prefer `allow`** — the docs say
  so explicitly for servers that mix reads with writes.
- **Channels** (`agent/channels/`): normalise a transport into sessions and own channel-local
  continuation addresses (a Slack thread ⇒ its current session) without leaking them into the HTTP
  contract. Ships: eve HTTP, Slack, Discord, Telegram, Teams, GitHub, Linear, Twilio, Photon/Linq,
  Chat-SDK adapters, A2A, custom — and the **MCP channel** (`eve/channels/mcp`), which publishes the
  agent *as* an MCP server at `/eve/v1/mcp` with four tools: `agent_start {message}` → `invocationId`,
  `agent_get` (poll; statuses `working | input_required | authorization_required | completed |
  failed | cancelled`, honour `pollAfterMs`), `agent_update {invocationId, responses}` (answer *all*
  open interactions in one call), `agent_cancel`. It can additionally publish the agent's own tools
  (`tools: true`) and skills (`skills: true`) for direct client use, and `agent: false` suppresses
  dispatch. This channel is the bridge Director uses (§3.2).
- **Skills**: Agent Skills standard — directory + `SKILL.md`, frontmatter `description` required for
  packaged skills, name from path, other frontmatter ignored. Only name+description sit in the system
  prompt; the model pulls the body with `eve__skill({name})`. `deferred: true` hides even that until
  `eve__search` finds it. `defineSkill` (from `eve/skills`) for generated/dynamic skills
  (`defineDynamic` per user/tenant/channel). Supporting files materialise in the sandbox under
  `$HOME/.agents/skills/<skill>/`. Skills are per-agent; share via workspace extensions or `lib/`.
- **Subagents**: declared under `agent/subagents/<name>/` with required `description`; the parent
  calls it as a tool with `{message, taskId?}` — it runs as a task, parent keeps working, reply arrives
  as the task result; `taskId` continues/corrects the same child. **Isolation is total**: a declared
  subagent inherits *nothing* (own instructions/tools/connections/skills/sandbox/state; channels and
  schedules are root-only). Contrast the built-in `agent` tool: a root copy sharing sandbox+tools.
  `tool: "deferred" | false` controls parent visibility; remote agents and Vercel workspace peers
  (`defineWorkspaceAgent`, experimental) are the distributed forms.
- **Schedules**: one file per job in `agent/schedules/`. Markdown form = frontmatter `cron` (+ optional
  IANA `timezone`) and a prompt body, fire-and-forget (no channel ⇒ cannot ask a person; an
  approval-needing tool *fails* the session). `defineSchedule({cron, timezone?, content})` or
  `run({to, waitUntil, appAuth})` handler form to send into a channel as the app principal
  (`eve:app`/`runtime`; detect with `isScheduleAuth`). Dynamic schedules doc adds runtime-created
  schedules with providers/retries/delivery. On Vercel these become Vercel Schedules named
  `eve.<name>`; self-hosted, `eve start` runs them while the process lives. `eve dev` never fires them
  (dispatch route exists for iteration).
- **State vs memory**: `defineState(name, initial)` (`eve/context`) — typed per-session slots with
  `get()`/`update()`, persisted across step boundaries, never shared with subagents; throws inside a
  workflow tool's `"use step"` (return the value, persist from a `call.settled` hook instead).
  `defineMemory({description?, provider, scope})` (`eve/memory`) — cross-*session* recall: each turn
  eve resolves scope, recalls provider messages (injected as labelled *user* messages, never system),
  exposes provider tools as `<slot>__<tool>`, and captures the turn afterwards. Providers: built-in
  file, Supermemory, Upstash AgentKit, custom.
- **Sandbox**: per-session isolated filesystem/processes, separate lifetime from the workflow;
  credentials stay in the app runtime and are brokered into sandbox network calls, never exposed to
  the process. Providers: default/Vercel, Docker, host, JustBash (`eve/sandbox/just-bash`,
  pure-JS — no native sandbox needed), custom.
- **Also in the box**: evals (`eve eval`, assertions incl. `t.calledSkill`), hooks, OpenTelemetry
  observability, code mode (compose tools/connections/subagents in JS), the registry
  (`eve registry search` incl. skills.sh as `@skills`), self-modification subagent in dev only.

Version discipline is part of the model: eve 1.0 renamed session events and channel APIs, the framework
is pre-GA/fast-moving, and both Laurentium consumers pin **`eve: 1.11.0` exact** and read the bundled
docs for that version rather than the web latest.

---

## 3. The framework in practice — two real agents

### 3.1 Verstak Eve agent — the minimal, read-only pattern

`~/workspace/tools/eve-rig/verstak-eve-agent/` (installed/verified 2026-12-13; full evidence in the
connector doc). Deliberately the smallest useful shape:

- `agent/agent.ts` — 11 lines: `defineAgent({ model: "nvidia/nemotron-3.5-lightning-free",
  reasoning: "high" })`. The free Gateway model is a *billing* fact, not an architecture choice:
  the file's comment records that `anthropic/claude-sonnet-5` / `openai/gpt-6-luna-fast` answer
  "Free tier users do not have access to this model" on team `laurentium`, and that switching is a
  one-line change after an AI Gateway top-up. Gateway auth is the linked project's OIDC token
  (`eve link` → project `verstak-eve-agent`, `.env.local` `VERCEL_OIDC_TOKEN`, ~12 h lifetime).
- `agent/instructions.md` — behaviour as prose with hard rules: work from live data, call
  `door_overview` before claiming counts, cite tool numbers, load a house skill before doing its
  kind of work, never invent ids/counts, declare the read-only surface instead of faking a write.
- One authored tool: `agent/tools/door_overview.ts` — `defineTool` + Zod `z.object({})`, fetches
  `GET https://verstak-studio-teal.vercel.app/v1/door`, returns a *trimmed* projection
  (counts, `byType`, `byCategory`, `lastSync`) rather than the raw payload.
- One connection: `agent/connections/verstak.ts` — `defineMcpClientConnection` to the hosted Verstak
  MCP (`https://verstak-studio-teal.vercel.app/mcp`, public, no auth), **`tools.allow` = 38 read-only
  tools**; deliberately excluded: `project_apply`, `library_edit`, `library_save`, `site_make`
  (state-changing) and `design_open` (interactive surface). `listingTimeoutMs: 60000` (hosted server
  cold-starts; default is 10 s) and `toolCall: { toModelOutput: offloadContent() }` so full system
  records/recipes don't flood context.
- 14 skills copied whole from the Verstak plugin (`blending, casting, catalogue, contrast, critique,
  exporting, five-languages, house-look, ideologies, library, mixing, motion, pages, sites`) — needed
  only relocation into `agent/skills/<name>/SKILL.md`; the Agent Skills format carried them unchanged.
- One channel: stock `agent/channels/eve.ts` — `eveChannel({ auth: [vercelOidc(), localDev(),
  placeholderAuth()] })`.
- **Not used**: subagents, schedules, memory, `defineState`, workflow tools, approvals, sandbox
  override, evals. Verified live (connector doc): a two-turn session where turn 1 answered exact door
  counts via `door_overview` and turn 2 loaded `catalogue` via `eve__skill` then called
  `verstak__systems_find` — at $0 model cost. No deploy (`eve deploy` is alex's tap only).

Takeaway: this agent is a *reference consumer* — it proves the connection-allowlist + skill-loading +
trimmed-tool pattern, and nothing about durability, because nothing it does is long or stateful.

### 3.2 Director's Eve runtime — the supervisor pattern

`~/workspace/deepseek-director/.creative/eve/runtime/` (generated/scaffolded by Director's
`full/prepare.mjs` + `full/build.mjs`; launched by `full/agent-host.mjs`, which spawns
`node_modules/eve/bin/eve.js dev --host 127.0.0.1 --port 49183 --no-ui --no-default-extensions`
with cwd = the runtime dir, or a disposable copy with a local test-model fixture for the SDK test —
the live launcher never substitutes the fixture). `Start-Eve.cmd` requires `DEEPSEEK_API_KEY` in the
launching terminal, sets `EVE_BASE_URL=http://127.0.0.1:49183` and
`DIRECTOR_EVE_MCP_URL=http://127.0.0.1:49183/eve/v1/mcp`.

- `agent/agent.ts` — the opposite model route from §3.1: a **direct provider instance**,
  `deepseek('deepseek-flash')` from `@ai-sdk/deepseek`, `modelContextWindowTokens: 256000`,
  `providerOptions.deepseek: { thinking: {type:'enabled'}, reasoningEffort: 'max' }`, and
  **`defaultTools: false`** — no bash/file defaults; the agent can only do what its four authored
  tools do. `package.json` pins `eve 1.11.0`, `ai 7.1.5`, `@ai-sdk/deepseek 3.0.98`, `zod 4.6.7`,
  `@vercel/connect 2.9.2`, `just-bash 3.6.4`.
- `agent/instructions.md` — one paragraph, and it is a *jurisdiction* statement: "You are the creative
  supervisor… Use the tools to check a real template, style and recipe before recommending changes…
  Never authorize your own review or claim a deployment or render that you have not seen. **dsh owns
  production edits and tool relays.** Suggest one repair and name its evidence."
- Four tools, all pure/local/deterministic (`agent/tools/`, data from `agent/lib/*.json` pinned
  catalogue extracts):
  - `template.ts` — list template IDs, or inspect one exact slug's workflow/integration requirements.
  - `design.ts` — find design systems by title/ID, returns exact palette/type tokens (max 5).
  - `recipe.ts` — find real component recipe IDs + districts (max 8).
  - `schedule_cut.ts` — frame-clock arithmetic: ordered beats → `{timeline:[{label,first,end}], fps,
    frames, seconds}`, intervals include first frame, exclude end.
  - `director_cue.ts` (from `lib/director_cue.ts`) — the contract tool: validates a **Cue**
    (`lib/contract.ts`: strict Zod — `version: 1`, optional `art{system, background, foreground,
    accent}` as `#rrggbb`, `project{brief, template, design, component, features[1..12]}`,
    `skills[]` each `{name, summary, sha256}`, `selected` must be one of the listed skills,
    `framesPerFeature` 30–300) and returns `{cue, skill, project, timing}` where timing is derived:
    `1280×720 @ 30 fps, durationInFrames = framesPerFeature × features.length`. No side effects.
- Sandbox: `agent/sandbox.ts` — `JustBashSandbox.environment({ autoInstall: false })`; comment in
  file: "The planning tools only need JavaScript and the bundled project data."
- Skills: three flat markdown skills in `agent/skills/` — `director-studio.md`, `eve-composition.md`,
  `film-reverse.md` (mirrored as Director plugin skills `plugin/skills/eve-composition`,
  `plugin/skills/film-reverse` for dsh-side use).
- **Two channels** — the interesting part:
  - `agent/channels/eve.ts` — same stock HTTP channel as §3.1 (`vercelOidc + localDev +
    placeholderAuth`). Director's desktop editor drives this one: `EVE.md` documents the flow —
    proposal preview (exact title/brief/style/template/parts/steps/revision), a **5-minute,
    single-use approval** before "Send revision" starts a potentially billable turn, follow-ups sent
    directly, interaction answers as a JSON array `[{"interactionId": "…", "text": "…"}]`
    (or `optionId` for a displayed option), session binding + event cursor persisted by Director in
    SQLite at `.state/eve-sessions.sqlite`, `EVE_OWNER_ID` kept stable, one operator, loopback only.
  - `agent/channels/mcp.ts` — `mcpChannel({ auth: localDev(), agent: false, tools: true,
    skills: true })`: **dispatch disabled, tools+skills published**. A dsh process that sets
    `DIRECTOR_EVE_MCP_URL` gets Eve's four planning tools and three skills as MCP tools/resources
    *without* being able to start Eve sessions. Tool prefix stability is why `EVE.md` insists the
    env var be set before the job starts, in the terminal that starts it.

Takeaway: Director already treats Eve as a **bounded critic/planner with a typed contract**, not as
the worker. The worker is dsh; Eve checks IDs against the pinned catalogue, does frame maths, and
validates cues. That division — deterministic tools + a Zod contract + "suggest one repair, name
its evidence" — is the most reusable thing in the whole slice.

---

## 4. How Director exposes "Eve" to dsh jobs — the MCP surfaces

There are **four** distinct Eve-flavoured surfaces a dsh job can meet. The composed patch that wires
them is `.state/effective.patch.yml` (built per job; the static mirror is `.state/director.mcp.json`).
Both Eve entries use `@deepseek-ai/dsh-mcp-client`, `transport: stdio`, `toolLoading: "on-demand"`,
`startupTimeoutMs: 60000`. The home-level patch `~/.dsh/cordis.patch.yml` contains **only Context7**
— Eve arrives exclusively through Director's per-job patch, so a bare dsh profile has no Eve at all.

| # | Surface | Wiring | What a job actually gets | Model called? |
|---|---|---|---|---|
| A | **eve-harness** MCP | `node .creative/eve/eve-kit/mcp.mjs --read-only`, env `EVE_HOME=.state/eve-store` | Harness kit tools (registry in `eve-kit/web/contract.mjs`): `eve_catalog, eve_search, eve_inspect, eve_world, eve_projects, eve_get, eve_check, eve_history, eve_export` (read-only mode strips the mutating `eve_create, eve_update, eve_run, eve_import, eve_fork, eve_restore`). Resources `eve://catalog`, `eve://projects`, `eve://projects/{id}`; prompt `eve_review` (a review *prompt* — instructions, no execution authority). Projects are revisioned documents in SQLite (`projects.sqlite` under `EVE_HOME`): `{title, template, brief, style, lang∈{en,ru,fr,zh,de}, parts[≤12], steps[≤16], notes}`, catalogue-pinned (22 templates, 310 design systems/studies, 57 design references, 618 source occurrences, 5,491 component recipes). | **No.** Local compile only. |
| B | **eve-mix** MCP | `node eve.mjs mix-mcp` → strips every `EVE_*` env var (so the Mix process can never inherit live account/messaging credentials), then imports `.creative/eve/tools/eve/dist/cli.js mcp` | Mix tools (`tools/eve/src/actions.ts`, all `readOnly: true` in the base registry): `eve_search` (22 templates / 5 design studies / 16 UI recipes / 618 Exchange records, 559 ready), `eve_recipes` (5,491 site recipes), `eve_get`, `eve_swap`, `eve_from_harness`, `eve_plan`, `eve_run` (pipeline: match → source lookup → optional swap verify → scaffold, with checks/trace/per-file digests), `eve_compare` (1–12 acceptance cases), `eve_scaffold` (in-memory file map; `zipProject` to archive). Prompts `find_eve_template`, `preview_eve_swap`; resource `eve://workshop/tools`. **Name collisions with (A) are real**: `eve_search`, `eve_get`, `eve_run` exist in both with different schemas — Mix's own `AGENTS.md` warns: "Eve Harness has its own project store and a different eve_run signature. Use project.json for handoff." | **No** (base kit). The kit's *native* add-on (`src/native/actions.ts`: `eve_session_create/list/get/send/events/respond/cancel`) talks to a real Eve service — but only when the Mix **server** is configured with `EVE_BASE_URL`/`EVE_BEARER_TOKEN`/`EVE_OWNER_ID`; it is not part of the stdio MCP wiring above. |
| C | **Native Eve via MCP channel** (opt-in, per-terminal) | Operator sets `DIRECTOR_EVE_MCP_URL=http://127.0.0.1:49183/eve/v1/mcp` before starting dsh (documented in `EVE.md`, *not* in the composed patch) | The §3.2 runtime agent's published tools+skills through `mcpChannel` (`agent_start` dispatch disabled): `template`, `design`, `recipe`, `schedule_cut`, `director_cue` lookups/validation, plus the three skills. | No dispatch; tools are local lookups. The agent's *own* model only runs via surface D. |
| D | **Native Eve via HTTP channel** (editor-driven) | `Start-Eve.cmd` / `Open-Director.cmd` → Eve dev host on loopback :49183; Director editor + `createEveBridge`/`createProjectRunner` (`eve-kit/native/`) | Real durable sessions: `open/send/observe/snapshot/respond/cancel/compact/end`, SQLite cursor store, and the project runner's approval protocol — `preview(ref)` → human reviews the exact frozen proposal (brief, title, template, style, part IDs, resolved steps, catalogue revision; notes/history/credentials omitted) → `run(ref, digest)` re-checks revision+binding and **atomically consumes one unexpired authorisation** matching principal+destination+project+revision+digest before sending exactly that message. | **Yes** — DeepSeek Flash, billable, hence the approval gate. |

Glue between the worlds (`eve.mjs`, run by Director, not by jobs): verbs `doctor` (catalogue revision
+ Mix presence + `eve_catalog`), `templates`, `styles QUERY`, `parts QUERY`, `exchange QUERY` (Mix
`eve_search` kind=component), `roundtrip` (runs Mix's `harness` + `roundtrip` scripts against the
Harness SDK — ID-by-ID comparison + per-template round-trip), `assemble JOB [STYLE PART…]` and
`import JOB PROJECT_FILE`. `assemble` is where the three-role composition lives: it builds a Harness
project whose steps are **[memory-agent's step 2] + [the job template's own steps] + ["Inspect the
actual viewport or cut and report the weakest moment"] + [software-factory's last step] +
deduplicated**, exports it, runs `eve_run` (local compile), scaffolds to `.state/<job>/eve/source`,
and — if Mix is built — converts via `eve_from_harness` (dropping `lang`, which the strict Mix schema
predates, but preserving the full project as `harness/project.json` inside the ZIP), runs Mix
`eve_run` acceptance checks, scaffolds, and asserts the scaffolded `project.json` is **deep-equal**
to the input. Receipt written to `.state/<job>/eve/assembly.json`:
`{job, template, style, parts, workflow, skills, roles, revision, local: true, mix: {ok, files,
sha256} | null}`. `eve_install.py` reproduces both kits from pins: Harness ZIP from
`https://verstak-eve-harness.vercel.app/harness/eve-kit.zip` verified against a hard-coded SHA-256,
Mix from `git archive` of the Verstak repo at commit `6ac730079558d3fe45bdfec5e2719124d7f9f113`.

The editor layer (`EVE.md`, `.creative/eve/Director-Eve.html`) is a *consumer* of all this: pick a
design (310 styles incl. УДАР/Swiss, World atlas), attach recipes, specify workflow
incoming-state/contact-frame/outgoing-state/evidence, "Prepare job" (saves a revision, validates the
installed skill against its digest, prepares a native dsh job — motion/web/code lane; same
revision+workspace+lane+URL+skill ⇒ same job), "Handoff" (portable project + cue + tokens + context
+ checks), "Mix ZIP" (strict Mix transfer; root `project.json` is the Mix-compatible lossy one,
`harness/project.json` is the lossless return path).

---

## 5. Gaps between the three layers

1. **One name, three `eve_run`s.** Framework Eve has no `eve_run` at all; Harness `eve_run
   {id, revision}` compiles a stored project; Mix `eve_run {brief, template?, design?, …}` plans and
   scaffolds from a brief. Both kits warn about each other in their own docs (`tools/eve/AGENTS.md`,
   `eve-composition` skill: "Do not substitute one server's eve_run input for the other's"), but dsh
   sees both servers in one tool list with `on-demand` loading — nothing namespaces them except the
   server name (`eve-harness` vs `eve-mix`). A job that guesses the schema gets a validation error,
   not a redirect.
2. **Durability is bought but barely spent.** The framework's headline features — checkpointed steps,
   parked HITL, schedules, `defineState`, memory slots, workflow tools, subagents — are used by
   *neither* Laurentium agent. Verstak agent: none of them. Director runtime: none of them (single
   HTTP/MCP channel pair, four synchronous tools, JustBash sandbox that the tools don't need,
   `defaultTools: false`). All long-running, resumable, human-gated behaviour in Director today is
   re-implemented in Director itself (job folders, SQLite session bindings, 5-minute editor
   approvals, digest-consumed runner authorisations) *next to* Eve rather than *in* Eve.
3. **Two approval systems, no shared vocabulary.** Eve framework: tool `approval` policies +
   interactions (`interactionId`/`optionId`). Director editor: its own proposal/digest/5-minute
   expiry, implemented in the bridge/runner (`eve-kit/native/README.md`) precisely because "a
   reviewed digest is a checksum and cannot grant access" — the app must own authorisation. Both are
   sound; they don't compose. A design harness that adopts Eve sessions must decide which layer owns
   approval for (a) model spend, (b) tool side effects, (c) acceptance of output — currently (a) and
   (c) are Director's, (b) is nobody's because both agents are read-only/planning-only.
4. **Read-only asymmetry.** The Verstak agent enforces read-only by *connection allowlist* (38 of 43
   tools). The Harness MCP enforces it by *server flag* (`--read-only` strips mutating tools and
   rejects direct calls). The Mix MCP enforces it by *registry annotation* (all base actions
   `readOnly: true`) plus env-stripping in `eve.mjs mix-mcp`. Three mechanisms, three audit stories.
   Only the allowlist survives a config mistake at the other layers.
5. **The native channel is manual and fragile.** Surface C exists only if a human sets
   `DIRECTOR_EVE_MCP_URL` in the exact terminal that later starts the job; the composed patch does
   not include it (deliberately — "to keep the tool prefix stable" and because the agent may be
   offline). `EVE.md` warns: single operator, loopback only, don't run two copies against the same
   project store, local-dev auth only, check session activity after a network interruption before
   sending again, an ended/reset remote may have lost the session. None of that is machine-checked
   by `director.py doctor --native` beyond reachability.
6. **Model-route divergence.** Same framework version, opposite routes: Gateway string + free model
   + OIDC token (Verstak, with a documented upgrade blocker — no AI Gateway credit) vs direct
   DeepSeek instance + API key + max reasoning (Director runtime). There is no shared model policy,
   cost attribution (`gatewayAgentTag` unused), or fallback; each agent's `agent.ts` is its own
   island. Director jobs proper run DeepSeek Flash via dsh's own gateway — a *third* route.
7. **Lossy seam: `lang`.** Harness projects carry `lang ∈ {en, ru, fr, zh, de}`; the strict Mix
   schema predates it, so `eve.mjs` strips `lang` for Mix and smuggles the full project back as
   `harness/project.json` in the ZIP. Any new field added Harness-side will silently take the same
   path unless the Mix schema is versioned. Related: Mix's five named designs are narrower than the
   Harness gallery (310) — an out-of-set style keeps its Harness ID with a default accent in Mix.
8. **Skills duplicated, not shared.** The framework rule is "skills are per-agent; share via
   extensions or `lib/`". Laurentium instead copies: Verstak's 14 plugin skills → Eve agent;
   `eve-composition`/`film-reverse` exist as runtime flat files, Director plugin skills, and
   `.state/director-plugin` copies. No extension mounts them, so edits can drift between the copy a
   dsh job reads and the copy an Eve session reads. (The `eve-composition` skill content itself is
   good — it encodes the three-role donor pattern: memory-agent recall + builder's own steps +
   software-factory handoff review, critiqued independently.)
9. **No evals, no schedules, no memory in production use.** `eve eval` exists; neither project has an
   `evals/` tree in what was inspected. Director's "Approved lessons / No automatic memory" job option
   (EVE.md §Memory) is Director's own lesson system snapshotted into the brief — Eve's `defineMemory`
   slots and `defineState` are unused, so lesson state, session state and project revisions live in
   three different stores (Director vault, Eve host, `.state/eve-store` SQLite).
10. **Version pin vs upstream velocity.** Everything pins 1.11.0 (Dec 2026) while upstream shipped
    1.0→1.6+ in roughly six months with renamed events/APIs at 1.0. EVE.md's own rule — "Upgrades
    should re-run the project round trip, development server, SDK sessions and browser acceptance
    together" — is the right gate, but it is a manual checklist, not a harness job.

---

## 6. What this means for the design harness (synthesis)

Director today uses Eve as (i) a *catalogue/contract oracle* (Harness + Mix MCP, deterministic,
model-free, revision-pinned) and (ii) a *bounded supervisor session* (native runtime, human-approved
sends, four lookup tools). It does **not** use Eve as its execution substrate — dsh is the substrate.
The cheapest large win available is not "more Eve kits" but letting the framework own the things
Director currently hand-rolls around it: durable sessions for multi-day design jobs, workflow tools
for render/review waits, approval policies for side-effecting design tools, and schedules for
recurring checks — while keeping the kits' determinism (pinned catalogues, digest-checked skills,
deep-equal round-trips) as the acceptance layer underneath.

## Steal this

1. **Filesystem-first agent definitions, name-from-path.** Adopt Eve's layout wholesale for the
   design harness's own agents: `agent.ts` + `instructions.md` + one file per tool/skill/subagent/
   schedule. It makes an agent diffable, reviewable and copyable — Director's runtime agent is 4
   tools + 3 skills + 2 channels and fits on one screen. (`~/workspace/deepseek-director/.creative/eve/runtime/agent/`)
2. **Session/turn/step checkpointing as the job contract.** Specify design jobs the way
   `execution-model-and-durability.mdx` does: completed steps replay, interrupted steps re-run,
   started tool calls don't silently re-run, recovery is *not* exactly-once so every side-effecting
   tool carries a stable operation ID. This is a ready-made semantics for dsh's long jobs — copy the
   wording into Director's job spec before inventing a new one.
3. **The Cue contract.** `runtime/agent/lib/contract.ts` is the model for every harness hand-off:
   one strict Zod schema, cross-field refinement (`selected` skill must be in the listed catalogue,
   each skill pinned by `sha256`), and *derived* facts computed in code (`timing()`), never by the
   model. Generalise it: brief + design ID + recipe IDs + skill digests in, validated plan out.
4. **Deterministic planning tools, model as supervisor.** Director runtime's four tools
   (exact-ID lookup, token lookup, frame arithmetic, cue validation) + `defaultTools: false` +
   instructions that forbid claiming unseen renders and require "one repair, named evidence".
   A design harness critic should be built exactly like this — no shell, no writes, catalogue-pinned.
5. **Connection allowlists, not blocklists.** Verstak connection: 38 read-only tools allowed,
   5 named exclusions with reasons in the file comment, `listingTimeoutMs` raised for cold starts,
   `offloadContent()` on tool output. Copy the file as the template for every MCP connection the
   harness adds. (`agent/connections/verstak.ts`)
6. **Publish tools, disable dispatch.** `mcpChannel({ auth: localDev(), agent: false, tools: true,
   skills: true })` is the safe way to lend an agent's capabilities to another harness: consumers get
   the tools/skills, they cannot start sessions or spend model money. Use it for every cross-harness
   surface; keep session dispatch on the authenticated HTTP channel only.
7. **Proposal → digest → consume-once approval.** From `eve-kit/native/README.md`'s project runner:
   freeze the exact message, show it to a human, and require an authorisation that atomically
   consumes one unexpired grant matching principal + destination + project + revision + digest.
   Port this pattern to Director's job-start and to any future write tool (deploy, publish, send) —
   it is strictly stronger than both Eve's default `never()` approval and a UI checkbox.
8. **Eve's approval-policy ladder for the tools that do write.** When the harness adds side-effecting
   tools, use the framework's own helpers instead of bespoke gates: `once()` for session-scoped
   trust, `always()` for irreversible actions, `auto()` (decision model) for volume, a function
   policy for amount/tenant-style thresholds, and one agent-wide policy in `agent.ts` that can only
   tighten. Remember approval ≠ idempotency — pair with (2).
9. **Workflow tools for render/review waits.** `defineWorkflowTool` with `task`/`serve` entry points
   + `ctx.ask()` is the native shape for "start a render, wait hours, ask a human, continue" — the
   exact shape Director currently simulates with job folders and polling. Pilot it on the film lane:
   one workflow tool that schedules a cut (`schedule_cut` maths), waits for the render task, asks for
   the critique verdict, and returns a single tool result.
10. **Revision-pinned, deep-equal round-trips as acceptance.** `eve.mjs assemble`'s discipline —
    pinned catalogue revision, digest-verified skills, scaffold-then-compare (`isDeepStrictEqual`)
    between Harness and Mix, a written `assembly.json` receipt with the ZIP's SHA-256 — is the
    acceptance test every harness exchange should have to pass. Keep `eve_install.py`'s
    hash-pinned, path-traversal-checked kit reproduction as the supply-chain template.
11. **The three-role step donor pattern.** `eve.mjs` builds a job's steps from memory-agent
    (convention recall) + the chosen template's own steps + software-factory (handoff review), plus
    one forced inspection step ("report the weakest moment"). Codify it as the design harness's
    default job skeleton, with the critique step non-removable.
12. **Schedules for the boring durable work.** Eve's markdown schedules (`cron` frontmatter + prompt,
    or handler form sending into a channel as `eve:app`) are the right home for catalogue-drift
    checks, round-trip re-verification and lesson-ledger sweeps — with the documented caveat baked
    in: a fire-and-forget scheduled session *cannot* ask a person, so anything approval-needing must
    route through a channel handler.
13. **Do not steal:** the triple use of the name "Eve" / `eve_run`. In the design harness, namespace
    the kits' tools (`eve_harness__run`, `eve_mix__run`) or merge them behind one registry with one
    schema; and do not copy the manual `DIRECTOR_EVE_MCP_URL`-in-the-right-terminal wiring — put the
    native channel in the composed patch behind a reachability check in `director.py doctor`.
