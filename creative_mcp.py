"""Read-only OpenDesign catalog bridge and native OpenMotion stdio for Director."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE / ".creative" / "mcp"
DESIGN = "opendesign"
MOTION = "openmotion"
PROTOCOL = "2025-06-18"
CATALOG = "catalog.json"
RUNTIME = "od-stdio.mjs"
PREFIX = ("od://design-systems/", "od://skills/")


WORKSTATION = HERE / ".state" / "workstation.json"
SHARED_MOTION_DATA = Path("/home/hatch/workspace/tools/open-motion-data")
STUDIO_PORT = 4173
BROWSERS = ("/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium",
            "/usr/bin/chromium-browser", "/opt/microsoft/msedge/msedge",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def node():
    local = HERE / ".runtime/node_modules/node-win-x64/bin/node.exe"
    return shutil.which("node") or (str(local) if local.is_file() else None)


def _playwright_browsers():
    """Playwright's local Chromium builds, newest revision first, full build before headless shell.

    On a box with no system Chrome/Edge installed (this VM after a replacement ate
    /opt/microsoft), these are the only real browsers; without them servers() silently
    omits MOTION_BROWSER_PATH and OpenMotion's browser tools have nothing to drive.
    """
    base = Path.home() / ".cache" / "ms-playwright"
    found = []
    for pattern in ("chromium-*/chrome-linux*/chrome",
                    "chromium_headless_shell-*/chrome-headless-shell-linux*/chrome-headless-shell"):
        found.extend(sorted(base.glob(pattern), reverse=True))
    return tuple(str(p) for p in found)


def browser():
    for candidate in (os.environ.get("MOTION_BROWSER_PATH"), *BROWSERS, *_playwright_browsers()):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def recorded():
    try:
        return json.loads(WORKSTATION.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return {}


def record():
    """Keep the workstation paths so a later configure without the environment keeps them."""
    previous = recorded()
    entries = {k: os.environ[k] for k in ("DIRECTOR_OPENDESIGN", "DIRECTOR_OPENMOTION", "DIRECTOR_MOTION_DATA_DIR")
               if os.environ.get(k)}
    if "DIRECTOR_MOTION_DATA_DIR" not in entries and "DIRECTOR_MOTION_DATA_DIR" not in previous:
        shared = _shared_motion()
        if shared:
            entries["DIRECTOR_MOTION_DATA_DIR"] = str(shared)
    state = previous | entries
    if state == previous:
        return state
    WORKSTATION.parent.mkdir(parents=True, exist_ok=True)
    WORKSTATION.write_text(json.dumps(state, indent=2) + "\n", encoding="utf8")
    return state


def motion_path():
    return Path(os.environ.get("DIRECTOR_OPENMOTION") or recorded().get("DIRECTOR_OPENMOTION")
                or r"D:\VerstakPrivate\openmotion").resolve()


def _shared_motion():
    """The shared OpenMotion Studio data dir when it has projects or a registered preview."""
    if SHARED_MOTION_DATA.is_dir() and any((SHARED_MOTION_DATA / n).is_file() for n in ("projects.json", "preview.json")):
        return SHARED_MOTION_DATA.resolve()
    return None


def motion_data_dir():
    """Env wins, then the recorded workstation, then the shared Studio data dir, else the private root."""
    raw = os.environ.get("DIRECTOR_MOTION_DATA_DIR") or recorded().get("DIRECTOR_MOTION_DATA_DIR")
    if raw:
        return Path(raw).expanduser().resolve()
    return _shared_motion() or (ROOT / "motion").resolve()


def studio_status(timeout=1.2):
    """Read-only OpenMotion Studio daemon probe: preview.json + one GET /api/health on 127.0.0.1."""
    data_dir = motion_data_dir()
    result = {"data_dir": str(data_dir) if data_dir.is_dir() else None, "preview": None,
              "health": {"ok": False, "error": "no-preview-file"}, "state": "no-data-dir"}
    if not data_dir.is_dir():
        return result
    try:
        preview = json.loads((data_dir / "preview.json").read_text(encoding="utf8"))
        if not isinstance(preview, dict):
            raise ValueError("preview.json is not an object")
    except (OSError, ValueError) as exc:
        result.update(health={"ok": False, "error": str(exc)[:160]}, state="no-preview-file")
        return result
    port, pid, version = preview.get("port"), preview.get("pid"), preview.get("version")
    if not (isinstance(port, int) and not isinstance(port, bool) and 1024 <= port <= 65526):
        port = STUDIO_PORT
    result["preview"] = {"port": port, "pid": pid if isinstance(pid, int) and not isinstance(pid, bool) else None,
                         "version": version if isinstance(version, str) else None}
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=timeout) as response:
            payload = json.loads(response.read(65536).decode("utf8"))
        if not isinstance(payload, dict):
            raise ValueError("health response is not an object")
    except Exception as exc:
        result.update(health={"ok": False, "error": str(exc)[:160]}, state="unreachable")
        return result
    remote = payload.get("dataDirectory")
    matches = isinstance(remote, str) and bool(remote) and Path(remote).expanduser().resolve() == data_dir.resolve()
    ready = payload.get("ready") is True
    result["health"] = {k: payload.get(k) for k in ("service", "protocol", "version", "dataDirectory", "ready")} | {"ok": True, "matches_data_dir": matches}
    # "running" is reserved for the Studio that serves OUR data dir, ready. A live
    # motion-preview answering for a different data directory is a mismatch, not a pass:
    # the MCP server and the Studio would otherwise edit different projects.
    if payload.get("service") != "motion-preview":
        state = "unreachable"
    elif not matches:
        state = "mismatch"
    elif not ready:
        state = "not-ready"
    else:
        state = "running"
    result["state"] = state
    return result


def servers():
    """Private paths only. No inherited credentials, network endpoints or npm runs."""
    js = node()
    result = {}
    if not js:
        return result
    if all((ROOT / n).is_file() for n in (RUNTIME, CATALOG)):
        result[DESIGN] = {
            "command": sys.executable, "args": ["-B", str(Path(__file__).resolve()), "design"],
            "cwd": str(ROOT), "env": {"PYTHONUTF8": "1"},
        }
    om = motion_path()
    if ((om / "mcp.ts").is_file() and (om / "node_modules").is_dir()
            and (om / "library/templates/catalog/catalog.json").is_file()):
        env = {"MOTION_DATA_DIR": str(motion_data_dir()), "OPENMOTION_TELEMETRY": "0",
               "MOTION_TEMPLATE_SOURCE": "repository"}
        if browser():
            env["MOTION_BROWSER_PATH"] = browser()
        result[MOTION] = {
            "command": js, "args": ["--experimental-strip-types", str(om / "mcp.ts")],
            "cwd": str(om),
            "env": env,
        }
    return result


def patch():
    """Append these rows to native.config before starting a new session."""
    lines = []
    for name, spec in servers().items():
        lines.extend(["- insert:", f"    - id: mcp-{name}",
                      "      name: '@deepseek-ai/dsh-mcp-client'", "      config:",
                      f"        serverName: {name}", "        transport: stdio"])
        for key, value in spec.items():
            lines.append(f"        {key}: {json.dumps(value)}")
        lines.extend(["        toolLoading: on-demand", "        startupTimeoutMs: 120000",
                      f"        toolCallTimeoutMs: {900000 if name == MOTION else 180000}"])
    return "\n".join(lines) + ("\n" if lines else "")


# The upstream stdio runtime resolves catalog reads against a daemon HTTP API.
# Provide only the shipped public catalogs. There is no personal project backend.
HOST = r"""
import {readFileSync} from 'node:fs';
import {createServer} from 'node:http';
import {runMcpStdio} from './od-stdio.mjs';
const source=JSON.parse(readFileSync('catalog.json','utf8'));
const groups={'skills':new Map(), 'design-systems':new Map()};
for (const [file,body] of Object.entries(source)) {
  const [dir,key,leaf]=file.split('/');
  const system=dir==='design-systems', recipe=dir==='design-templates';
  if (leaf!==(system?'DESIGN.md':'SKILL.md')||!body.trim()) continue;
  const id=recipe?'template-'+key:key;
  const label=(/^#\s+(.+)$/m.exec(body)?.[1]||id).trim().slice(0,120);
  const map=groups[system?'design-systems':'skills'];
  if(map.has(id))throw Error('duplicate catalog id '+id);
  map.set(id,{id,name:label,body});
}
const host=createServer((req,res)=>{
  const reply=(code,obj)=>{res.writeHead(code,{'content-type':'application/json'});res.end(JSON.stringify(obj))};
  const route=/^\/api\/(skills|design-systems)(?:\/([a-zA-Z0-9._-]+))?$/.exec(req.url);
  if (req.method!=='GET'||!route) return reply(404,{error:'local catalog only'});
  const [,kind,id]=route, map=groups[kind], system=kind==='design-systems';
  if (!id) return reply(200,{[system?'designSystems':'skills']:[...map.values()].map(({id,name})=>({id,name}))});
  if (!map.has(id))return reply(404,{error:'missing resource'});
  return reply(200,{[system?'designSystem':'skill']:map.get(id)});
});
await new Promise(r=>host.listen(0,'127.0.0.1',r));
try {await runMcpStdio({daemonUrl:'http://127.0.0.1:'+host.address().port})}
finally {host.close();host.closeAllConnections()}
"""

SEARCH = {"name": "search_catalog", "description": "Search OpenDesign systems, template recipes and skills. Use a short keyword or slug. Returns exact od:// resource URIs.",
          "inputSchema": {"type": "object", "properties": {
              "query": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 20},
              "kind": {"type": "string", "enum": ["systems", "skills", "templates"]}},
              "additionalProperties": False}}
READ = {"name": "read_catalog", "description": "Read an exact OpenDesign resource URI returned by search_catalog.",
        "inputSchema": {"type": "object", "properties": {"uri": {"type": "string"}},
                        "required": ["uri"], "additionalProperties": False}}


def clean_env(extra):
    safe = {"PATH", "PATHEXT", "USERPROFILE", "HOME", "SYSTEMROOT", "SYSTEMDRIVE",
            "WINDIR", "COMSPEC", "LOCALAPPDATA", "APPDATA", "TEMP", "TMP", "LANG"}
    return {**{k: v for k, v in os.environ.items() if k.upper() in safe}, **extra}


def emit(stream, data):
    stream.write((json.dumps(data, ensure_ascii=True, separators=(",", ":")) + "\n").encode())
    stream.flush()


def response(seq, result):
    return {"jsonrpc": "2.0", "id": seq, "result": result}


def tool(text, error=False):
    return {"content": [{"type": "text", "text": text}], "isError": error}


def search(resources, args):
    kind = args.get("kind")
    limit = max(1, min(20, int(args.get("limit", 8))))
    words = args.get("query", "").casefold().split()
    matches = []
    for row in resources:
        uri = row["uri"]
        if not uri.startswith(PREFIX):
            continue
        group = ("systems" if uri.startswith(PREFIX[0]) else
                 "templates" if uri.startswith(PREFIX[1]+"template-") else "skills")
        if kind and group != kind:
            continue
        if all(word in (uri + " " + row["name"]).casefold() for word in words):
            matches.append({"uri": uri, "name": row["name"], "kind": group})
    return {"total": len(matches), "items": matches[:limit]}


def forward(packet, send):
    """Expose catalog and discovery only. Map resource reads for tools-only clients."""
    seq, method = packet.get("id"), packet.get("method")
    if method in ("initialize", "notifications/initialized", "ping"):
        return send(packet)
    if seq is None:
        return None
    if method in ("resources/list", "tools/list"):
        reply = send(packet)
        if "error" in reply:
            return reply
        result = reply["result"]
        if method == "tools/list":
            result["tools"] = [t for t in result["tools"] if t["name"] == "list_skills"] + [SEARCH, READ]
        else:
            result["resources"] = [x for x in result["resources"] if x["uri"].startswith(PREFIX)]
        return reply
    params = packet.get("params", {})
    name, args = params.get("name"), params.get("arguments", {})
    if method == "tools/call" and name == "list_skills":
        return send(packet)
    if method == "tools/call" and name == SEARCH["name"]:
        data = send({**packet, "method": "resources/list", "params": {}})
        if "error" in data:
            return data
        return response(seq, tool(json.dumps(search(data["result"]["resources"], args))))
    if method == "resources/read" or (method == "tools/call" and name == READ["name"]):
        uri = (params if method == "resources/read" else args).get("uri", "")
        if isinstance(uri, str) and uri.startswith(PREFIX):
            data = send({**packet, "method": "resources/read", "params": {"uri": uri}})
            if method == "resources/read" or "error" in data:
                return data
            body = data["result"]["contents"][0]["text"]
            return response(seq, tool(body or "Empty catalog entry", not bool(body.strip())))
    return {"jsonrpc": "2.0", "id": seq, "error": {"code": -32601, "message": "Read-only OpenDesign catalog"}}


def close(proc):
    try:
        proc.stdin.close()
    except BrokenPipeError:
        pass
    try:
        proc.wait(5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    proc.stdout.close()


def design():
    child = subprocess.Popen([node(), "--input-type=module", "-e", HOST], cwd=ROOT,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=clean_env({}))

    def send(packet):
        emit(child.stdin, packet)
        if "id" not in packet:
            return None
        for line in child.stdout:
            result = json.loads(line)
            if result.get("id") == packet["id"]:
                if packet["method"] == "initialize" and "result" in result:
                    result["result"]["instructions"] = "Read-only OpenDesign catalog. Use search_catalog then read_catalog. No generation or project writes."
                return result
        raise RuntimeError("OpenDesign stdio process closed")

    try:
        for line in sys.stdin.buffer:
            packet = json.loads(line)
            try:
                reply = forward(packet, send)
            except (ValueError, TypeError, KeyError, AttributeError, IndexError):
                reply = {"jsonrpc": "2.0", "id": packet.get("id"),
                         "error": {"code": -32602, "message": "Invalid catalog parameters or response"}}
            if reply is not None:
                emit(sys.stdout.buffer, reply)
    finally:
        close(child)
    return child.returncode


def inspect_connection(name, call):
    hello = call("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                "clientInfo": {"name": "director-doctor", "version": "1"}})
    expected = "open-design" if name == DESIGN else "openmotion"
    if hello["serverInfo"]["name"] != expected or hello.get("protocolVersion") != PROTOCOL:
        raise RuntimeError("Unexpected server or protocol")
    call("notifications/initialized", {})
    names = []
    cursor = None
    for _ in range(32):
        listing = call("tools/list", {"cursor": cursor} if cursor else {})
        names.extend(t["name"] for t in listing["tools"])
        cursor = listing.get("nextCursor")
        if not cursor:
            break
    if cursor or not names:
        raise RuntimeError("No complete tool catalog")
    details = {"server": expected, "version": hello["serverInfo"]["version"],
               "protocol": PROTOCOL, "tools": names, "tool_count": len(names)}
    if name == DESIGN:
        if not {"list_skills", "search_catalog", "read_catalog"}.issubset(names):
            raise RuntimeError("Missing OpenDesign catalog tools")

        def catalog(method, **args):
            result = call("tools/call", {"name": method, "arguments": args})
            if result.get("isError"):
                raise RuntimeError("OpenDesign read failed")
            return result["content"][0]["text"]

        skills = json.loads(catalog("list_skills"))["skills"]
        systems = json.loads(catalog("search_catalog", kind="systems", limit=1))
        if not skills or not systems["total"]:
            raise RuntimeError("No OpenDesign skills or systems")
        uri = systems["items"][0]["uri"]
        body = catalog("read_catalog", uri=uri)
        details.update(systems=systems["total"], skills_and_recipes=len(skills))
    else:
        if "openmotion_list_templates" not in names:
            raise RuntimeError("Missing OpenMotion template discovery")
        resources = call("resources/list", {})["resources"]
        uri = next(r["uri"] for r in resources if r["uri"].startswith("openmotion://workflow/"))
        body = call("resources/read", {"uri": uri})["contents"][0]["text"]
        if not json.loads(body).get("content", "").strip():
            raise RuntimeError("Empty OpenMotion workflow")
        details["resources"] = len(resources)
    if not body.strip():
        raise RuntimeError("Empty read")
    return dict(details, read=uri, bytes=len(body.encode()),
                sha256=hashlib.sha256(body.encode()).hexdigest(), ok=True)


def probe(name, spec, timeout=120, check=inspect_connection):
    deadline = time.monotonic() + timeout
    proc = subprocess.Popen([spec["command"], *spec["args"]], env=clean_env(spec["env"]),
                            cwd=spec["cwd"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL)
    messages = queue.Queue()

    def reader():
        try:
            for line in proc.stdout:
                messages.put(line)
        finally:
            messages.put(None)

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()
    seq = 0

    def call(method, params):
        nonlocal seq
        seq += 1
        message = {"method": method, "params": params, "jsonrpc": "2.0"}
        if not method.startswith("notifications/"):
            message["id"] = seq
        emit(proc.stdin, message)
        if "id" not in message:
            return
        while True:
            try:
                line = messages.get(timeout=max(0, deadline - time.monotonic()))
            except queue.Empty:
                raise TimeoutError("Timeout during " + method) from None
            if line is None:
                raise RuntimeError("Server closed during " + method)
            result = json.loads(line)
            if result.get("id") != seq:
                continue
            if "error" in result:
                raise RuntimeError("MCP error during " + method)
            return result["result"]

    try:
        return check(name, call)
    finally:
        close(proc)
        thread.join(timeout=1)


def doctor():
    specs = servers()
    results = {}
    for name in (DESIGN, MOTION):
        start = time.monotonic()
        if name not in specs:
            results[name] = {"ok": False, "error": "Missing local runtime. See MCP.md."}
            continue
        try:
            results[name] = probe(name, specs[name])
        except Exception as exc:
            results[name] = {"ok": False, "error": str(exc) if isinstance(exc, (RuntimeError, TimeoutError)) else type(exc).__name__}
        results[name]["seconds"] = round(time.monotonic() - start, 3)
    try:
        motion_studio = studio_status()
    except Exception as exc:
        motion_studio = {"ok": False, "error": str(exc)[:160]}
    return {"ok": all(item["ok"] for item in results.values()), "servers": results, "motion_studio": motion_studio}



OD_REF = "5898d2fe6b4fe3696dac5b813a52a2ddeabbff45"
OD_DEPENDENCIES = (
    "@modelcontextprotocol/sdk@1.29.0", "zod@4.4.2", "zod@3.25.76", "ajv@8.20.0",
    "ajv-formats@3.0.1", "fast-deep-equal@3.1.3", "fast-uri@3.1.5",
    "json-schema-traverse@1.0.0", "require-from-string@2.0.2", "json-schema-typed@8.0.2",
    "zod-to-json-schema@3.25.2", "eventsource-parser@3.0.8",
)
# Restrict the bundle to the reachable upstream MCP graph. No package install hooks.
BUILD = r"""
const esbuild = require(process.argv[2]);
const fs=require("node:fs"),p=require("node:path").posix;
const src=JSON.parse(fs.readFileSync("modules.json","utf8"));
const options={bundle:true,format:"esm",platform:"node",target:"node24",outfile:"od-stdio.mjs",banner:{js:'import { createRequire as makeRequire } from "node:module";const require=makeRequire(import.meta.url);'},entryPoints:["apps/daemon/src/mcp.ts"],
plugins:[{name:"upstream",setup(b){
 b.onResolve({filter:/.*/},args=>{
 let s=args.path;
 if(require("node:module").isBuiltin(s))return {path:s,external:true};
 if(s.startsWith("."))s=p.join(p.dirname(args.importer),s);
 else if(s==="@open-design/contracts")s="packages/contracts/src/index.ts";
 else if(s.startsWith("@modelcontextprotocol/sdk/"))s=s.replace("@modelcontextprotocol/sdk/","npm/@modelcontextprotocol/sdk/dist/esm/");
 else if(s==="zod"&&args.importer.startsWith("packages/contracts/"))s="npm/zod3/index.js";
 else if(s==="zod-to-json-schema")s="npm/zod-to-json-schema/dist/esm/index.js";
 else if(!s.startsWith("apps/"))s="npm/"+s;
 const m=src[s+"/package.json"]&&JSON.parse(src[s+"/package.json"]).main;
 const target=[s,s.replace(/\.js$/,".ts"),s+".ts",s+".js",s+".json",s+"/index.js",s+"/index.ts",m&&p.join(s,m)].find(k=>src[k]!==undefined);
 if(!target)throw Error("Missing "+s+" from "+args.importer);
 return {path:target,namespace:"upstream"}
 });
 b.onLoad({filter:/.*/,namespace:"upstream"},args=>({contents:src[args.path],loader:args.path.endsWith(".json")?"json":args.path.endsWith(".ts")?"ts":"js"}))
}}]};
esbuild.build(options).then(()=>console.log("built",fs.statSync(options.outfile).size)).catch(()=>process.exitCode=1);
"""


def prepare():
    """Build the pinned OpenDesign server from source once, without a global install."""
    if all((ROOT / name).is_file() for name in (RUNTIME, CATALOG)):
        print("OpenDesign runtime already present. Run doctor for a live check.")
        return 0
    if any((ROOT / name).exists() for name in (RUNTIME, CATALOG)):
        raise RuntimeError("Partial OpenDesign build exists. Preserve or move it before preparing.")
    import base64
    import concurrent.futures
    import io
    import tarfile
    import tempfile
    import urllib.request
    import yaml  # Only needed for the build. Uses SafeLoader for the upstream pnpm lock.

    source = Path(os.environ.get("DIRECTOR_OPENDESIGN") or recorded().get("DIRECTOR_OPENDESIGN")
                  or r"D:\SkillRepos\nexu-io_open-design")
    esbuild = motion_path() / "node_modules/esbuild"
    if not node() or not esbuild.is_dir() or not source.is_dir():
        raise RuntimeError("Missing Node, OpenDesign source, or OpenMotion esbuild. See MCP.md.")
    ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="build-") as work:
        stage = Path(work)
        archive = stage / "source.tar"
        paths = ["apps/daemon/src", "packages/contracts", "pnpm-lock.yaml", "LICENSE",
                 "skills", "design-templates", "design-systems"]
        subprocess.run(["git", "-C", str(source), "archive", "--output", str(archive),
                        OD_REF, "--", *paths], check=True)
        code, catalog = {}, {}
        with tarfile.open(archive, mode="r|", bufsize=4194304) as tf:
            for m in tf:
                if not m.isfile():
                    continue
                key = m.name
                if key == "pnpm-lock.yaml":
                    lock = yaml.load(tf.extractfile(m), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
                elif key == "LICENSE":
                    code[key] = tf.extractfile(m).read().decode("utf8")
                elif key.startswith(("apps/daemon/src/mcp", "apps/daemon/src/integrations/",
                                     "apps/daemon/src/artifacts/", "packages/contracts/")):
                    if key.endswith((".ts", ".tsx", ".js", ".json")):
                        code[key] = tf.extractfile(m).read().decode("utf8", "replace")
                elif (key.count("/") == 2 and key.startswith(("skills/", "design-templates/", "design-systems/"))
                      and key.endswith(("/DESIGN.md", "/SKILL.md"))):
                    catalog[key] = tf.extractfile(m).read().decode("utf8", "replace")
        if not any(key.startswith("design-systems/") for key in catalog):
            raise RuntimeError("Missing design catalog")

        def fetch(package):
            name, version = package.rsplit("@", 1)
            url = "https://registry.npmjs.org/" + name + "/-/" + name.split("/")[-1] + "-" + version + ".tgz"
            with urllib.request.urlopen(url, timeout=60) as r:
                payload = r.read()
            checksum = "sha512-" + base64.b64encode(hashlib.sha512(payload).digest()).decode()
            if checksum != lock["packages"][package]["resolution"]["integrity"]:
                raise ValueError("Integrity mismatch for " + package)
            prefix = "zod3" if package == "zod@3.25.76" else name
            with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as tf:
                return {"npm/" + prefix + "/" + m.name[8:]: tf.extractfile(m).read().decode("utf8", "replace")
                        for m in tf if m.isfile() and m.name.startswith("package/") and
                        m.name.endswith((".js", ".mjs", ".cjs", ".json", "LICENSE", "LICENSE.txt"))}

        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            for files in pool.map(fetch, OD_DEPENDENCIES):
                code.update(files)
        for name, data in (("modules.json", code), (CATALOG, catalog)):
            (stage / name).write_text(json.dumps(data, separators=(",", ":")), encoding="utf8")
        subprocess.run([node(), "-", str(esbuild)], input=BUILD.encode(), cwd=stage,
                       check=True, env=clean_env({}))
        licenses = {key: text for key, text in code.items() if key.endswith(("LICENSE", "LICENSE.txt"))}
        (stage / "licenses.json").write_text(json.dumps(licenses), encoding="utf8")
        for name in ("licenses.json", CATALOG, RUNTIME):
            with (ROOT / name).open("xb") as dest:
                dest.write((stage / name).read_bytes())
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("doctor", "design", "config", "patch", "prepare"))
    action = parser.parse_args().action
    if action == "prepare":
        return prepare()
    if action == "design":
        return design()
    if action == "config":
        print(json.dumps({"mcpServers": servers()}, indent=2))
    elif action == "patch":
        print(patch(), end="")
    else:
        report = doctor()
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
