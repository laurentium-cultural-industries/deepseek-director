# Studio installation

For a new installation, clone the private repository and run setup from its root.

```powershell
gh repo clone laurentium-cultural-industries/deepseek-director
cd deepseek-director
```

Keep the working installation separate from the media or site being edited. Set `DIRECTOR_WORKSPACE` to that project’s Git working directory before launching the editor. An existing deployed installation keeps its local state. Never replace an active workstation with a fresh clone.

**15 December 2026.** Skip installation on the existing render desktop. To check it, open PowerShell in `D:\LCI-Render\DeepSeek-Director`, run `python -B studio.py doctor` and `python -B connections.py`. The workstation has its own isolated .runtime, .creative and .state directories. Never unpack an archive over a running session.

## A second Windows x64 workstation

Use a fresh private folder outside your target Git worktree. This installation assumes Node 24 with npm, Python 3.12 or newer, Git, Edge, FFmpeg and ffprobe on PATH, internet access for downloads and a trusted copy of each referenced checkout. Use a Python virtual environment for project dependencies. A fresh installation needs upstream downloads. The release archive excludes account credentials, node_modules, the Rust cache and upstream skill mirrors.

1. Use the licensed, private Verstak repository containing revision `6ac730079558d3fe45bdfec5e2719124d7f9f113`, the [OpenDesign tree](https://github.com/nexu-io/open-design/tree/5898d2fe6b4fe3696dac5b813a52a2ddeabbff45) and an [OpenMotion checkout](https://github.com/nexu-io/openmotion) with its workspace dependencies and catalogue installed per upstream. Set the following paths to your locations. For a different Foundry path also set `LCI_FOUNDRY`.
2. Run each step once. Stop on a failed command. The base setup is separate from the creative layers so a headless supervisor can use just what it needs.
   
```powershell
$env:VERSTAK_ROOT='D:\verstak'
$env:DIRECTOR_OPENDESIGN='D:\SkillRepos\nexu-io_open-design'
$env:DIRECTOR_OPENMOTION='D:\VerstakPrivate\openmotion'
python -m pip install Pillow==12.3.0 PyYAML
.\setup.cmd
python -B packs.py --install
python -B community.py --install
python -B footage.py fframes skill
python -B eve_install.py --verstak $env:VERSTAK_ROOT
New-Item -ItemType Directory -Force .creative/registry,.creative/engines | Out-Null
npm.cmd install --prefix .creative/registry --ignore-scripts --save-exact --no-audit --no-fund skills@1.11.0
npm.cmd install --prefix .creative/engines --save-exact --no-audit --no-fund hyperframes@0.10.46 @remotion/cli@4.0.550 @remotion/player@4.0.550 remotion@4.0.550 react@19.3.1 react-dom@19.3.1 gsap@3.15.1 @fontsource-variable/geist@5.3.1
python -B creative_mcp.py prepare
python -B studio.py configure
```

3. Run the checks. The Rust authoring guide installs independently of the native toolchain. For native Rust renders install the headers, compilers, libclang and shared libraries in [FOOTAGE.md](FOOTAGE.md). On another desktop the shared FFmpeg version and SDK must match. Run the FFrames inspect command after setup.

```powershell
python -B packs.py --check
python -B community.py
python -B director.py doctor --native
python -B connections.py
node eve.mjs roundtrip
node ui/build.mjs
python -B -m unittest discover
node test-web.cjs
```

4. Run `node full/prepare.mjs --install`, then `node full/build.mjs` and `node full/browser.mjs`. Open `Open-Director.cmd` for the complete editor. See [EVE.md](EVE.md) for the server and the SDK test. For a separate compatible plugin client load `.state/director-plugin` or merge `.state/director.mcp.json` for MCP alone. Review absolute paths and avoid duplicate server names. See [native authentication](GUIDE.md#native-authentication) to choose a dsh account or API key. None of the checks above require a paid model.

## Agent skills plugin

The supervisor reads [pstack](https://github.com/cursor/plugins/tree/main/pstack), Lauren Tan's MIT-licensed engineering skills, beside the Director runbook. It is vendored from `cursor/plugins` at commit `c49a83a23da9d0c91acaa9be218beeee1708e908`, the 0.15.51 release, into `.state/plugins/pstack`, which Git ignores. Fetch that one directory and keep a `PIN.txt` beside it.

```sh
git clone --filter=blob:none --no-checkout --depth 1 https://github.com/cursor/plugins.git <temp>
git -C <temp> sparse-checkout set pstack
git -C <temp> checkout c49a83a23da9d0c91acaa9be218beeee1708e908
cp -a <temp>/pstack/. .state/plugins/pstack/
```

A host that manages its own plugins installs the published copy instead: `/add-plugin pstack` in Cursor, or `/plugin marketplace add cursor/plugins` then `/plugin install pstack@cursor-plugins` in Claude Code, which namespaces the skills as `/pstack:poteto-mode`. The vendored tree is instruction data only. Installation runs nothing from it, and the pin, not the directory, decides which revision is in use. Confirm a licence before redistributing a copy.

## Portability and undo

Eve Harness is installed from the [existing Vercel kit](https://verstak-eve-harness.vercel.app/harness/eve-kit.zip) checked on 15 December, pinned by SHA-256 in `eve_install.py`. Mix is built from a Git archive of the Verstak tools/eve subtree. An upstream kit change stops setup for review. The generated harness data is written to the isolated copy. Keep its local package locks. Community trees retain their own notices. Confirm licence and usage rights when distributing a new component or production film.

For the **Linux Grok Bot** follow [the guide](GUIDE.md). Its existing mdl host owns permissions and jobs. To undo integration after all affected jobs end, move only the generated Director overlay out of the wrapper config, unregister the named entries from clients where added and preserve private state and review records. To undo a lesson use the learning rollback command. Reverting a shared harness commit is a separate operation. Review the full affected range first.
