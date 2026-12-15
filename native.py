"""Isolated, pinned dsh headless adapter. The mdl backend stays separate."""
import json, os, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
from direction import HERE

VERSION = "0.3.0-rc.2"
MODULES = HERE / ".runtime/node_modules"

def auth_mode():
    mode=os.getenv("DIRECTOR_DSH_AUTH","environment")
    if mode not in ("environment","account"):
        raise ValueError("DIRECTOR_DSH_AUTH must be environment or account")
    return mode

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

def config(foundry=None, *, focused=False):
    import studio, creative_mcp
    args = ["-B",str(HERE/"bridge.py")]
    if foundry: args.extend(["--foundry",str(foundry)])
    account=auth_mode()=="account"
    provider="deepseek-account" if account else "deepseek-official"
    effort="high" if focused else "max"
    # The pinned basic compactor checks the smaller of ratio and available budget.
    ratio,keep=("0.0625",8192) if focused else ("0.125",24576)
    common = (account_patch() if account else "") + """- id: agent-default-model
  config:
    provider: """ + provider + """
    model: deepseek-flash
    reasoningEffort: """ + effort + """
- id: llm-deepseek
  config:
    reasoningEffort: """ + effort + """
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
""" + studio.extra_patch() + "\n" + creative_mcp.patch()

def runtime(home):
    node = MODULES / "node-win-x64/bin/node.exe" if os.name=="nt" else "node"
    cli = MODULES / "@deepseek-ai/dsh/lib/bin.js"
    pkg = cli.parent.parent / "package.json"
    if not pkg.exists() or json.loads(pkg.read_text(encoding="utf8"))["version"]!=VERSION:
        raise ValueError("Install the pinned local runtime first. See README.")
    home.mkdir(parents=True,exist_ok=True)
    env = dict(os.environ,DSH_HOME=str(home.resolve()),DSH_AGENTS_HOME=str((home / "agents").resolve()))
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
    expected=[b"mcp-lci-director",b"agent-team",b"deepseek-flash",b"maxActiveSubagents",b"reasoningEffort",b"defaultEnabled",b"customSkillDirs"]
    if not all(token in r.stdout for token in expected): raise ValueError("Profile output incomplete")
    return {"dsh":VERSION,"validated":True,"patch":str(patch),"auth":auth_mode(),"api_key_available":bool(env.get("DEEPSEEK_API_KEY"))}

def invoke(home,j,run,msg=None,sid=None):
    cmd,env=runtime(home)
    mode=auth_mode() if not msg else json.loads((run/"meta.json").read_text(encoding="utf8")).get("auth","environment")
    if mode=="environment" and not env.get("DEEPSEEK_API_KEY"):
        raise ValueError("Native headless needs DEEPSEEK_API_KEY on this machine. No request sent.")
    if not msg:
        if j.get("focus"):
            from focus import target,checksum
            if checksum(target(j["cwd"],j["focus"]))!=j["original"]:
                raise ValueError("Focus target changed since preparation")
        patch=config(j.get("foundry"),focused=bool(j.get("focus")))
        run.mkdir()
        for name in ("requests","responses"): (run/name).mkdir()
        (run/"STEER.md").write_text("# Supervisor\n",encoding="utf8")
        (run/"meta.json").write_text(json.dumps({"harness":"dsh","cwd":j["cwd"],"auth":mode,"focused":bool(j.get("focus"))}),encoding="utf8")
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
Read STEER.md in that folder before each edit and gate. It contains only the latest correction. Keep the original brief in force. For external dependencies, create the next requests/N.json with kind, tool, args and why. Check responses/N.json every 15s up to 40 times. Do independent work while waiting. Report an unresolved request as blocked. Write the delivery report to {run / 'result.md'}.
""" + (msg or (run.parent/"brief.md").read_text(encoding="utf8"))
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
