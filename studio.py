"""Connect runtime tools to Director. Always generate absolute paths for the current machine."""
import argparse, json, os, subprocess, sys, re
from pathlib import Path
from direction import HERE
from catalog import CREATIVE, node, skills, public_find, search, document, resolve
from receipts import need, read

STATE=Path(os.getenv("DIRECTOR_STATE",HERE/".state")).resolve()
HARNESS=CREATIVE/"eve/eve-kit"
MIX=CREATIVE/"eve/tools/eve"

def sources():
    settings={"lci-director":{"command":sys.executable,"args":["-B",str(HERE/"bridge.py")]}}
    from direction import foundry
    root=foundry()
    if root: settings["lci-director"]["args"]+=["--foundry",str(root)]
    if (HARNESS/"mcp.mjs").is_file():
        settings["eve-harness"]={"command":node(),"args":[str(HARNESS/"mcp.mjs"),"--read-only"],
                                 "env":{"EVE_HOME":str(STATE/"eve-store")}}
    if (MIX/"dist/index.js").is_file():
        settings["eve-mix"]={"command":node(),"args":[str(HERE/"eve.mjs"),"mix-mcp"]}
    ffmpeg_server=CREATIVE/"ffmpeg/skills/ffmpeg-skill/mcp/server.py"
    if ffmpeg_server.is_file():
        settings["ffmpeg"]={"command":sys.executable,"args":[str(ffmpeg_server)],
                            "env":{"FFMPEG_SKILL_MCP_FULL":"1"}}
    return settings

def extra_patch(include_director=False):
    rows=[]
    for key,item in sources().items():
        if not include_director and key=="lci-director": continue
        extra={"toolCallTimeoutMs":1800000} if key=="ffmpeg" else {}
        rows.append({"id":"mcp-"+key,"name":"@deepseek-ai/dsh-mcp-client","config":{
            "serverName":key,"transport":"stdio",**item,"toolLoading":"on-demand","startupTimeoutMs":60000,**extra}})
    endpoint=os.getenv("DIRECTOR_EVE_MCP_URL")
    if endpoint:
        need(re.fullmatch(r"http://127\.0\.0\.1:[1-9][0-9]{0,4}/eve/v1/mcp",endpoint) and
             int(endpoint.split(":")[2].split("/")[0])<=65535,"Use the local Eve MCP endpoint")
        rows.append({"id":"mcp-eve-native","name":"@deepseek-ai/dsh-mcp-client","config":{
            "serverName":"eve-native","transport":"streamable-http","url":endpoint,"toolLoading":"on-demand"}})
    roots=[str(HERE/"plugin/skills")]
    if (CREATIVE/"packs").is_dir(): roots.append(str(CREATIVE/"packs"))
    rust=CREATIVE/"fframes/skills"
    if (rust/"fframes-video/SKILL.md").is_file(): roots.append(str(rust))
    ffmpeg_root=CREATIVE/"ffmpeg/skills"
    if (ffmpeg_root/"ffmpeg-skill/SKILL.md").is_file(): roots.append(str(ffmpeg_root))
    hyperframes_root=CREATIVE/"hyperframes/skills"
    if (hyperframes_root/"reverse-any-video/SKILL.md").is_file(): roots.append(str(hyperframes_root))
    if include_director:
        # Overlay for an existing mdl profile. Preserve existing skill roots and Open* servers.
        return "- insert: "+json.dumps(rows)+"\n"
    patch="- id: skill-filesystem\n  config:\n    customSkillDirs: "+json.dumps(roots)+"\n"
    if rows: patch+="- insert: "+json.dumps(rows)+"\n"
    return patch

def remote(name,q):
    need(name in ("templates","parts","styles","exchange","doctor"),"Unknown Eve read")
    proc=subprocess.run([node(),str(HERE/"eve.mjs"),name,q],capture_output=True,timeout=40)
    need(proc.returncode==0,"Eve tool unavailable. Run eve_install.py and check the selected build.")
    r=json.loads(proc.stdout)
    if name=="doctor": r.pop("templates",None)
    return r

def health():
    import engines, creative_mcp, workspace_inputs
    from catalog import PINNED
    available=skills()
    res={"team":{"enabled":True,"lead":1,"maximum_children":7,"depth":1,"effort":"max"},
         "skills":len(available),"pinned":len(PINNED.keys()&available.keys()),"missing":sorted(PINNED.keys()-available.keys()),
         "registry_installed":(CREATIVE/"registry/node_modules/skills/package.json").exists(),
         "configured":sorted(set(sources()) | set(creative_mcp.servers())),"engines":engines.doctor(),
         "inputs":workspace_inputs.summary()}
    try:res["motion_studio"]=creative_mcp.studio_status()
    except Exception as exc:res["motion_studio"]={"state":"error","error":str(exc)[:160]}
    if (HARNESS/"web/catalog.json").exists():res["eve"]=remote("doctor","")
    return res

def configure():
    """No mutation of existing accounts or profiles."""
    import native
    from direction import foundry
    STATE.mkdir(parents=True,exist_ok=True)
    rows=sources()
    import creative_mcp
    creative_mcp.record()
    if hasattr(creative_mcp,"servers"):
        extra=creative_mcp.servers()
        if isinstance(extra,dict):
            for k,v in extra.items():
                if isinstance(v,dict) and "command" in v: rows[k]={x:v[x] for x in ("command","args","env","cwd","toolCallTimeoutMs","startupTimeoutMs") if x in v}
    outputs={"director.mcp.json":json.dumps({"mcpServers":rows},indent=2),
             "director-native.patch.yml":native.config(foundry()),
             "director-mdl.patch.yml":extra_patch(True)}
    for file,data in outputs.items(): (STATE/file).write_text(data,encoding="utf8")
    # A local plugin contains the instructions and machine-specific server commands.
    import shutil
    plugin=STATE/"director-plugin"
    shutil.copytree(HERE/"plugin",plugin,dirs_exist_ok=True)
    # Only an explicit plugin host receives the worker port. Keep the native model prefix stable.
    worker={"command":sys.executable, "args":["-B",str(HERE/"agent.py"),"serve"],
            "env":{"DIRECTOR_STATE":str(STATE)}}
    config={"mcpServers":dict(rows,director_local=worker)}
    (plugin/".mcp.json").write_text(json.dumps(config,indent=2),encoding="utf8")
    return {"files":[str(STATE/p) for p in outputs],"mcp":sorted(rows),"plugin":str(plugin)}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("verb",choices=["doctor","configure","search","read","find","route","templates","parts","styles","exchange"])
    a.add_argument("query",nargs="?",default="")
    a.add_argument("--lane",default="motion")
    o=a.parse_args()
    funcs={"doctor":health,"configure":configure,"search":lambda:search(o.query),"read":lambda:document(o.query),
           "route":lambda:resolve(o.lane,o.query),"find":lambda:public_find(o.query)}
    result=funcs[o.verb]() if o.verb in funcs else remote(o.verb,o.query)
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    try: main()
    except (ValueError,KeyError,OSError,subprocess.SubprocessError) as exc: sys.exit(str(exc))
