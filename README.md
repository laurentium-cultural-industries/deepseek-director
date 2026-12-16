# DeepSeek Director 3

Move one idea from an interactive site into a frame-accurate film. Pick a design system, select a skill, brief an agent team and review the actual output.

**What this is.** Director is an agent harness, not a human-facing app: a client that an agent drives — Muse, GPT, Claude, or any routed model — while a person supervises, reviews and accepts. It is a fork and modification of the open-source [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (dsh, pinned 0.3.0-rc.2). The driving agent works through delegated subagents, the worker port, an attached CLI client, or a native dsh team. **It does not require an API key**: sign in with an account instead — ChatGPT (via the Codex CLI), a DeepSeek Harness account, or a provider account held in the harness's OAuth credential store — or use a key for any routed provider, or a keyless local server. It runs on Linux, Windows and macOS.

**[Download the private release](https://github.com/laurentium-cultural-industries/deepseek-director/releases/latest)** · [Eve editor](EVE.md) · [User guide](GUIDE.md) · [Installation](INSTALL.md) · [Creative tools](MCP.md) · [Skills](PACKS.md) · [Rendering](ENGINES.md) · [Learning](LEARNING.md)

## Choose a worker

[Preview automatic selection](AGENT-TOOLS.md#choose-a-worker-automatically) with a list of allowed workers or Codex models. The local supervisor uses first reviews from the same kind of job. It can run one Codex turn and the structural check, then stop for review.

## Review a film

[Open Director](https://laurentium-director.vercel.app) · [Download Director.html](https://laurentium-director.vercel.app/Director.html) · [Watch Unison](studies/unison/Unison-Preview.mp4) · [Compare the two Unison cuts](studies/unison/Unison-Review.html) · [Source and run notes](studies/unison)

Choose **Review a film**, open an H.264 MP4 and pin up to eight notes. **Compare revision** checks the clock and dimensions before pairing the stills. **Save agent HTML** packages the selected frames and instructions for another agent. Open that file locally to see both cuts. The movie stays on your machine.

## Director 3.3 · Loom

[Open Director](https://laurentium-director.vercel.app) · [Download the HTML](https://laurentium-director.vercel.app/Director.html) · [Give it to an agent](https://laurentium-director.vercel.app/agent.md) · [Connect your agent](AGENT-TOOLS.md) · [Inspect the run](studies/loom)

Plan a cut, save an assignment or send a precise frame note. Use **Open-Director-Codex.cmd** to bring the local worker tools into a dedicated Codex session. Agents from other providers can take the same job over stdio. Inspect the output and own the final call. The new outcomes report shows which approved lessons returned and how those jobs fared.

## Director 3.2 · Folio

**[Watch Folio](https://github.com/laurentium-cultural-industries/deepseek-director/releases/download/v3.2.0/Folio.mp4)** · [Rebuild the film and score](studies/folio) · [Run an existing agent](HANDOFF.md) · [Review a film](CONTINUITY.md)

Director now supports a worker you already have in a shared worktree. In this release two Codex agents made the 24-second film and its music. DeepSeek Flash wrote the thumbnail selector for the offline review page. A separate Codex job built the draggable loop comparison. The supervisor assembled the player and tested both components.

Download Folio-Review.html alongside the movie. Scrub to a frame, add a short correction and save the notes. Director checks the movie hash before routing the correction. Native and handoff jobs now reread only the latest correction. A learning candidate needs a changed deliverable after rejection.

## Director 3.1 · Iris

Open **Iris.html** in the [release](https://github.com/laurentium-cultural-industries/deepseek-director/releases/latest). Press 1, 2 or 3 to change the finish and drag the timeline to inspect the motion. The [original DeepSeek code and run measurements](studies/iris) accompany the film.

For one file use [Focus](FOCUS.md). For a complete project use **Prepare job** in the installed editor. In both paths automatic recall is limited to two approved rules with exceptions and 1,024 UTF-8 bytes in total. The [memory guide](LEARNING.md) explains approval and rollback.

## Earlier studies

Open **Tide.html** from [Releases](https://github.com/laurentium-cultural-industries/deepseek-director/releases/latest). Choose 04 and press Replay. The motion becomes the selected control. The earlier [Trace](studies/trace) includes the renderer for the original three studies. [Tide](studies/tide) adds a fourth, with its own mobile and timing checks.

## Quick start

| What you want | Start here |
|---|---|
| Explore the interface | Download **Director-Eve.html** from Releases and open it in a browser. Select a template, open **Designs**, switch systems, and select **Motion preview**. |
| Run the installed editor | Double-click `Open-Director.cmd` in the existing Windows installation. Select **Prepare job** for a reviewable brief. |
| Use a desktop dsh sign-in | In the launch terminal set `$env:DIRECTOR_DSH_AUTH='account'` before starting a new native job. See [authentication](GUIDE.md#native-authentication). |
| Run a separate Eve agent | Start `Start-Eve.cmd` with the provider key for its configured route supplied by the terminal. Eve sessions and dsh teams have separate authentication. |
| Develop Director | Clone this repository, run `python -B -m unittest discover` at its root and follow [INSTALL.md](INSTALL.md) for the workstation dependencies. |

This repository is the source of record. Its first four commits preserve the Director subtree from [Motion Foundry](https://github.com/laurentium-cultural-industries/motion-foundry/tree/fa52995cde70150487aab289f798a0e5cd134b29/ops/deepseek-director). The native supervisor and portable editor run independently of the Foundry repository. Foundry remains an optional source of production references and the home of the Linux `mdl` wrapper. Rebuilding the full editor uses the separate private Verstak checkout.

## Supervisor reference

**A production harness for Laurentium design and motion • 15 December 2026**

Start with the output. On the render desktop open `D:\LCI-Render\DeepSeek-Director\examples\Director.html` in Edge. The independent HTML export contains 16 Axis captures and 122 actual Demo-04 frames. Use left and right, select a breakpoint or scene, zoom, note the problem and copy a steer. Draft notes live in memory. Copy them before closing. Nothing is sent.

On the Grok machine, keep this directory together beside `ops/model-delegate` or put it anywhere readable. Read [SKILL.md](SKILL.md) as the supervising bot's runbook. The live wrapper still owns sessions, relays and permissions. On the RTX machine a separate native profile can run without the wrapper. Choose **one host and one backend per job**. Move evidence between hosts via the existing supervisor relay. No new daemon, connector credentials or public deployment.

## First run

The existing Windows installation is in `D:\LCI-Render\DeepSeek-Director`. It has a local dsh 0.3.0-rc.2 and Node 24.22.3. The desktop GUI and user profile are untouched. The original two review drafts and the new ribbon-film Eve assembly are available there.

```powershell
cd D:\LCI-Render\DeepSeek-Director
python -B director.py doctor --native
python -B director.py next axis-phone-review
python -B director.py next demo04-review
python -B library_index.py koi --sheet examples\koi-review.jpg
```

- **Axis phone review** starts with real measurements from the public portfolio. The source worktree was on a different revision from the Vercel deployment. Match the target before editing. Use a fresh job in the intended worktree if necessary.
- **Demo-04 review** asks for a readable HUD, an exact end-card hold measurement and two independent renders. The supplied board contains the first render only. Treat repeatability as open. If the original job is still tracked in mdl, attach it there instead of starting the desktop draft.
- No model job runs on init, attach, doctor, next, inspect, search or board creation. Native execution takes its route from `DIRECTOR_MODEL` (another provider, or a local server — keyless on localhost), a signed-in desktop account (`DIRECTOR_DSH_AUTH=account`), or the `DEEPSEEK_API_KEY` environment variable by default; a set `DIRECTOR_MODEL` takes precedence over account mode. No key is required for supervision, handoffs or the worker port. Never paste a key into a brief, report, command argument or source file.
- For another Windows x64 machine install Python 3.10+, Git, npm, Edge, FFmpeg and ffprobe. Run `setup.cmd` for pinned local Node, dsh and Playwright. Install Pillow for film and sheet generation with `python -m pip install Pillow==12.3.0` in the Python environment you use. Use the same interpreter for doctor and jobs. The render desktop already had Pillow, FFmpeg, Edge and Playwright from Verstak. The setup command is for fresh installations.
- The Linux mdl controller needs Python 3.10+, Git and the existing box installation. No extra Python packages for supervision. Run `python3 -B director.py doctor`. Set `LCI_FOUNDRY` to the actual Motion Foundry root if auto-discovery misses it. `DIRECTOR_STATE` sets a private durable state directory outside the target worktree. Keep it stable between invocations. `LCI_MDL` and `LCI_RUNS` may point the adapter at another matching wrapper installation. The backed-up shell script itself uses absolute paths.

## Give Grok one real job

Run in this directory on the Linux box. Set `VERSTAK_ROOT` to the intended worktree and `PREVIEW_URL` to the exact route of the pinned preview. For long tasks pass `--context file.md` containing the approved constraints, file boundaries, positive and negative references and the acceptance steps. Gate strings are split into arguments. JSON arrays are also accepted. No shell operators. Register the real project gates at creation.

```bash
python3 -B director.py init switch-01 --lane mix --cwd "$VERSTAK_ROOT" \
  --url "$PREVIEW_URL" --find "glass depth" \
  --task "Swap the selected record across two systems, keep the draft, resize, undo, reload and prove the state survives." \
  --cause "A screenshot can hide a remounted editor. Track the selected record ID and input focus." \
  --require "studio=pnpm --filter verstak-studio check" \
  --require "diff=git diff --check"
python3 -B director.py next switch-01
```

Open the brief at the returned path. Then, for an authorised real build, issue the following commands.

```bash
python3 -B director.py start switch-01
python3 -B director.py watch --stall 5 switch-01
python3 -B director.py next switch-01
python3 -B director.py status switch-01
```

Run **one** watch process across live IDs. Re-arm after each alert. If a job already exists in mdl, replace `init` with `attach`, omit `--cwd` and use the exact job ID. This creates only a supervisor supplement. Deliver any changed instruction with a steer. For ad hoc telemetry without adoption use `python3 -B director.py inspect /workspace/model-delegate/runs/JOB`.

```bash
python3 -B director.py answer switch-01 3 receipt.json
python3 -B director.py steer switch-01 "390px / filter row. Preserve the graphic. Expand hit areas to 44px, then show focus and Back on the same record."
python3 -B director.py steer switch-01 --hard "Cancel duplicate rendering. Keep the current worktree and compare the existing frame counters first."
python3 -B director.py resume switch-01 "Keep the chosen palette. Repair only the focus return and repeat the same interaction."
```

These are alternatives for distinct situations. A hard steer invokes mdl's stop and resume on the same session. Use `stop` for an unsafe direction. The wrapped Linux installation uses the existing full-access, auto-approval policy. Only use trusted worktrees and review incoming commands independently. For a dead PID with stale running status, reconcile the actual wrapper state before resuming. Never remove a lock until you have confirmed the operation ended and checked the run directory.

### How jobs are routed

| Lane | Production decision | Required visual evidence |
|---|---|---|
| `site` | Real journey and a deliberate phone composition | Web report for the named URL |
| `studio` | Carbon / Plex shell, UI SDK boundaries and AgentBridge state | Web report plus actual state walkthrough |
| `mix` | Name donors, locks and seed. Preserve record, draft, font and geometry across swaps | Web report and saved recipe reopened |
| `motion` | Original work, seeded frame clock and defined physical behaviour | `free` film proof, add `--repeat` to require comparison |
| `demo04` | 900 frames, no audio, inspect HUD and end card | Wide proof and second independent render |
| `one-turn` | 2,700 frames per cut, stereo, last 60 picture frames frozen | Wide, tall and square proofs |
| `odyssey` | 24 seconds at 60 fps, check renderer parity | Wide proof. Compare the two engines visually |
| `code` / `improve` | Reproduction and neighbouring case, or scoped learning | Diff and configured gate receipts |

Native mode uses `init ... --engine native` and runs in the foreground with an isolated home, workspace-write plus its job output directory, and the read-only `lci-director` MCP server. The Director server now offers twelve tools. OpenDesign, OpenMotion and both Eve servers are connected when installed. Scope their actions to the brief. The profile sets Flash, high effort in focused jobs or max in team jobs, teams, seven children and one child level; a `DIRECTOR_MODEL` route to another provider or a local gateway omits the effort field on the session model, focused or not. A set `DIRECTOR_MODEL` route takes precedence over `DIRECTOR_DSH_AUTH=account`. Run `status` or soft `steer` in a second terminal. Interrupt the foreground process if necessary and `resume` the same recorded ID. Use [native watch](WATCH.md) for desktop jobs. Use mdl for hard steering, harness diff and live self-modification. The existing mdl team and max patches are used as installed. Its `--model` field is metadata in the inspected wrapper, so verify the effective provider when switching models. The optional team_plugin.py installer adds a separate mdl overlay. The mdl brief also supplies a local catalogue lookup command.

### Relay

Use one numbered JSON request per unit of external work. Batch independent references in `args`. Include a stable request ID and the exact revision, cwd, assets, cut, render settings and output locations. A render acknowledgement can contain a process ID, log location and next checkpoint. Use a new status request linked to the original ID if needed. Before repeating a paid or externally visible action, look up the connector receipt. Answer the same number once. Keep independent work moving while the wrapper polls. `answer` checks the local response slot. External idempotency belongs to the supervisor. Example successful tool response

```json
{"request_id":"cut-04/r2/wide","status":"ready","artifacts":["evidence/wide/proof.json","evidence/wide/render.mp4"]}
```

## Inspect and decide

Run captures on the rendering host. Give each pass a fresh output directory. For site checks, substitute the pinned preview URL. The public alias here reproduces the initial Axis review.

```powershell
node web.cjs https://verstak-studio-teal.vercel.app/ --out examples\axis-r2
python -B proof.py D:\render\out\demo-04-v2-desk.mp4 --preset demo04 --compare D:\render\out\second-independent-render.mp4 --out examples\film-r2
python -B board.py --web examples\axis-r2\web.json --film examples\film-r2\proof.json --out examples\round-2.html
```

The second path is a placeholder for a real second render. Omit `--compare` for a first inspection. The board works with either input alone. For ONE TURN repeat `--preset one-turn --cut wide` with `tall` and `square`. Generic `--preset free` checks decodability and extracts frames. Add project-specific format and timing checks for free work.

- `web.cjs` opens fresh anonymous Edge contexts. Optional `--selector CSS` adds hover and focus captures for a visible interactive element. Without it, there are 12 initial and four reduced-motion views. These are first-viewport captures. Colour preferences do not force the site's theme toggle. The contrast check is a heuristic for simple backgrounds. Visually inspect flagged elements, transparent layers, full-page states, a real phone and transitions. Use the repo's own `node bin/verstak gates URL --job ID --out DIR` in the Verstak root as appropriate. Film moving pages, open the strip and write your own verdict. A login wall, unsuitable redirect or the wrong product is a failed handoff.
- `proof.py` decodes the film, stores ordered hashes and timestamps in `frames.tsv` and exports phone stills and scene sheets. Comparison covers decoded video and timing. Recheck the sound separately. The ONE TURN loudness gate allows ±1 LU around −14 LUFS. Its exact hold test can expose codec variation. Compare same-mode lossless renders before assigning a cause. Observe the designed black frame at 345. Preserve the 75-piece roster if the plan locks it, even when the current catalogue is larger.
- Bring the entire report directory and original movie to the reviewing machine. Check revision, render provenance and clock alignment. Gate and review run against a local Git worktree. Keep evidence outside the worktree or ignored. Bind the review to the actual deployment and commit in the note. A URL alone cannot prove which code was deployed.

After the latest run completes, repeat the registered command arguments exactly. `next` returns the outstanding argument lists. The supervisor supplies commands directly. Director never evaluates gate commands embedded in tool output. Gate logs can contain application output. Keep them local.

```bash
python3 -B director.py gate switch-01 studio -- pnpm --filter verstak-studio check
python3 -B director.py gate switch-01 diff -- git diff --check
python3 -B director.py review switch-01 revise --reviewer Grok --note "At 390px, Back clears the draft. Retain the record ID and rerun the same input."
```

After the repair, re-run the gates. Only after opening the result and inspecting the deployed revision, use the following form with your own observation.

```bash
python3 -B director.py review switch-01 accept --reviewer Grok --opened \
  --note "$ACTUAL_OBSERVATION_AND_REVISION" --web /evidence/latest/web.json
```

For films replace `--web FILE` with `--film PROOF_JSON ORIGINAL_MOVIE` for each required cut. Accepting a code change requires opening the actual diff. `eligible` describes the latest terminal record. Acceptance additionally requires supervisor gate receipts, current tree, unchanged evidence and a named observation. Receipts bind to session, cycle, event log, result, Git HEAD and modified or untracked files. An edited log, changed worktree, mismatched movie, nonzero gate or evidence created before the latest launch blocks acceptance. A historical review is a snapshot. Local receipts provide an audit trail. They can be altered by someone with write access. Keep supervisor state under separate ownership where possible.

## Improve without losing the session

Use `lesson JOB --cause TEXT --fix TEXT --rule TEXT --counterexample TEXT` after rejection and subsequent acceptance. It drafts a local candidate with receipt hashes. Reconcile it with the Foundry lesson format before import. Test the changed rule on the next matching real job and a contrasting job. Compare acceptance on first review, repeated defects, time to first usable frame, lead input hit share, total elapsed time and provider cost from actual logs. Keep missing values unknown. Keep a rule only if it corrects the target case and preserves the holdout. Store visual or motion rules in a narrow skill. Reserve global changes for invariant working rules.

For an authorised shared change, use a separate `improve` job with `--selfmod` on mdl between production jobs. Inspect `director.py diff JOB` and validate the effective configuration. Review the exact pre/post Git range before using the original `mdl rollback JOB`. Overlapping snapshots can include other work. Never auto-revert a shared range. Keep the tool list, prompt prefix and skill catalogue stable while the team is live.

## A connected production sequence

1. **Film** — lock the shot plan and rights, render the approved cut and record a frame ledger. Keep the original title motion and seed.
2. **Site** — use those real shots as sources. Translate a single physical gesture into scrubbing or selection. Give keyboard and reduced-motion users a complete static path.
3. **Film of the site** — capture a real interaction on the pinned revision. Show state before, action, response and persistence. Replace any staged cursor with the actual event timing.
4. **Making-of** — use the source ledger, diffs, failed cuts and accepted captures. Put Hyperlexi narration here if requested, with a separate authorised voice relay. Never insert it into the silent or no-VO master. Each stage consumes the preceding approved artifact. Keep iterating in the same job when the deliverable has not changed.

## Validation and source map

Test locally with `python -B -m unittest discover` and `node test-web.cjs`. The browser fixtures use loopback and temporary test pages. The model lifecycle test uses a local emulator. Read [VALIDATION.md](VALIDATION.md) for observed results and limitations.

Sources below were read on **15 December 2026**. Project rules take precedence over generic taste defaults. The Vercel alias list is dated and must be refreshed against the actual deployment.

- [Motion Foundry and mdl snapshot](https://github.com/laurentium-cultural-industries/motion-foundry/tree/bd5cde9a8e8f1347d71c0a67c545fef72ddb49a4/ops/model-delegate) · [standing direction](https://github.com/laurentium-cultural-industries/motion-foundry/blob/bd5cde9a8e8f1347d71c0a67c545fef72ddb49a4/knowledge/lexi-rules.md) · [ONE TURN plan on its own revision](https://github.com/laurentium-cultural-industries/motion-foundry/blob/889ae0a3380deda8f27da638e19c1905cfdf3d3e/films/film-90s/PLAN.md).
- [Verstak onboarding](https://github.com/laurentium-cultural-industries/verstak/blob/6ac730079558d3fe45bdfec5e2719124d7f9f113/AGENTS.md) · [Studio reference](https://github.com/laurentium-cultural-industries/verstak/blob/6ac730079558d3fe45bdfec5e2719124d7f9f113/docs/STUDIO-REFERENCE.md) · [project gates](https://github.com/laurentium-cultural-industries/verstak/blob/6ac730079558d3fe45bdfec5e2719124d7f9f113/tools/door/gates.mjs) · [Vercel routes](projects.json).
- [Notion production workflow](https://app.notion.com/p/435508d0c4cb81adacfbe0d6991cdf25) · [reference research](https://app.notion.com/p/435508d0c4cb8125bf37df3b860e2511) · [composition](https://app.notion.com/p/435508d0c4cb81199ea2c6917f65ab79) · [interaction review](https://app.notion.com/p/435508d0c4cb810280e5c4c943d8a863) · [motion](https://app.notion.com/p/435508d0c4cb8197b4cdebf7d67f0d92) · [Demo-04 handoff](https://app.notion.com/p/437508d0c4cb8160a0a7c4adda1b72a5).
- [Official dsh rc.2 release](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.3.0-rc.2) · [headless stream source](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.3.0-rc.2/packages/bundle/headless/src/json-stream.ts) · [native teams](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.3.0-rc.2/docs/subsystems/agent-team.md).
