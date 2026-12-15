# Director 3 · Eve on the render desktop

15 December 2026 · Laurentium

## Make a film and site share one movement

Open **Open-Director.cmd** in `D:\LCI-Render\DeepSeek-Director`. Leave the terminal open while using the editor. It opens a private browser tab on the workstation. Close the terminal when finished. A model key is optional for editing, exporting and preparing jobs.

1. Select **Coding Agent**. Name the piece *One continuous trace*. Enter *A line sweeps through the last shot, slows for six frames, then becomes the underline of the selected item on the site. Keep the same record and screen position. Show the join on a phone.*
2. In **Designs**, try УДАР and Swiss. Use the World atlas for alternatives. The original editor swaps composition, typography, illustration and colour. Change the design while keeping your text, selected recipes and steps. The light/dark control changes your view. The stored system stays intact.
3. Add a component recipe in **Project**. In **Workflow**, specify the incoming state, contact frame, outgoing state and evidence. Put the reference filename, key frame and one thing to avoid in **Handoff notes**. A useful constraint is *Keep the active baseline stationary. No fade through black.*
4. Choose **eve-composition** for a UI sequence or **reverse-any-video** for a reference study. **Motion preview** plays the template features at 30 fps. Supported six-digit palette tokens follow the selected style. The animation represents timing and colour. A final scene still needs its own code, assets and review. The preview's own skill and timing adjustments are local to that player. Press **Save cue** inside it to retain them. The outer **Handoff** and **Prepare job** use the strip selection and the standard timing.
5. Save a revision. Use **History** to restore an earlier version or duplicate a project before exploring another cut. **Build** compiles the local worksheet and files. **Download build** exports them. Building also records a revision.
6. **Handoff** exports the portable project, a cue, tokens, a short context file and the project checks. To switch computers, import `project.json` through the original editor. A file opened directly stores projects in that browser. The desktop stores them under `.state/eve-store` where the read-only Harness MCP can find them. Browser storage and desktop storage are separate. Export before moving the offline file or clearing browser data.

The original Harness supports English, Russian, French, Chinese and German. Director's added controls use English.

## Memory in the desktop editor

**Prepare job** offers **Approved lessons** and **No automatic memory**. The preparation receipt shows the byte count and each rule with its exception. The chosen mode belongs to that job. Reopening the same revision keeps its original snapshot. A new revision sees the latest approvals and rollbacks. The offline HTML editor has no access to the workstation vault. A separate Eve chat has its own session history.

## Choose the next action

| Action | What it does |
| --- | --- |
| **Mix ZIP** | Checks the strict Mix transfer and builds the runnable starter. The root `project.json` is the Mix-compatible version. Use `harness/project.json` to return to the full editor with language intact. The archive includes the Harness build and source references. |
| **Prepare job** | Saves the revision, validates an installed skill against its digest and prepares a native dsh job. Select motion, web or code. Web needs the actual page URL. Read the displayed brief before starting the returned command. |
| **Eve session** | Uses the configured Eve HTTP channel. Inspect the exact proposal and press **Send revision** to start a potentially billable turn. The same project continues its existing session on the next revision. Use **Resume session** to see activity, send follow-ups and manage the session. |
| **Developers** | Opens the original Harness browser API and tool list. The public browser object stays bound to local browser storage. Director operations use the desktop workspace. |

For a new worktree, set `DIRECTOR_WORKSPACE` to its Git directory before opening Director. On the installed desktop the default is `D:\render\film-90s\motion-foundry`. Set this explicitly when targeting a Verstak branch. The default gate is `git diff --check`. For mandatory build/test commands use the CLI with `--require` at creation as shown in [GUIDE.md](GUIDE.md). The evidence checks still apply to the selected lane.

Preparing the same project revision, workspace, lane, URL and skill returns the same job. Its private folder contains `brief.md`, `job.json`, `eve/assembly.json`, `eve/project.json`, `eve/cue.json`, `eve/source` and `eve/mix.zip`. Work happens only after a separate start. Native dsh runs the configured route (DeepSeek Flash by default), max reasoning and team mode with one lead and up to seven active subagents. For the film lane, the lead sets the contract, scene and timing builders work in separate scopes, the lead integrates, and the visual critic reviews the weakest transition. A person or supervising bot opens the export before acceptance. See [GUIDE.md](GUIDE.md) for steering, CLI job status, review and evidence-based learning.

## Start the actual Eve agent

From a terminal where the key for the agent's configured provider is already supplied by your secret manager (`DEEPSEEK_API_KEY` on the default route), run `.\Start-Eve.cmd`. It starts the Eve development host on loopback port 49183 and then opens Director. The first start can take several minutes on the workstation. By default the agent uses the DeepSeek provider directly with `deepseek-flash`. Its tools look up templates, styles and recipes, calculate shot timings and validate cues. Three installed procedure guides cover studio work, component composition and film reverse analysis.

For an existing Eve service, set `EVE_BASE_URL` to the trusted service root before launching `Open-Director.cmd`. Use `EVE_BEARER_TOKEN` only on the server if required. Keep `EVE_OWNER_ID` stable. Each launch uses a fresh local browser capability. Keep that tab private. This is a single-operator local host. Avoid running two copies against the same project store. Keep the development port on loopback. The installed channel uses Eve's local development authentication.

The editor previews the exact title, brief, style ID, template, parts, resolved steps and revision sent to Eve. Private notes and history remain local. Approval expires after five minutes and applies to that message once. After a change, review the new proposal. A follow-up sends the typed text directly. Interaction answers use Eve's JSON array form, for example `[{"interactionId":"the displayed id","text":"Use the second cut"}]`. For a displayed option supply its `optionId`. Review every action before answering. Explicitly ending a session removes its local binding. Keep a duplicate when you want to preserve a separate creative direction.

SQLite stores the session binding and event cursor in `.state/eve-sessions.sqlite`. Session history remains on the selected Eve host. Reopen the saved project on the same host and identity to continue. After a network interruption check session activity before sending another message. Compact only after saving a milestone and its references. An ended or reset remote server may no longer have the session. Duplicate the project if a new session is needed.

## Use Eve tools from a native team

Run these in the terminal that launches dsh while the local Eve agent is running. The optional native channel exposes tools and skills, with agent dispatch disabled. Existing Harness and Mix MCP servers continue to work independently. Set the endpoint before a new job to keep the tool prefix stable. A prepared job uses the environment of the process that actually starts it.

```powershell
cd D:\LCI-Render\DeepSeek-Director
$env:DIRECTOR_EVE_MCP_URL='http://127.0.0.1:49183/eve/v1/mcp'
python -B director.py doctor --native
```

Use the start command printed in the job dialog. The MCP setting is specific to this terminal. Clear it with `Remove-Item Env:\DIRECTOR_EVE_MCP_URL` when the local agent is offline.

## Install or reproduce the checks

Follow [INSTALL.md](INSTALL.md) for a fresh machine, including the private upstream checkout. With the underlying tools already installed use `Setup-Eve.cmd` to rebuild the editor. A portable copy of Director-Eve.html needs only a browser. Never unpack over active jobs. Keep backups of `.state` private. On a new checkout the generated runtime and model credentials are separate from source control.

```powershell
node full/prepare.mjs --install
node full/build.mjs
node full/browser.mjs
node full/smoke.mjs --all
python -B -m unittest discover
```

The SDK test uses a disposable copy of the agent, a local AI SDK model fixture from the owner's starter, a loopback Eve server and real HTTP tools. The fixture replaces the model only in the temporary directory. The live launcher never substitutes that fixture. A build with `--skip-sandbox-prewarm` checks the local bundle and leaves deployment preparation to the target host.

The current project keeps the user's existing Eve 1.11.0 dependency family. Upgrades should re-run the project round trip, development server, SDK sessions and browser acceptance together. The strict Mix schema predates `lang`. Its five named Mix designs are narrower than the Harness gallery. The original design ID and tokens in the Harness subfolder take precedence for production art direction.

## Source record

Sources inspected on 15 December 2026 include [Laurentium's full editor and native project runner](https://github.com/laurentium-cultural-industries/verstak/tree/0c11c298f895a0e9c3ce70e45b03b063c92c773b/examples/eve-workshop/harness), [its deployed kit](https://verstak-eve-harness.vercel.app/harness/eve-kit.zip), [Eve Mix and its native runtime](https://github.com/laurentium-cultural-industries/verstak/tree/6ac730079558d3fe45bdfec5e2719124d7f9f113/tools/eve), [the Eve client guide](https://eve.dev/docs/guides/client), and [the rc.2 dsh MCP client](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.3.0-rc.2/packages/mcp/mcp-client/README.md). Check the pinned source files for the exact API contracts. The HTML includes the bundled typeface licences. Keep the private kit and source archive within Laurentium.
