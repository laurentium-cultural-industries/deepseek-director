#!/usr/bin/env bash
# Rebuild Director's creative layers on a fresh Linux box (a cloud agent workspace included).
# Mirrors INSTALL.md and PR #3. Sources live beside this checkout in ../upstream unless overridden.
set -euo pipefail
cd "$(dirname "$0")"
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
python3 -B eve_install.py --verstak "$VERSTAK_ROOT" || echo "Eve kit not installed: place eve-kit.zip at .creative/eve/harness.zip if its host is unreachable, then rerun."
python3 -B studio.py configure
PATH="$PWD/.runtime/node_modules/.bin:$PATH" python3 -B director.py doctor --native
python3 -B creative_mcp.py doctor
