# Use Director with an agent

[Open Director](https://director-agent-tools.funnyhistory.chatgpt.site) · [A real run](studies/loom) · [Full team workflow](GUIDE.md) · [Learning](LEARNING.md)

## Send a job as one file

Open the [public toolkit](https://laurentium-director.vercel.app) and choose **Brief an agent**. Fill in the assignment and choose **Save HTML with job**. Anyone receiving the file can read that brief near the top, even without a browser. **Download HTML** makes a blank copy. **Save job.json** produces just the data. The offline page includes window.Director and registers the three actions in browsers that support WebMCP. The host model, credentials and local runtime remain separate.

## Three ways in

| Environment | What it can do |
|---|---|
| ChatGPT with the private Director app | Build a job, a beat-aligned timeline or short notes for a specific movie. The same three forms work offline in Loom.html. No desktop account or project files are exposed. |
| A worker that speaks local MCP | Start one file, read a correction, submit source and run a fixed structural check. The host agent supplies the intelligence. |
| A supervisor on the work machine | Use Director's CLI for the actual worktree, team runs, custom checks, connectors, media review and learning. Keep control of credentials, scope and publication here. |

The model can be the agent already in the conversation. DeepSeek is optional. A worker that can only chat needs a supervising host to carry its output. No protocol gives a model additional accounts, hardware, provider context or access by itself.

## Ask in ChatGPT

> Use Director to plan a 30 fps, 8 second spot at 120 BPM. Reveal for 4 beats, split for 8, return for 4. Give one motion worker an offline HTML target and keep each cut on an exact frame.

The three tools are `director_cut_plan`, `director_brief` and `director_frame_notes`. The planner rounds absolute boundaries and uses exclusive ends. The notes carry a SHA-256 and a decoded frame count. At review the desktop reconstructs the message from the notes and compares the file and count locally. See [screening](CONTINUITY.md). A movie cannot be identified by its name alone.

## Let the current agent work

**Windows** — Open `Open-Director-Codex.cmd` from the installed Director folder. This runs Codex with Director added for that session. It leaves your other profiles alone. `python -B agent.py codex --check` checks the CLI configuration without launching an inference. Codex sign-in and usage are separate.

**Desktop plugin** — Director-Plugin.zip in the private release targets the configured Windows installation. It includes the local worker tools alongside the five creative servers. Extract it into a fresh folder for a compatible plugin host. A second workstation should generate paths locally with `python -B studio.py configure` after setting up the source. Choose a single connection per host to avoid duplicate tools.

**Another client** — Use the entry from `python -B agent.py config` in the client's stdio MCP configuration. For clients which only need a command, use Python, -B, the absolute path of agent.py and serve. Set DIRECTOR_AGENT_ROOT for the new job directories and DIRECTOR_STATE for the controller's separate state root. Use separate roots per trust boundary. A local client with access to this endpoint can see jobs in its namespace. The name of a worker is a label. Protect those folders and use a trusted host.

The local tools are deliberately narrow. Each new assignment gets an empty Git repository. No existing project is overwritten. The controller accepts a top-level js, mjs, cjs, py, html, json or svg file, up to 512 KiB, and a code or motion lane. No arbitrary command, approval, model launch, publication, or memory mutation is exposed. Structural checks parse the source. HTML checks explicit html, title and body elements. Always run the relevant browser, renderer and behaviour tests separately. Treat generated files as untrusted until inspected. This tool boundary cannot restrict other tools the host separately grants.

Use `director_start` with a packet, then `director_next` for an edit token. Submit the entire source and a short note through `director_deliver`. An edit, resume or changed correction invalidates an old token. A host that edited the file itself should read a fresh token and omit the source. Use `director_check` for the fixed gate. [Worker instructions](plugin/skills/director-worker/SKILL.md) cover the exact sequence.

## Supervise over MCP

A supervising host without a shell can run the review loop through a second stdio entry, `python -B agent.py serve --supervisor`. It serves only director_init, director_status, director_gate, director_review and director_resume. The worker entry keeps the four worker actions. Give each host only the entry for its role.

```json
{"mcpServers":{"director-supervisor":{"command":"python","args":["-B","C:\\Director\\agent.py","serve","--supervisor"],
 "env":{"DIRECTOR_STATE":"C:\\Director-state","DIRECTOR_ROOTS":"D:\\LCI-Render","DIRECTOR_GATE_FILE":"D:\\LCI-Render\\approved-gates.json"}}}}
```

- DIRECTOR_ROOTS lists the folders that path arguments may name, separated like PATH. With it unset every path is refused.
- DIRECTOR_GATE_FILE maps a gate name to its exact argument list, such as {"test":["node","--test"]}. director_init records approved gates by name. director_gate runs a recorded gate only while the file still lists the same list. The fixed structural check of a worker-port job needs no entry.
- A gate runs in a child process with only PATH, HOME, locale and temp variables, and stops after 900 s. Service keys in the server's environment stay out of worker-edited code.
- director_init opens handoff jobs only. Native and mdl launches, steering, lessons and proof capture stay on the CLI. Accept still needs opened true and any web or film proof the lane requires.

[studies/supervisor/rpc_proof.py](studies/supervisor/rpc_proof.py) starts the server and shows one allowed and one refused call.

## Use an external worker or run Codex directly

On a trusted machine with Git, Python 3.12+ and Node, this prepares a real assignment without any model request.

```powershell
python -B agent.py start studies/loom/Prism.json
python -B director.py next prism-study
```

The supervisor can return the assigned path and brief to an existing agent. For an existing project use [handoffs](HANDOFF.md) with an explicit directory and declared test commands. The full native dsh team path works separately. For automatic Codex execution, use a trusted packet with worker set to codex, or a started handoff with that worker.

```powershell
python -B codex_worker.py JOB
python -B director.py next JOB
```

The second route uses the installed Codex CLI and consumes that account's usage. The driver requests workspace-write. It checks the assigned file, other tracked and non-ignored changes, thread identity, completion and the final report. Use a dedicated worktree. This check cannot see an external action or every ignored file. On failure inspect JOB/codex/turn-N.json and the worktree. It never silently retries a paid turn. If a thread was recorded, stop the outstanding handoff and resume the same job with a correction before running the driver again. A missing thread requires operator investigation. Avoid concurrent manual and driver writes. Tests cover protocol fixtures and session configuration. The Loom run used the current agent through stdio.

## Review and learning

The worker's end state is a submission. As supervisor inspect the output. For revisions use `director.py review JOB revise --reviewer NAME --note "what failed"` followed by `director.py resume JOB "one correction"`. Rerun gates on the new delivery. See [film review](CONTINUITY.md) and [handoffs](HANDOFF.md) for acceptance. A motion source alone is insufficient for film approval.

Run `python -B outcomes.py --lane code` for prepared, exposed and first-review counts. This shows which rules were present, without claiming that a rule caused an outcome. A named reviewer can record a specific problem after a rejected first review with `python -B outcomes.py attribute JOB LESSON --reviewer NAME --note "what the rule broke"`. Two such distinct jobs and sessions under the same approval pause the rule for future jobs. The reviewer name is a local attestation. Reapproval requires a fresh holdout. One explicit rollback also works.

Run `python -B learn.py index` to rebuild a disposable index for an existing vault. New approvals refresh it. The index uses term hashes and manifest metadata. It still checks file metadata for each lesson and rechecks evidence on a match. Benchmarks count reads, not latency. Memory is scoped by lane and state root. Keep the sensitive evidence local. Across agents, only approved, relevant pairs enter fresh briefs. One active correction is capped separately at 1,024 UTF-8 bytes. These limits do not bound the provider's own context.

## Send a frame to your worker

Open **Review a film**. Drop an H.264 MP4 into the viewer, pause, step with the arrow keys or type a frame number and choose **Pin**. Export the selected stills and instructions with **Save agent HTML**. The recipient can read the [review fields](studies/loom/agent.md) without running the page. **Save notes.json** retains compatibility with screening.py. For a second cut, choose **Compare revision**. Compare only matching frame clocks and dimensions.

Use a browser with H.264 WebCodecs support. The local viewer reads one unfragmented AVC1 track up to 192 MiB and 250,000 frames. For complex edit lists, rotation metadata and unsupported media use the [desktop review](CONTINUITY.md). A film hash binds a correction to the original cut. Stills are for inspection. Keep the full-resolution films and editable sources available to whoever will make the changes.

## Choose a worker automatically

Use **Brief an agent**, enter **auto** as the worker and save job.json. Run the following from the Director folder. The first command only previews the ranking. The second prepares the selected worktree and brief.

~~~sh
python -B dispatch.py job.json --candidate codex --candidate animator
python -B dispatch.py job.json --candidate codex --candidate animator --start
~~~

To compare two installed Codex model choices, replace MODEL_A and MODEL_B with the model IDs available in your CLI. Run this on a fresh packet. Only run a trusted assignment. Each CLI turn can consume usage.

~~~sh
python -B dispatch.py job.json --candidate codex:MODEL_A --candidate codex:MODEL_B --run
~~~

- Candidates come from your command. A named worker in a packet stays fixed. A job keeps its first selection across corrections. Include that candidate when continuing the job.
- With **--run**, a selected Codex CLI worker gets one turn followed by the fixed structural check. If an external worker wins, its handoff waits for the corresponding agent to call director_next and director_deliver. Run the same dispatch command again to check a submitted file. No automatic retries or publishing occur.
- Director uses first reviews from the same lane and local state folder. Each worker or named Codex model starts at 0.5. Its score is (accepted + 1) / (accepted + revised + 2). Ties use command order. A delivered file with no review does not move the score. A score describes this local review history. Different assignments may have very different difficulty.
- Workers using one trusted state directory receive the same eligible approved lessons. A reviewer still inspects the work, records the outcome and decides which lessons to approve. Model weights stay unchanged.

Only the local supervisor CLI runs dispatch. An HTML attachment cannot start a model. Worker labels identify local routes, and do not log you into an outside provider.
