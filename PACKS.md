# Motion skills for DeepSeek Director

On 15 December 2026 the base studio mirror contained 24 skill directories, 611 files including two upstream notices, and 4,922,094 bytes. Look under `.creative/packs/<name>/SKILL.md`. Each selected directory has its original scripts, nested references, examples and other upstream files. Load the relevant page and follow its local links on demand.

## Reproduce the installation

Run from the directory containing `packs.py` and `packs.lock.json`. On Windows use Python 3.10 or newer. On Linux substitute `python3` for `python`.

```sh
python -B packs.py --install
python -B packs.py --check
python -B -m unittest -v test_packs
```

The first command downloads a missing mirror from the public GitHub API and raw content service. With a mirror in place, all three commands work offline. No credentials or external Python dependencies are needed. A GitHub rate limit or interrupted fetch leaves the previous mirror untouched. If a check reports drift, keep your changed tree, move it aside under a different name and restore the locked version. Compare local changes before adopting a new version.

Set `GITHUB_TOKEN` or `GH_TOKEN` when the network refuses an anonymous Git tree request. Both installers send the token on that request only, keep it out of every message and leave the downloaded content pinned by the lock.

The installer checks each incoming file against its Git blob ID, rejects symlinks and unexpected paths, then compares the file count, total bytes and SHA-256 manifest against the lock before moving staged files into place. The manifest covers sorted pairs of POSIX relative path and SHA-256 of raw file bytes, serialized as compact ASCII JSON. Avoid text line-ending conversion when copying an installed tree between hosts.

## Route the work

| Need | Read first under `.creative/packs/` | Return to the supervisor |
| --- | --- | --- |
| Analyze authorized footage | `reverse-any-video/SKILL.md`, then `references/match.md` and `references/animated.md` in that directory | Source frame, target frame, event boundaries and a marked discrepancy at the same timestamp. Keep personally sensitive footage local. |
| Build HTML animation | `hyperframes/SKILL.md`, `hyperframes-cli/SKILL.md` and `hyperframes-registry/SKILL.md` | Editable source and an actual rendered strip covering each cut. |
| Compose reusable React scenes | `remotion-markup/compositions.md`, `remotion-markup/connected-compositions.md`, `remotion-markup/multi-scene-video.md` | Stable composition ID, dimensions, fps, frame count and props. Show the same scene alone and in the parent timeline. |
| Choose reusable elements | `remotion-elements/SKILL.md` or `remotion-best-practices/SKILL.md` | Component source and license, actual receiving scene and changeable parameters. |
| Check the delivered media | `ffmpeg/SKILL.md` and `ffmpeg/references/probe-fields.md` | Probe metadata, decoded frames and audio result for the delivered file. Inspect the final frame separately. |

This installation stages reference material only. It does not install rendering engines or execute bundled code. Upstream HyperFrames instructions describe usage events, account access and services that may spend credits. The local supervisor controls execution, connectivity, user authorization and costs. Reading a guide must never automatically send a usage event, run setup, publish, or upload assets. Some bundled scripts have additional runtime dependencies.

## Sources

Registry entries were consulted on 15 December 2026. The pinned Git trees determine the files on disk.

| Origin | Pinned revision and date | Scope |
| --- | --- | --- |
| [HeyGen HyperFrames](https://www.skills.sh/heygen-com/hyperframes/hyperframes) | [f27187ee](https://github.com/heygen-com/hyperframes/tree/f27187ee3ac58d0a93dd03df119a5a61a2c934fc/skills) · 15 Dec 2026 | Nine direct skills including [reverse-any-video](https://github.com/heygen-com/hyperframes/tree/f27187ee3ac58d0a93dd03df119a5a61a2c934fc/skills/reverse-any-video). The second mirror below covers the community skill and reusable blocks. |
| [Remotion](https://www.skills.sh/remotion-dev/skills/remotion-best-practices) | [5aa7ec5d](https://github.com/remotion-dev/skills/tree/5aa7ec5dea3e3f8dcb97345393b05a4f43648e1a/skills) · 14 Dec 2026 | All 14 published skill directories, version 4.0.550. The router includes its own reference copies. |
| [Wyatt Walsh](https://www.skills.sh/wyattowalsh/agents/ffmpeg) | [8833de8e](https://github.com/wyattowalsh/agents/tree/8833de8e13cf5cc0f94c775a57be81f1dca9da36/skills/ffmpeg) · 21 Nov 2026 | Community FFmpeg guide with ten files. This package is independent of the FFmpeg project. |

Keep this mirror local. The project lock records exact selected names and revisions. The mirrored root licenses are in `_notices` where present. Review upstream licensing before distributing any bundle.

## Community source kits

On 15 December 2026 the second mirror added 19 full directories with 227 files and 11,312,802 bytes. Run `python -B community.py --install` on a new host and `python -B community.py` to check its digest offline. Files stay in .creative/community with their original relative paths. Search them through studio_search and studio_read or use the workbench. Source blocks include editable assets where the upstream folder contains them. A guide's dynamic catalogue, third-party services and remote component repositories remain external.

- [HyperFrames community](https://github.com/heygen-com/hyperframes/tree/f27187ee3ac58d0a93dd03df119a5a61a2c934fc/skills/community), [registry](https://github.com/heygen-com/hyperframes/tree/f27187ee3ac58d0a93dd03df119a5a61a2c934fc/registry/blocks) and [authoring tools](https://github.com/heygen-com/hyperframes/tree/f27187ee3ac58d0a93dd03df119a5a61a2c934fc/.agents/skills), 15 December. The snapshot includes agent-wrapped, all seven blocks with SKILL.md and six additional source skills. Duplicate .claude entries and a script-test fixture are excluded.
- [Remocn](https://github.com/remocn/remocn/tree/7a7e03f67858f1959d5d404eada792ccca212bd1/plugins/remocn/skills) and [skills.sh listing](https://www.skills.sh/remocn/remocn/remocn), checked 15 December. All five plugin guides are present. Read remocn, remocn-add, remocn-changelog, remocn-setup or remocn-video. The prefix prevents collisions with generic names. Use the component recipe and review its source before executing it.
- [Remotion Elements](https://www.skills.sh/remotion-dev/remotion/remotion-elements) and [HyperFrames listing](https://www.skills.sh/heygen-com/hyperframes), checked 15 December. The live directory lists historical and nested entries too. The dated Git trees and the two lockfiles specify exactly what is installed. This is a defined collection, not every third-party upload on skills.sh.
