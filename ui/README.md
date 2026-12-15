# Director for Eve Mix and Remotion

On this workstation the installed preview is at `.creative/ui/index.html`. For a regular build from the Director folder on the Windows workstation, run `node ui/build.mjs`. Open `.creative/ui/index.html`. Rebuild from a saved cue with `node ui/build.mjs D:/path/to/cue.json`. The script refreshes the generated files in `.creative/ui`. Keep any edits in `ui/`. Node 24, Edge, the Director engines installation, the pre-made Eve Harness SDK at `.creative/eve/eve-kit`, a built Eve Mix kit and the local Verstak checkout are required. Defaults are `.creative/engines/node_modules`, `.creative/eve/tools/eve` and `D:/verstak`. Set EVE_KIT and VERSTAK_ROOT before the first run for other locations. The build uses local junctions in its runtime directory. It leaves the checkout and global packages alone.

The default uses the existing Eve Mix coding-agent template and once design. It looks up the template, obtains a plan and checks the generated scaffold with eve_run. The Eve Harness `withTools` extension `x_director_cue`, the native tool and the Eve Mix registry process the same {cue} and must agree. No model, external delivery, approval or live project change occurs.

## Use the outputs

- The player animates the ordered Eve project features. Find an installed skill with the UI SDK search, press Space on its toggle, adjust timing and save the cue. The local index uses skills.sh.json paths, SKILL.md descriptions and SHA-256. The selection travels as data. Review the selected file before applying instructions. Rebuild checks the selected record against the local source.
- `.creative/ui/cue.json` contains version, project, skill records, selected name and framesPerFeature. In an existing React view render `<Workbench initial={Cue.parse(cue)} />`. The embedded preview needs no server. Keep it private because it contains the project brief and skill descriptions.
- `.creative/ui/project.json` is the Eve Harness import. `.creative/ui/agent-project/project.json` and the panel's Save Eve project button supply the narrower starter agent configuration. Use the correct destination. Never overwrite a Harness export with the agent configuration.
- For native Eve copy contract.ts and director_cue.ts together into the agent's lib directory. In agent/tools/director_cue.ts export the default from ../lib/director_cue.ts. In Eve Mix use `createKit([action])` from kit.ts, then `kit.call('director_cue',{cue})`. The read-only tool validates structure and computes timing. Only the local build compares the skill against disk.
- The generated `.creative/ui/entry.tsx` registers the DirectorCue Remotion composition. Use the same cue as `<DirectorFilm cue={cue} />` inside a Remotion composition or Player. The demo uses 1280 × 720 at 30 fps. Frame count equals ordered feature count times framesPerFeature.

## Tests and references

The build checks the source skill, Eve Harness round trip, Eve Mix scaffold, native-tool parity and invalid inputs. It then exercises Edge offline, takes proof.png, changes a skill with the keyboard, checks playback, validates the downloaded JSON file and checks mobile width. checks.json contains Eve Mix scaffold checks. Visual acceptance and review of a final movie remain separate.

Sources inspected 2026-12-15 include [Verstak Eve Mix](https://github.com/laurentium-cultural-industries/verstak/tree/6ac730079558d3fe45bdfec5e2719124d7f9f113/tools/eve), [its skills catalog](https://github.com/laurentium-cultural-industries/verstak/blob/6ac730079558d3fe45bdfec5e2719124d7f9f113/skills.sh.json), [UI SDK core](https://ui-sdk.dev/docs/core), [UI SDK React](https://ui-sdk.dev/docs/react), [Eve](https://eve.dev/docs) and [Remotion Player](https://www.remotion.dev/docs/player/player).
