#!/usr/bin/env bash
# Rebuild Director's creative layers on a fresh Linux box (a cloud agent workspace included).
# Mirrors INSTALL.md and PR #3. Sources live beside this checkout in ../upstream unless overridden.
set -euo pipefail
cd "$(dirname "$0")"
# INSTALL.md and OpenDesign want Node 24; prefer it when installed.
if [ -x /opt/node24/bin/node ]; then export PATH="/opt/node24/bin:$PATH"; fi
UP="${DIRECTOR_UPSTREAM:-$(cd .. && pwd)/upstream}"
export DIRECTOR_OPENDESIGN="${DIRECTOR_OPENDESIGN:-$UP/open-design}"
export DIRECTOR_OPENMOTION="${DIRECTOR_OPENMOTION:-$UP/openmotion-local}"
export VERSTAK_ROOT="${VERSTAK_ROOT:-$(cd .. && pwd)/verstak}"
mkdir -p "$UP"
fetch() { # dir repo rev
  [ -d "$1/.git" ] && return 0
  git init -q "$1"; git -C "$1" fetch -q --depth 1 "https://github.com/$2" "$3"; git -C "$1" checkout -q FETCH_HEAD
}
fetch "$DIRECTOR_OPENDESIGN" nexu-io/open-design 5898d2fe6b4fe3696dac5b813a52a2ddeabbff45
# Upstream removed the local stdio mcp.ts on 2026-11-24 (cloud MCP). 74a3d1e7 is the last commit with it.
fetch "$DIRECTOR_OPENMOTION" nexu-io/openmotion 74a3d1e79d599673bc49e5e93aaa8707f1041804 || \
  { rm -rf "$DIRECTOR_OPENMOTION"; git clone -q --shallow-since=2026-11-20 https://github.com/nexu-io/openmotion "$DIRECTOR_OPENMOTION"; git -C "$DIRECTOR_OPENMOTION" checkout -q aee63c56^1; }
[ -d "$DIRECTOR_OPENMOTION/node_modules" ] || npm install --prefix "$DIRECTOR_OPENMOTION" --no-fund --no-audit
python3 -m pip install -q Pillow==12.3.0 PyYAML
mkdir -p .runtime .creative/registry .creative/engines
npm install --prefix .runtime --ignore-scripts --no-fund --no-audit --save-exact @deepseek-ai/dsh@0.3.0-rc.2 playwright@1.66.0
python3 -B packs.py --install
python3 -B community.py --install
python3 -B footage.py fframes skill
[ -d .creative/hyperframes/skills ] || { fetch /tmp/director-hf heygen-com/hyperframes f27187ee3ac58d0a93dd03df119a5a61a2c934fc; mkdir -p .creative/hyperframes; cp -a /tmp/director-hf/skills .creative/hyperframes/skills; }
npm install --prefix .creative/registry --ignore-scripts --save-exact --no-audit --no-fund skills@1.11.0
npm install --prefix .creative/engines --save-exact --no-audit --no-fund hyperframes@0.10.46 @remotion/cli@4.0.550 @remotion/player@4.0.550 remotion@4.0.550 react@19.3.1 react-dom@19.3.1 gsap@3.15.1 @fontsource-variable/geist@5.3.1
python3 -B creative_mcp.py prepare
# eve-kit.zip is a deterministic build of verstak@0c11c298 (examples/eve-workshop). Rebuild it when its
# Vercel host is unreachable; eve_install.py still checks the SHA-256 pin. TZ=UTC matters: the zip mtime is local.
if [ ! -f .creative/eve/harness.zip ] && ! python3 -B eve_install.py --verstak "$VERSTAK_ROOT"; then
  KIT_SRC="${EVE_KIT_SRC:-$UP/eve-kit-src}"
  [ -d "$KIT_SRC" ] || git -C "$VERSTAK_ROOT" worktree add -q "$KIT_SRC" 0c11c298f895a0e9c3ce70e45b03b063c92c773b
  (cd "$KIT_SRC/examples/eve-workshop" && npm ci --no-audit --no-fund && TZ=UTC npm run build)
  mkdir -p .creative/eve && cp "$KIT_SRC/examples/eve-workshop/dist/harness/eve-kit.zip" .creative/eve/harness.zip
fi
python3 -B eve_install.py --verstak "$VERSTAK_ROOT"
python3 -B studio.py configure
PATH="$PWD/.runtime/node_modules/.bin:$PATH" python3 -B director.py doctor --native
python3 -B creative_mcp.py doctor
node eve.mjs roundtrip
node ui/build.mjs   # needs Edge at /opt/microsoft/msedge (npx playwright install msedge)
node full/prepare.mjs --install && node full/build.mjs && node full/browser.mjs

# INSTALL.md checks the Windows script also runs.
python3 -B packs.py --check
python3 -B community.py
python3 -B connections.py
python3 -B -m unittest discover -q
node test-web.cjs

# pstack, the supervisor's engineering skills (INSTALL.md "Agent skills plugin"), pinned.
if [ ! -f .state/plugins/pstack/PIN.txt ]; then
  T="$(mktemp -d)"
  git clone -q --filter=blob:none --no-checkout --depth 1 https://github.com/cursor/plugins.git "$T/p"
  git -C "$T/p" fetch -q --depth 1 origin c49a83a23da9d0c91acaa9be218beeee1708e908
  git -C "$T/p" sparse-checkout set pstack
  git -C "$T/p" checkout -q c49a83a23da9d0c91acaa9be218beeee1708e908
  mkdir -p .state/plugins/pstack && cp -a "$T/p/pstack/." .state/plugins/pstack/
  echo c49a83a23da9d0c91acaa9be218beeee1708e908 > .state/plugins/pstack/PIN.txt
fi
