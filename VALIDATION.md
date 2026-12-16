# Director 3.1 · 15 December 2026

The [Iris run](studies/iris) finished in one live DeepSeek session with an accepted geometry file, three passed supervisor checks and no tool errors. The supervisor rendered and inspected the separate desktop and phone views. The Windows release export decoded to 240 frames.

The Windows test suite passed all 91 cases. The second host passed 89 with two local inventory checks skipped. The focused and team patches both passed the pinned dsh configuration dump. The live Iris commission preceded the lower effort and compaction changes. No long-session test crossed a new compaction threshold.

An isolated Eve test used a synthetic approved rule and exception. It added 222 bytes. Opt-out added zero. Reopening a prepared job preserved its brief after rollback. A new revision picked up the rollback. Both offline and desktop Edge checks completed with eight-file editor exports. Edge logged a focus permissions warning in the embedded preview. No fixture was admitted into production memory.

# Standalone Director · 15 December 2026

The private repository preserves the original four Director changes. The extracted 94-file tree matched the source folder at Motion Foundry commit `fa52995`. The workstation source checkout passed a full Git integrity check.

## Live desktop run

The existing dsh account loaded through the opt-in native provider. Session `tide-01` logged 20 complete model steps, 49,983 input tokens, 668,928 cache reads, zero cache writes and 12,915 output tokens. The lead cache hit fraction was 93.05%. These counters describe one unsuccessful job. No spend estimate is inferred.

The Windows shell failed to initialise. Repeated reading shifted from the source to the harness. A single-session resume recorded a step start and then over seven minutes without an event. The supervisor stopped that invocation. The target Git worktree was unchanged. There was no deliverable, completed final or acceptance. We kept the job failed and its session available for diagnosis.

Director now includes the explicit target path and shell fallback in native prompts. The next-action command flags extended inspection and stale event logs. Offline tests exercise those signals. A future commission should measure whether they prevent recurrence.

## Separately completed work

The supervisory team wrote [Trace](studies/trace) and [Tide](studies/tide). Trace passed a 150-frame, 30 fps, 1280 × 720 H.264 decode. Its original PNGs for frames 90–95 were identical, with distinct adjacent frames. Tide's 320-pixel PNGs also held for exactly six frames. Keyboard navigation, study selection and 44-pixel controls were checked in Chromium. Keep these results separate from model performance.

The older checklists below describe earlier builds and their authentication state at the time.

# Director 3 · Eve acceptance · 15 December 2026

The Windows workstation ran 65 Python tests successfully. The second host ran 63 with two inventory checks skipped. The pinned dsh 0.3.0-rc.2 configuration dump accepted the optional native Eve MCP row. All commands below ran locally.

| Area | Observed result |
|---|---|
| Editor | A 5,204,508-byte standalone build includes the original interface and font licences. The catalog held 310 systems, 22 templates and 5,491 parts. All 310 supplied six-digit background, foreground and accent values. The player catalogue held 60 skills. |
| Edge | The portable and desktop variants passed at 1440 and 390 CSS pixels. The test selected coding-agent, switched to French, filled a project, swapped УДАР → Swiss → УДАР, opened gallery and history, and downloaded a handoff and an eight-file build. The embedded player reported the УДАР style. Edge logged a focus permissions warning in the isolated preview. The player rendered. |
| Team handoff | The desktop test created an unstarted motion job in temporary state. Its brief hash and final folder path matched. The team included lead, scene, timing and visual review. Mix checks passed, 49 files, SHA-256 `2cdf73b4b0aa3f1044a0967817c30fd6c0ceeb1b8aabf3125ad584eafd50eda3`. The French project survived in harness/project.json. |
| Eve SDK | Eve 1.11.0 built locally with sandbox prewarm skipped. The live HTTP development host used a disposable AI SDK fixture. The tool returned 22 template IDs, the replay cursor advanced to 14, and the second turn completed. The Director integration rejected an unauthorized call, an incorrect digest and a repeated send. Restarting Director preserved the binding and reply. The new revision used the same session, then ended it. |
| Eve MCP | Five tools advertised. A real `schedule_cut` call returned consecutive intervals [0,12) and [12,30), one second at 30 fps. No model was used for that tool call. |

The desktop had no DeepSeek provider key. No billable DeepSeek response, model quality, cloud deployment, production authentication or live team was tested. Session tests replaced only the model, with the original Eve SDK and development host. The first cold SDK run needed several minutes and exposed the missing just-bash dependency. The pinned installation includes it. For source details and reproduction see [EVE.md](EVE.md).

## Director 2 validation · 15 December 2026

## Installed studio

The native profile was checked by dsh 0.3.0-rc.2 on the Windows workstation. It has team mode enabled, high reasoning effort in focused jobs or max in team jobs, and seven child slots; a `DIRECTOR_MODEL` route to another provider or a local gateway omits reasoning effort on the session model, focused or not (tested: `test_routes.test_local_gateway`, `test_director.Workflow.test_gateway_route_omits_effort_and_defaults_are_isolated`). One lead owns integration. Native jobs start in workspace-write mode. The existing Linux wrapper retains its own policies.

| Check | Observed result |
|---|---|
| Regression suite (campaign, 16 December 2026) | 169 Python tests pass with the `DIRECTOR_MODEL*` variables cleared (exit 0, one skip); under the harness keyless-gateway environment (`DIRECTOR_MODEL=gateway:deepseek-chat`, base URL, `openai-completions`) the same 169 pass after the test-isolation fix in `test_director.py`/`test_focus.py` — before it, 168 tests ran with two failures and one error caused by the ambient route leaking into tests that assume the default DeepSeek route. |
| Regression suite (release, 15 December 2026) | 60 Python tests passed on Windows. On the second host 58 passed and two local inventories were skipped. The tests include synthetic model events and real local processes. |
| Live MCP reads | All five endpoints returned content. The Director bridge listed 12 tools, Eve Harness and Mix nine each, OpenDesign three and OpenMotion 16. These are per-server counts. |
| Catalogue | 24 base guides verified, 19 additional source and community packages verified, one FFrames guide and three Director procedures. 13 Verstak entries bring the preview index to 60. Public skills.sh discovery returned Remotion results. The generic third-party stage and enable path was not used to grant a new outside package execution rights. |
| Eve | All 22 existing templates round-tripped locally. The installed Harness revision begins 3c3c0515. The ribbon-film assembly produced 41 files with Mix archive SHA-256 `bc6451e9252ad18f6c74dd3012f32f82dc3a06f47660e24449f33bb22ce3f883`. |
| Workbench | Native Eve, Harness and Mix agreed on the cue. Edge exercised the keyboard, playback and cue download offline. No horizontal overflow at 390 CSS pixels. The saved default entry rendered as H.264, 1280 × 720, 30 fps, 240 frames, eight seconds on Windows. |
| HyperFrames reverse | Demo-04 had 13 candidate cut boundaries and nine event-labelled cuts. Three overview sheets were generated. This is analysis for a new authoring pass. |
| Renderer comparison | HyperFrames 0.10.46 diff across the two Windows Phase exports gave 120 frames, mean SSIM 0.9872, minimum 0.985 and missing-content share zero. Check frames 9, 34, 52 and 119 locally. The first HyperFrames 0.10.45 export timed out saving history after writing the file. The file decoded to its full length. The history warning remains separate from the passed video comparison. |
| FFrames | The Rust study using 1.4.4 produced a separate four-second 1280 × 720, 30 fps CPU export. It uses different geometry and is excluded from the parity score. |
| Learning | Offline lifecycle tests exercise admission, evidence changes and reversal. No production rule was promoted. There is no measured uplift yet. |

No paid model request was sent. On the desktop the headless credential was unavailable. Neither a live Linux installation nor a funded team session was exercised. OpenDesign is catalogue-only. OpenMotion project mutations, public deployments, account actions and generator purchases were outside these checks.

## Original review baseline · 15 December 2026


## Executed on the Windows render desktop

| Check | Observed outcome |
|---|---|
| Pinned local runtime | npm finished successfully. The host npm reported its older Node engine during install. The actual runtime uses local Node 24.22.3. dsh 0.3.0-rc.2 returned its version and dumped the effective profile with the LCI server, model, reasoning and team rows. |
| Python suite | 28 passed, including a local model-process emulator for same-session start and resume, stream fixtures, Git changes after checks, stale cycles, response deduplication, MCP stdio, real catalogue lookup and generated film fixtures. |
| Browser suite | Three loopback cases passed. Login wall, missing browser dependency and complete matrix with focus, hover and reduced motion. |
| Real library | 77 local component manifests and 182 eligible reference records from 185. Three personal or mixed collections excluded. The koi sheet showed six matching images. |
| Real Vercel check | [Studio alias](https://verstak-studio-teal.vercel.app/) served the Axis portfolio. 12 initial HTTP 200 views plus four reduced motion screenshots. No observed horizontal overflow. Technical result **failed**. |
| Real film check | Demo-04 v2 desktop export. 900 decoded frames. 122 phone PNGs, 14 scene sheets and an overview. Single-render technical pass. |
| Review board | Edge 159.0.4402.55 decoded all 138 embedded images at 390 and 1440 CSS px without external requests or script errors. Keyboard and scene navigation, 1:1 view, single-input modes and steer generation exercised. Clipboard writes mocked during testing. |

## Findings the next supervisor should use

**Axis** · 28 repeated flags across widths and browser preferences. Twelve views showed potentially weak contrast, ten showed text smaller than 12px and six touch-width views contained small targets. At 390px the report includes 10px labels and 38px-high buttons around page y704. Verify the focus ring, actual hit areas, computed text and matched route before repair. A browser preference can produce the same image in both modes. The public portfolio does not exercise workbench controls.

**Demo-04** · At phone size the upper HUD was difficult to read in the inspected samples. Check 405, 495, 719 and 720. The end panel at 855 was empty and at 856 just beginning to fade in. Measure the fully legible interval before changing the cut. The existing [handoff](https://app.notion.com/p/437508d0c4cb8160a0a7c4adda1b72a5) flags earlier repeatability issues at 540–587 and 857–899. They remain open. Source SHA-256 was `10897abe7c67da29947cd4b6ee435b0dc175cb33679cb0664dd96e233b215447`.

**Scope** · The live Linux host was not modified. The adapter was checked against the [actual wrapper source](https://github.com/laurentium-cultural-industries/motion-foundry/blob/bd5cde9a8e8f1347d71c0a67c545fef72ddb49a4/ops/model-delegate/bin/mdl) and fixtures. No paid API requests, active job edits, trial model launches, deployment changes or creative approvals. No desktop API key was available to the headless process. No second independent Demo-04 export or production ONE TURN and Odyssey exports were tested. These results measure the review tools. Production quality and cost effects require real supervised jobs.
