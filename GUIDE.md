# DeepSeek Director 3

**Laurentium · Operator guide · 15 December 2026**

Start with the thing you want to see. A good first brief for this studio is *Carry the same moving trace from the last frame of the film into the first touch on the site. Keep the selected record alive through a style swap. Show me the join at phone width.*

## Choose the size of the job

For a motion equation, shader or individual component, use [Focus](FOCUS.md). For a multi-file design use the standard team. [Watch](WATCH.md) monitors either a single native job or a group. In **Prepare job**, choose **Approved lessons** or **No automatic memory**. Read the memory receipt before starting.

## Open the workbench

On the render desktop, double-click `Open-Director.cmd` for the full Eve editor. Choose **Designs**, apply a system and press **Motion preview**. The release contains **Director-Eve.html** for portable editing. Download it and open the file in a browser if the attachment viewer disables scripts. Read [the Eve guide](EVE.md) for projects, Mix, SDK sessions, team handoff and recovery.

The smaller player also runs by itself at `.creative/ui/index.html` and in **Director-Workbench.html**. Inside the player follow these steps.

1. Search for **reverse-any-video**, **remotion-elements** or **seam-craft**. Click a result or focus it and press Space. The selected name and its description travel with the cue.
2. Press Play. Scrub to a feature boundary. Set **Frames per feature** to 45. With four features the sequence is now 180 frames, six seconds at 30 fps. The default is 240 frames.
3. Choose **Save cue** for Director. It carries the ordered features, timing and the selected file's digest. **Save Eve project** gives the compact agent project for the starter. The full Eve Harness project is a separate file in the job's `eve` folder.
4. The page runs the local Remotion Player. Changing a skill selects instructions for the next job. No prompt is sent, no skill script is run and no movie is billed when you click. A saved cue needs to be passed to the build or job.

PowerShell commands in this guide start here. The first group checks the installation without starting a model.

```powershell
cd D:\LCI-Render\DeepSeek-Director
python -B studio.py doctor
python -B director.py doctor --native
python -B connections.py
python -B director.py next ribbon-film
```

**ribbon-film** is a prepared job on this desktop. Its Eve project combines the actual software-factory template, an ASCII pass, an arc motion path and the JSON-render Remotion recipe. Inspect `.state\ribbon-film\brief.md` and `.state\ribbon-film\eve\assembly.json`. The included **ribbon-film.zip** is its 41-file starter with agent, panel, plan and source records. The job has no model output. Use a new job ID for a different brief. The original review board with the Axis captures and Demo-04 frames lives at `examples\Director.html` on the desktop.

## What the model does here

Director is a fork of the open-source DeepSeek Harness, and it is driven by an agent, not operated by hand: the driving agent (Muse, GPT, Claude…) supervises, and which model sits in the worker seat is a route choice — a native team, delegated subagents, or an attached CLI client. Several routes need no API key: account sign-ins and local servers included.

| Layer | Responsibility |
|---|---|
| The worker model | Reads the brief and supplied visual evidence, decides which functions to call, writes code and proposes repairs. Any routed model can sit here; the bundled default is DeepSeek Flash (API alias `deepseek-flash`). Record the served model on each job. |
| dsh | Runs the tool loop, persists a session and hosts the team. Director pins version 0.3.0-rc.2 and requests high reasoning effort for focused native jobs and maximum for team jobs; a `DIRECTOR_MODEL` route to another provider or a local gateway omits reasoning effort on the session model, focused or not, because a hand-declared model there rejects any explicit value. This is a studio preference. Longer deliberation costs time and does not guarantee taste. |
| Director | Chooses the workflow, brings in a few relevant documents, sets owners, captures the launch contract and checks evidence. The supervisor opens the actual result and decides. |
| mdl | Grok Bot's existing Linux job controller, including blocking watch, relays, hard steering and rollback. The desktop can run the separate native backend. Choose one backend per job. |
| MCP | A common tool interface. It lets an agent ask a running server for one design system, reference, component or action. A skill is a written procedure. Installing a procedure alone gives no tool access. |
| Eve + Hermes | Eve assembles an agent project, interface and plan from your existing kits. Hermes retrieval code selects relevant skills and approved experience. The next brief gets a short, reviewable memory. |

**Cost and context.** The model can reason about a screenshot only when the host actually supplies it. Send the important crop with the full composition and time or viewport. Keep the large catalogue on disk. Use one stable team, append steers to the same job, wait for outstanding relays and update tools between jobs. Compare actual cache-read input against all reported input. Missing usage remains unknown. The separate supervision report covers model changes, pricing, effort comparisons, sources and the test plan.

## Teams are on

For **new native Director jobs** the effective profile enables `agent-team.defaultEnabled`, sets `subagent.maxActiveSubagents` to 7, `maxDepth` to 1 and `agent-team.maxTasks` to 256. The last number counts tasks. Capacity is **one lead plus up to seven children**. Setting the capability does not start eight model calls. The lead creates tasks when a real job starts.

| Stage | Owner | Waiting condition | Deliverable |
|---|---|---|---|
| Contract | Lead | Start | Real reference, one invariant, receiving object, output format and gate commands |
| Visual | Scene or interface builder | Contract | Geometry, typography, materials or reusable UI in its own files |
| Behaviour | Clock or interaction builder | Contract | Frame clock, state transitions, keyboard path and fixtures in other files |
| Integrate | Lead | Both builders | One inspectable edit or export on one revision |
| Critique | Read-only reviewer | Integration | Weakest timestamp or viewport, consequence, smallest repair and retest |

This four-person layout reuses the lead for integration. Use one builder for a small fix. Add a specialist when their output has a separate boundary, for example a bilingual captions track. The lead creates the real tasks, maps the plan's labels to returned IDs and uses `blockedBy` to express dependencies. Each builder gets explicit relative `writeScopes`. Director rejects overlapping supplied paths. Scope and the critic's read-only role are working agreements, not an operating-system sandbox.

**Example critique.** “At 719→720 the selected record jumps to the origin for one frame. Keep the colour switch. Give the incoming composition the outgoing transform and show 718–722 alongside the unchanged next cut.” The lead sends that to the same owner. The reviewer opens the new strip. Only the supervisor accepts.

## One real job, end to end

Choose an actual Git working tree, edit the brief inputs before initialization and register the project's checks. Here the two scopes are siblings. This example creates a new motion job and an Eve project. The diff check is a minimum example. Add repeated `--require` entries for the real project commands. The motion lane also requires independent film evidence.

```powershell
python -B director.py init orbit-01 --engine native --lane motion --workflow reverse --cwd D:\render\film-90s\motion-foundry --task "Trace one gesture from the approved source. Build an original contour with the same contact timing. Hold readable type through the join." --cause "The transition loses the eye trace on mobile." --visual-scope film/scene --behaviour-scope film/clock --eve software-factory --find "contour ascii koi" --cue .creative\ui\cue.json --require "diff=git diff --check"
node eve.mjs assemble orbit-01 instrument pack:code-art:code-art.js:ca-ascii-pass pack:motion:motion.js:hf-arc-motion-path pack:json-render:json-render.js:jr-remotion
python -B director.py next orbit-01
```

Read the returned brief and the Eve assembly. Include the exact reference and non-goals with `--context FILE.md` at initialization. The cue contributes timing and skill choice. The job's `--eve` selects the production template independently. A cue's preview template can differ. For exact template continuity choose the same template for both. Use `node eve.mjs import JOB PATH_TO_HARNESS_PROJECT.json` in place of assemble for an exported Harness project. An existing assembly is preserved.

### Sign in

The driving agent's identity is a route, and most routes are account sign-ins, not keys:

- **ChatGPT** — `codex login` signs the Codex CLI in with a ChatGPT account; jobs on the Codex worker route consume that account's usage (see AGENT-TOOLS.md). No OpenAI API key is involved.
- **DeepSeek Harness account** — the native account mode below.
- **Provider accounts** — the harness's pi-ai provider layer keeps OAuth credentials in its own credential store (with refresh) for providers that offer account sign-in, the ChatGPT-backed Codex provider among them.
- **API keys** — one per routed provider, below.
- **Local server** — a gateway route on localhost needs no key at all.

Run `director.py doctor` to see which sign-ins this machine currently holds.

### Native authentication

The native worker authenticates by route: `DIRECTOR_MODEL` selects another provider or a local server (keyless on localhost), a signed-in account uses the flow below, and by default it uses `DEEPSEEK_API_KEY` from the launching process. No key is needed for the non-native routes (handoff, worker port, attached CLI clients). To use a signed-in DeepSeek Harness desktop account for a new dsh job, run the following in the same PowerShell terminal before starting it.

```powershell
$env:DIRECTOR_DSH_AUTH='account'
python -B director.py doctor --native
```

A set `DIRECTOR_MODEL` route takes precedence over account mode. The account mode directs the pinned dsh credential provider to its standard user store and uses the `deepseek-account` model route. The adapter passes a file path. It never reads or copies the saved credential. Account access depends on the models and usage available on that sign-in. The doctor checks profile composition. Only a real request exercises model access. The mode is recorded at launch and reused for the same session. For future jobs restore the default with `$env:DIRECTOR_DSH_AUTH='environment'`. The separate Eve agent process authenticates on its own, with the key for whichever provider it is configured to use. See the [headless guidance](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.3.0-rc.2/packages/bundle/headless/README.md) and [account adapter](https://github.com/deepseek-ai/deepseek-harness/tree/dsh-v0.3.0-rc.2/packages/llm/llm-deepseek-account) inspected 15 December 2026.

Leave credentials out of briefs, source, MCP JSON and messages. With a funded real task and credentials, launch once. The native process runs in the foreground. Use a second terminal for status and steering.

```powershell
python -B director.py start orbit-01
python -B director.py status orbit-01
python -B director.py steer orbit-01 "Keep the silhouette. At contact the line splits for one frame. Return frames 58 to 62 before a full render."
```

### When the agent keeps reading

Run `python -B director.py next JOB`. A pending request comes first. During work, `inspect_progress` can flag three repeated calls, ten consecutive steps with only reading, bookkeeping or no tool calls, or five minutes without an event. Activity checks restart on resume. Token totals cover the full job. These are prompts for review. Director never stops the job automatically.

Look at the target diff, existing render counter and relay queue. If the frames are advancing, keep waiting. If the worker has drifted, name the exact project and next change. For example, *Open trace.js in the assigned project. Add the crest to surface() and connect control 04 in shell.html. Leave the launcher alone. If the shell fails to initialise, use native file tools and report which checks I must run.* Always run the recorded checks independently. An unavailable Windows shell does not justify changing the permission mode.

Use `resume JOB "specific repair"` after a stop or completion, with the same recorded session. A native soft steer writes the steering file, which the worker is instructed to reread. For a necessary native interruption use the foreground controls. On Linux, `watch`, `steer --hard` and `stop` use mdl. **Never start a second model job to check progress.** A zero process exit with no clean terminal event is ineligible.

## Give Grok Bot the same tools

Keep this directory beside `ops/model-delegate` or at a stable private path. The live Linux host was unavailable for installation. It already has its own OpenDesign and OpenMotion wiring according to the supervisor brief. Install the following additive overlay there between jobs. Use the host's own checkout and Python. Install the desired packs on that host if the workers need local documents.

```bash
python3 -B director.py doctor
python3 -B team_plugin.py --root /workspace/model-delegate
python3 -B team_plugin.py --root /workspace/model-delegate --install
```

The installer validates the combined profile with dsh before adding `config/dsh-director-max.patch.yml`. It leaves the headless base untouched. Director starts mdl with `--team` and selects `director-max` if installed, otherwise the existing `max` patch. For a running job use `attach` and a short steer. A supplement cannot retroactively enable a team's initial configuration. Keep the existing session. The [operating reference](README.md) lists exact launch, watch, answer, review and recovery commands.

## Choose a workflow

- **Site or Studio.** Set `--lane site`, `studio` or `mix` and give the exact preview route with `--url`. Look up the donor in OpenDesign. Keep one moving shape, live text or ASCII field continuous through the interaction. Use Geist, purposeful monochrome and one signal colour for public LCI work. Preserve the Carbon and Plex editing surface where the host requires it. Avoid cream, italic serifs, tiled feature boxes and gratuitous space imagery. Carry draft, focus and selection through a switch, drag, undo and reload.
- **Reference to film.** Use `--workflow reverse`. Measure an authorised film locally. Label the eye trace, direction, contact frame, occlusion, settle time and uninterrupted reading interval. Rebuild the motion as editable geometry, then compare it. The measurements do not synthesize missing layers.
- **HTML and motion graphics.** Use `hyperframes`. Preview one difficult join in the browser, then render the same timeline. Use actual source material for OpenMotion edits.
- **React components.** Use `remotion`. Give each scene an ID, dimensions, integer frame count and typed props. Keep the feature's stable ID across the live UI and the rendered scene. Use a connected composition for a scene with a separate clock. Render it alone and in its parent. Inspect the frames before, at and after the join.
- **Rust or two engines.** Choose `fframes` for the native example and `dual` for a HyperFrames / Remotion comparison. The three special lanes `demo04`, `odyssey` and `one-turn` carry project-specific timing and review requirements. Keep narration out of the 90-second master and reserve the narrated making-of for its own request.

A useful production chain for Laurentium is **original film → interactive site → recording of the real site → making-of**. Pass the accepted frame ledger, state transition and references forward. Use a new production job when the deliverable changes. Stay in the same job while repairing it.

## Render, reverse and compare

Run heavy exports one at a time on the RTX desktop. Use a fresh output name. If a worker shell times out, check the renderer PID, frame count and log first. The included studies are small enough to inspect frame by frame.

```powershell
python -B engines.py render hyperframes --out review/phase-hf.mp4
python -B engines.py render remotion --out review/phase-rm.mp4
python -B engines.py reverse review/phase-hf.mp4 --out review/parity --compare review/phase-rm.mp4
python -B engines.py reverse D:\render\out\demo-04-v2-desk.mp4 --out review/demo04
python -B footage.py shots D:\render\out\demo-04-v2-desk.mp4 review/cuts --threshold 10
python -B footage.py fframes inspect
python -B footage.py fframes render -o orbit.mp4
```

Open `REVIEW.md` and the image strips. On Demo-04, the cuts detector returned 13 candidates and the events detector labelled nine cuts. Inspect 719/720 and 855/856 at the original 30 fps. Check whether content remains readable after settling. For a matched pair with identical pixel format and clock, `python -B footage.py compare first.mp4 second.mp4 review/diff` produces a worst-frame sheet. For different pixel formats use the HyperFrames comparison above. Keep the original files.

To bring your own cue back into the live player, pass the downloaded path. The build validates the selection and writes fresh files under `.creative/ui`. Keep your saved JSON elsewhere.

```powershell
node ui/build.mjs "$HOME\Downloads\cue.json"
python -B engines.py render remotion --source .creative/ui/entry.tsx --composition DirectorCue --out review/my-cue.mp4
```

See [engines](ENGINES.md), [FFrames and media checks](FOOTAGE.md) and [UI integration](ui/README.md) for custom sources, dependencies and exact interfaces.

## The plugin and its MCP servers

The desktop's generated **`.state\director-plugin`** contains the manifest, a machine-local `.mcp.json` and three skills. Load that folder in a compatible plugin host. For an MCP-only host merge the `mcpServers` entries from `.state\director.mcp.json` by name. Prefer native Director's generated profile when using dsh. Register each server once. Running `python -B studio.py configure` regenerates local paths, without editing global client settings. Re-run `python -B connections.py` after an installation change.

| Server | First useful operation | Scope |
|---|---|---|
| `lci-director` | `studio_search`, then `studio_read` on one address | 14 tools for art direction, project routes, Foundry, skills, Eve, lessons and the ffmpeg-skill contract |
| `opendesign` | `search_catalog` then `read_catalog` | Read-only snapshot, 152 systems, 169 skills, 115 templates |
| `openmotion` | Read `openmotion://workflow/production/start` | Repository MCP, 34 tools and 81 resources (measured 2026-12-16; see MCP.md). Reuse its index of 291 templates and 104 skills. Check revision before editing |
| `eve-harness` | `eve_catalog` | Nine exposed tools in read-only mode with a separate store |
| `eve-mix` | `eve_search` | Nine tools in the installed Mix build. The schema for project exchange differs from Harness |
| `ffmpeg` | `probe` before any edit; `ffmpeg_contract` on `lci-director` for schemas | The installed ffmpeg-skill server with the full 41-tool set (`FFMPEG_SKILL_MCP_FULL=1`). The machine-readable contract (`scripts/_contract.py --json`) is surfaced as bounded slices through `lci-director`'s `ffmpeg_contract` tool |
| `context7` | `resolve-library-id`, then `query-docs` | Two hosted tools for current library documentation. Wired at home level in `~/.dsh/cordis.patch.yml` (keyless), so every dsh profile carries it; queries leave the machine |

The three plugin procedures are `director-studio` for general production, `film-reverse` for reference work and `eve-composition` for reusable interfaces and timelines. Only the public search operation needs to send a skills query off-machine, and Context7's documentation queries leave the machine by design. Use a generic keyword. Other upstream programs can still make network calls when run. See [connection details](MCP.md).

## Find skills and components

The desktop workbench has **60 choices**. The 13 skills listed by your Verstak paths are combined with 24 motion and media skills, 19 additional community and source packages, the FFrames guide and the three Director procedures. OpenMotion and OpenDesign use separate catalogues. The counts are specific to these installed snapshots and change with the checkout; measured 2026-12-16 (see [connection details](MCP.md)).

```powershell
python -B studio.py search "timing cut"
python -B studio.py read remotion-markup/connected-compositions.md
python -B studio.py read reverse-any-video/references/match.md
python -B studio.py read remocn/SKILL.md
python -B studio.py parts "ascii"
python -B studio.py styles "instrument"
python -B studio.py exchange "DataTable"
python -B studio.py find "remotion"
```

The first seven commands use local sources. The last explicitly queries skills.sh. For a new package use `node market.mjs stage owner/repo@skill FULL_COMMIT`. Review the returned directory, provenance, scripts and licence. `python -B catalog.py enable KEY` admits its content to the local catalogue. Rebuild the panel to update its index. A component recipe names a source. Inspect the implementation and its dependencies before adding it to a live scene. The [pack inventory](PACKS.md) lists the exact upstream scope. The registry is open-ended.

## What came from Hermes and Eve

**Hermes.** Director uses actual MIT-licensed catalogue entries and BM25 ranking functions in `hermes_rank.py`. The local adapter handles Unicode, narrows the query to available terms and applies it both to installed skill descriptions and to lessons from the same lane. Long references stay on disk. Attribution and the upstream notice travel with the code.

**Eve.** Director loads your pre-existing [Eve Harness SDK](https://verstak-eve-harness.vercel.app/harness/eve-kit.zip) and [Verstak Mix source](https://github.com/laurentium-cultural-industries/verstak/tree/6ac730079558d3fe45bdfec5e2719124d7f9f113/tools/eve). Its 22 templates, 310 styles, 5,491 part recipes and 618 export occurrences come from the installed SDK inventory. A recipe can refer to an existing implementation more than once. The software-factory flow inherits convention recall from memory-agent and adds an independent visual critique and a lesson decision. The native Eve tool, Harness extension and Mix tool accept the same cue. The UI SDK supplies the search scoring and controls. Remotion uses the cue's ordered features and frame clock.

**Together.** A search finds a suitable procedure, Eve assembles the job from real parts, the dsh team builds it, and the supervisor decides what belongs in future briefs. The next retrieval can include an approved fix. The local system changes what agents read and do. DeepSeek's model weights remain unchanged.

## Review, steer and learn

| Signal | Supervisor action |
|---|---|
| Frames advance even though the shell went quiet | Let it run. Track the same process. |
| Repeated calls with unchanged evidence or ten implementation steps with no meaningful edit | Soft steer with one observed defect, a boundary and a requested artifact. |
| An earlier steer was ignored and a duplicate process is still consuming resources | Use mdl hard steering after checking the process. Preserve the session ID. |
| Unsafe action, wrong tree or out-of-scope publication | Stop, isolate effects and inspect the diff. |
| Tool says done, exit is zero, final event or fresh result absent | Keep the job open. Inspect the latest cycle before resuming. |

Run `director.py next JOB` and rerun each registered gate against the current revision. Open the real movie or deployment and the diff. Check audio, mobile, keyboard and reduced motion where applicable. Record `revise` with one precise observation, then `resume` the same team. Record `accept` only with the latest hashes and what you personally opened. A request for Gmail, Drive, X, voice, hosted media or another connector gets one stable request ID and one receipt. Batch independent items and reconcile a previous result before repeating a side effect.

**Self-improvement** takes two real jobs. Record a rejection and an accepted repair. Draft one rule with one exception using `director.py lesson`. Stage it with `learn.py stage`. Put its trial file into a different same-lane job's `--context` before launch. A first-review acceptance, unchanged evidence and a checked exception are required for `learn.py approve`. A new brief can include up to two relevant approved rules with exceptions in a single 1,024-byte supplement. `learn.py rollback` removes a bad rule from future retrieval and keeps the audit history.

For example, try “Keep the HUD motionless for the final reading interval” on a separate explainer. Its exception might be an intentional live timecode. Check both. Track first-review rejection, gate passes, time to the first usable slice, wall time, cache share and cost from actual logs. Keep a changed global skill or profile in its own Git-reviewed maintenance job. See [learning commands](LEARNING.md).

## Reinstall and troubleshoot

The render desktop is installed. On a fresh Windows host follow [installation](INSTALL.md). Use [observed results](VALIDATION.md) to distinguish tested paths from remaining environment requirements.

- A failed skill digest means the selected source changed. Review the diff and rebuild the cue. Do not silently rewrite an existing job.
- A server missing from the generated JSON needs its local dependency tree. Rebuild the relevant layer, run configure, then check connections.
- A wrong preview route is a failed handoff even if the HTTP response succeeded. Resolve the editor path and revision before measuring.
- If a renderer created a file and returned an error, keep both logs. Check complete decoding, duration and hash. Never convert a failed process into a passed gate on the strength of file existence.

## Source record

Checked on 15 December 2026. Local outcomes are recorded in [validation](VALIDATION.md). Project, Notion and Vercel references are in the [operating reference](README.md). Component, rendering and learning pages above give individual pins and dates.

- DeepSeek [14 December release](https://api-docs.deepseek.com/news/news261214/), [pricing and model names](https://api-docs.deepseek.com/quick_start/pricing/), [dsh rc.2 release](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.3.0-rc.2) and [agent team design](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.3.0-rc.2/docs/subsystems/agent-team.md).
- Nous Research [Hermes ranking implementation](https://github.com/NousResearch/hermes-agent/blob/db2ebb47bf76cb6978d3e021c7d4fadce6a1bcf0/tools/tool_search_catalog.py#L118-L208) and [licence](https://github.com/NousResearch/hermes-agent/blob/db2ebb47bf76cb6978d3e021c7d4fadce6a1bcf0/LICENSE).
- Vercel [skills SDK](https://github.com/vercel-labs/skills/blob/main/docs/api.md), [Eve](https://eve.dev/docs), [UI SDK](https://ui-sdk.dev/docs/react) and [Remotion Player](https://www.remotion.dev/docs/player/player).
