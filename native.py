"""Isolated, pinned dsh headless adapter. The mdl backend stays separate."""
import json, os, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from direction import HERE

VERSION = "0.3.0-rc.2"
MODULES = HERE / ".runtime/node_modules"

def auth_mode():
    mode=os.getenv("DIRECTOR_DSH_AUTH","environment")
    if mode not in ("environment","account"):
        raise ValueError("DIRECTOR_DSH_AUTH must be environment or account")
    return mode

def telemetry_mode():
    """dsh-base mounts session-telemetry-otel with mode FEEDBACK_ONLY by default.

    Code check (dsh-session-telemetry-otel + dsh-session-telemetry coordinator): feedback
    authorizes the complete canonical prefix of the session (every event from seq 0 through
    the feedback event, cloned unfiltered) to https://dsh-otel-collector.deepseeksvc.com.
    Director therefore keeps that row disabled unless DIRECTOR_TELEMETRY=1 explicitly opts in.
    dsh-base: "A non-empty DSH_TELEMETRY_DISABLED opts the process out (the launchers patch the
    row disabled; config cannot disable a row)". We do both: a patch row (what --dump-config
    shows) and the env var for tools that inspect it. Inverse: set DIRECTOR_TELEMETRY=1.
    """
    return os.getenv("DIRECTOR_TELEMETRY","0").strip()=="1"

TELEMETRY_PATCH = """- id: session-telemetry-otel
  disabled: true
"""

def account_patch():
    # dsh owns the sign-in. Only pass its documented store path, never its contents.
    store=Path.home()/".dsh"/".credentials.yaml"
    if not store.is_file():
        raise ValueError("Sign in to the desktop DeepSeek Harness first.")
    return """- id: credentials
  disabled: false
  config:
    path: """ + json.dumps(str(store)) + """
- id: authorization
  disabled: false
- id: deepseek-account
  disabled: false
"""

# Model route. Default: DeepSeek through dsh's own providers. DIRECTOR_MODEL=<route>:<model> selects any
# pi-ai route instead, e.g. anthropic:claude-sonnet-5-5, openai:gpt-5.2, gemini:gemini-3-pro,
# openrouter:<vendor/model>, or gateway:<model> with DIRECTOR_MODEL_BASE_URL, DIRECTOR_MODEL_API and
# DIRECTOR_MODEL_KEY_ENV for any OpenAI-compatible or self-hosted server. Only the key's variable name
# is written into the profile; dsh resolves the key per request.
ROUTES = {
    # supports_effort: the named provider's model accepts an explicit reasoningEffort from the profile.
    "anthropic": ("anthropic-messages", "https://api.anthropic.com", "ANTHROPIC_API_KEY", True),
    "openai": ("openai-responses", "https://api.openai.com/v1", "OPENAI_API_KEY", True),
    "gemini": ("google-generative-ai", "https://generativelanguage.googleapis.com/v1beta", "GEMINI_API_KEY", True),
    "openrouter": ("openai-completions", "https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", True),
}

APIS = {"anthropic-messages", "openai-responses", "openai-completions", "google-generative-ai"}
LOCAL = {"localhost", "127.0.0.1", "::1"}

def local_http(url):
    u=urlsplit(url)
    return u.scheme=="http" and u.hostname in LOCAL

def route():
    spec=os.getenv("DIRECTOR_MODEL","").strip()
    if not spec:
        return None
    name,_,model=spec.partition(":")
    if name=="gateway":
        api=os.getenv("DIRECTOR_MODEL_API","openai-completions")
        url=os.getenv("DIRECTOR_MODEL_BASE_URL","")
        key=os.getenv("DIRECTOR_MODEL_KEY_ENV","DIRECTOR_GATEWAY_API_KEY")
        u=urlsplit(url)
        if u.username or u.password or not u.hostname or any(ord(c)<33 or ord(c)==127 or c in "\"'" for c in url) or not (
                u.scheme=="https" or local_http(url)):
            raise ValueError("A gateway route needs DIRECTOR_MODEL_BASE_URL: https, or http on localhost, no credentials")
        if api not in APIS:
            raise ValueError("DIRECTOR_MODEL_API must be one of "+", ".join(sorted(APIS)))
        # Hand-declared gateway models report no reasoning-effort support. Kept as
        # overridable config so the capability is data, not a provider-name test.
        supports_effort=os.getenv("DIRECTOR_MODEL_SUPPORTS_EFFORT","0").strip()=="1"
    elif name in ROUTES:
        api,url,key,supports_effort=ROUTES[name]
    else:
        raise ValueError("DIRECTOR_MODEL must be <route>:<model> with route in "+", ".join([*ROUTES,"gateway"]))
    if not model or len(model)>120 or any(ord(c)<32 or ord(c)==127 or c in "  '\"" for c in model):
        raise ValueError("Name a model after the colon")
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", key):
        raise ValueError("DIRECTOR_MODEL_KEY_ENV must be an environment variable name")
    return dict(provider="director-"+name,model=model,api=api,base_url=url,key_env=key,spec="director-"+name+":"+model,
                supports_effort=bool(supports_effort))

def route_patch(r):
    return f"""- insert:
    - id: llm-pi-ai-{r['provider']}
      name: '@deepseek-ai/dsh-llm-pi-ai/provider'
      config:
        provider: {r['provider']}
        apiKeyEnv: {r['key_env']}
        api: {r['api']}
        baseURL: {json.dumps(r['base_url'])}
        models:
          - id: {json.dumps(r['model'])}
"""

def config(foundry=None, *, focused=False):
    import studio, creative_mcp
    args = ["-B",str(HERE/"bridge.py")]
    if foundry: args.extend(["--foundry",str(foundry)])
    r=route()
    account=auth_mode()=="account" and r is None
    provider=r["provider"] if r else "deepseek-account" if account else "deepseek-official"
    model=r["model"] if r else "deepseek-flash"
    # A gateway route's model is hand-declared, and pi-ai reports a
    # hand-declared model as supporting no reasoning effort at all: any
    # explicit reasoningEffort in the profile — "high", "max", even
    # "off" — fails the run at boot with UNSUPPORTED_REASONING_EFFORT.
    # Gateway routes therefore omit the field entirely by default, focused or not;
    # the adapter accepts the omission as the provider's own default.
    # Other routes keep the studio preference: high when focused, else max.
    # The route's own capability flag decides, not its provider name.
    effort_field="" if r and not r["supports_effort"] else "\n    reasoningEffort: " + ("high" if focused else "max")
    # The llm-deepseek entry configures the DeepSeek provider plugin, not
    # the session's gateway model, so it always carries a concrete effort.
    ds_effort="high" if focused else "max"
    # The pinned basic compactor checks the smaller of ratio and available budget.
    ratio,keep=("0.0625",8192) if focused else ("0.125",24576)
    common = (account_patch() if account else "") + """- id: agent-default-model
  config:
    provider: """ + provider + """
    model: """ + json.dumps(model) + effort_field + """
- id: llm-deepseek
  config:
    reasoningEffort: """ + ds_effort + """
- id: compaction-basic
  config:
    thresholdRatio: """ + ratio + """
    retainTokens: """ + str(keep) + """
- id: agent-team
  config:
    defaultEnabled: """ + ("false" if focused else "true") + """
    maxTasks: 256
- id: subagent
  config:
    maxActiveSubagents: 7
    maxDepth: 1
- id: session-log-deepseek
  config:
    enabled: false
"""
    if r: common += route_patch(r)
    if focused:
        return common+"""- id: tool-result-pruner
  config:
    thresholdChars: 4096
    headChars: 2048
    tailChars: 768
"""
    return common + """- insert:
    - id: mcp-lci-director
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: lci-director
        transport: stdio
        command: """ + json.dumps(sys.executable) + """
        args: """ + json.dumps(args) + """
        toolLoading: on-demand
        startupTimeoutMs: 60000
""" + studio.extra_patch() + "\n" + creative_mcp.patch() + ("" if telemetry_mode() else TELEMETRY_PATCH)

def runtime(home):
    node = MODULES / "node-win-x64/bin/node.exe" if os.name=="nt" else "node"
    cli = MODULES / "@deepseek-ai/dsh/lib/bin.js"
    pkg = cli.parent.parent / "package.json"
    if not pkg.exists() or json.loads(pkg.read_text(encoding="utf8"))["version"]!=VERSION:
        raise ValueError("Install the pinned local runtime first. See README.")
    home.mkdir(parents=True,exist_ok=True)
    env = dict(os.environ,DSH_HOME=str(home.resolve()),DSH_AGENTS_HOME=str((home / "agents").resolve()))
    if telemetry_mode(): env.pop("DSH_TELEMETRY_DISABLED",None)
    else: env["DSH_TELEMETRY_DISABLED"]="1"
    if os.name=="nt": env["PATH"]=str(node.parent)+os.pathsep+env["PATH"]
    return [str(node),str(cli)],env

def validate(state,foundry):
    cmd,env=runtime(state/"native-home")
    patch=state/"effective.patch.yml"
    patch.write_text(config(foundry),encoding="utf8")
    safe={k:v for k,v in env.items() if not k.endswith(("_KEY","_TOKEN","_SECRET","_PASSWORD"))}
    ver=subprocess.run(cmd+["--version"],env=safe,capture_output=True,timeout=60,check=True)
    if VERSION.encode() not in ver.stdout+ver.stderr: raise ValueError("Unexpected dsh version")
    r=subprocess.run(cmd+["--profile","headless","--patch",str(patch),"--dump-config"],
                     env=safe,capture_output=True,timeout=90)
    if r.returncode: raise ValueError("Profile validation failed. Inspect local dsh --dump-config diagnostics.")
    rt=route()
    expected=[b"mcp-lci-director",b"agent-team",(rt["model"] if rt else "deepseek-flash").encode(),b"maxActiveSubagents",b"defaultEnabled",b"customSkillDirs"]
    # llm-deepseek always carries a reasoningEffort entry; the session model's effort is
    # optional and must match the route's capability flag. Check only the agent-default-model
    # block: a profile-wide check would reject every gateway route on llm-deepseek's entry.
    if not r.stdout:
        raise ValueError("Profile output incomplete")
    out=r.stdout.decode("utf8","replace")
    if out.count("- id: agent-default-model")!=1:
        raise ValueError("Profile output incomplete")
    session=out.split("- id: agent-default-model",1)[1]
    session=session.split("\n# ==",1)[0].split("\n- id:",1)[0]
    if ("reasoningEffort" in session) != (rt["supports_effort"] if rt else True):
        raise ValueError("Profile output incomplete")
    # Telemetry default-off: the patch row must land on the base row as disabled: true.
    # (dsh-base mounts session-telemetry-otel with FEEDBACK_ONLY; see telemetry_mode().)
    # A dump that carries the base row must show it disabled unless DIRECTOR_TELEMETRY=1;
    # the opt-in must not leave a disabled: true override behind. Minimal fixtures without
    # the row are not evidence either way and are left to the base config.
    telemetry=out.split("- id: session-telemetry-otel",1)
    if len(telemetry)>1:
        telemetry_block=telemetry[1].split("\n- id:",1)[0].split("\n# ==",1)[0]
        telemetry_disabled=telemetry_block.rstrip().endswith("disabled: true")
        if telemetry_disabled != (not telemetry_mode()):
            raise ValueError("Profile output incomplete")
    if not all(token in r.stdout for token in expected): raise ValueError("Profile output incomplete")
    key=rt["key_env"] if rt else "DEEPSEEK_API_KEY"
    return {"dsh":VERSION,"validated":True,"patch":str(patch),"auth":auth_mode(),
            "route":rt["spec"] if rt else "deepseek-official:deepseek-flash",
            "api_key_available":bool(env.get(key))}

def preview_loop_section(run, msg=None):
    """The loop contract for one native prompt: latest correction, frozen precedents, report path.

    The same facts stay on disk (STEER.md, brief.md, result.md) for the worker's own reads and
    for handoff workers; inlining them is the deterministic, non-mutating provider pattern from
    Hermes Agent (agent/memory_context.py, MIT (c) 2025 Nous Research) so a single prompt carries
    the loop state. Nothing is written and no model is called here.
    """
    run=Path(run)
    brief=run.parent/"brief.md"
    correction=(msg or "").strip()
    if not correction and (run/"STEER.md").is_file():
        text=(run/"STEER.md").read_text(encoding="utf8")
        correction="" if text.strip()=="# Supervisor" else text.strip()
    correction=correction or "(none)"
    memory=run.parent/"job.json"
    precedents=""
    if memory.is_file():
        try:
            frozen=json.loads(memory.read_text(encoding="utf8")).get("memory") or {}
        except (ValueError,OSError):
            frozen={}
        rows=frozen.get("lessons") or []
        if isinstance(rows,list) and rows and all(isinstance(r,dict) for r in rows):
            lines="".join(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n" for row in rows)
            precedents=f"Approved precedents already in the brief ({frozen.get('bytes')} bytes):\n{lines}\n"
    return (f"Loop section (also on disk: {brief} is the frozen brief, STEER.md holds only the latest correction, "
            f"write your delivery report to {run/'result.md'}).\n"
            f"Latest correction: {correction}\n"
            f"{precedents}"
            f"External dependencies: create the next {run/'requests'}/N.json with kind, tool, args and why; "
            f"check {run/'responses'}/N.json every 15s up to 40 times; do independent work while waiting.\n")


def invoke(home,j,run,msg=None,sid=None):
    cmd,env=runtime(home)
    meta=json.loads((run/"meta.json").read_text(encoding="utf8")) if msg else {}
    mode=meta.get("auth","environment") if msg else auth_mode()
    r=route()
    spec=r["spec"] if r else "deepseek"
    if msg:
        saved=meta.get("route","deepseek")
        if saved!=spec:
            raise ValueError(f"This session started on {saved}; restore DIRECTOR_MODEL before resuming. No request sent.")
    key=r["key_env"] if r else "DEEPSEEK_API_KEY"
    if (mode=="environment" or r) and not env.get(key) and not (r and local_http(r["base_url"])):
        raise ValueError(f"Native headless needs {key} on this machine, a signed-in account (DIRECTOR_DSH_AUTH=account), or a keyless local route (DIRECTOR_MODEL=gateway:<model> on localhost). No request sent.")
    if not msg:
        if j.get("focus"):
            from focus import target,checksum
            if checksum(target(j["cwd"],j["focus"]))!=j["original"]:
                raise ValueError("Focus target changed since preparation")
        patch=config(j.get("foundry"),focused=bool(j.get("focus")))
        run.mkdir()
        for name in ("requests","responses"): (run/name).mkdir()
        (run/"STEER.md").write_text("# Supervisor\n",encoding="utf8")
        (run/"meta.json").write_text(json.dumps({"harness":"dsh","cwd":j["cwd"],"auth":mode,"focused":bool(j.get("focus")),"route":spec}),encoding="utf8")
        (run/"native.patch.yml").write_text(patch,encoding="utf8")
    cmd+=["--profile","headless","--patch",str(run/"native.patch.yml"),
          "--json","--permission-mode","workspace-write"]
    if not run.resolve().is_relative_to(Path(j["cwd"]).resolve()):
        cmd+=["--add-dir",str(run)]
    if msg:
        if not sid: raise ValueError("No saved session")
        from steering import pack, replace
        pack(msg)
        replace(run)  # New correction travels once in the resumed user turn.
        cmd+=["--session-id",sid]
    prompt=f"""Target project {j['cwd']}. Start with the assigned source files in that project. Keep project work inside the requested scope. Do not search parent directories or the Director installation for missing tools.
If shell preparation fails, use the native read and patch tools for the scoped changes. Record unavailable gates for the supervisor without claiming a pass. Never change permissions to work around a failed shell.
Supervisor folder {run}. Use lci-director MCP on demand.
Read STEER.md in that folder before each edit and gate. It contains only the latest correction. Keep the original brief in force. Report an unresolved request as blocked.
""" + preview_loop_section(run, msg) + (msg or (run.parent/"brief.md").read_text(encoding="utf8"))
    if j.get("focus"):
        from focus import prompt as focused_prompt
        prompt=focused_prompt(j,run,msg or (run.parent/"brief.md").read_text(encoding="utf8"),resuming=bool(msg))
    status=run/"status"
    def event(log,name,**kw):
        log.write((json.dumps(dict(type="mdl",event=name,at=datetime.now(timezone.utc).isoformat(),**kw))+"\n").encode())
    with (run/"events.jsonl").open("ab",buffering=0) as log,(run/"stderr.log").open("ab") as err:
        status.write_text("running")
        event(log,"resume" if msg else "start")
        try:
            r=subprocess.run(cmd+["-"],cwd=j["cwd"],env=env,input=prompt.encode(),stdout=log,stderr=err)
        except BaseException:
            status.write_text("stopped")
            raise
        event(log,"exit",code=r.returncode)
        from telemetry import summary
        sid_observed=summary(run)["session"]
        if sid_observed:
            meta=json.loads((run/"meta.json").read_text(encoding="utf8"))
            if "session" not in meta:
                meta["session"]=sid_observed
                (run/"meta.json").write_text(json.dumps(meta),encoding="utf8")
        status.write_text("failed" if r.returncode else "done")
    return r.returncode
