"""Exercise read-only calls on the configured MCP servers without invoking a model."""
import json, sys
from pathlib import Path
from creative_mcp import inspect_connection, probe, PROTOCOL
from studio import STATE
from receipts import read,need

def check(name,call):
    if name in ("openmotion","opendesign"):return inspect_connection(name,call)
    hello=call("initialize",{"protocolVersion":PROTOCOL,"capabilities":{},"clientInfo":{"name":"director-inspect","version":"2"}})
    call("notifications/initialized",{})
    tools=call("tools/list",{})["tools"]
    names={t["name"] for t in tools}
    if name=="ffmpeg":
        need(len(names)>=41 and {"cut","join","render","probe"}.issubset(names),"Missing ffmpeg tools")
        return {"ok":True,"server":hello["serverInfo"]["name"],"tools":len(names),"reads":[]}
    tests={"lci-director":[("studio_read",{"address":"remotion-markup/compositions.md"}),
                           ("studio_search",{"query":"reverse-any-video"})],
           "eve-harness":[("eve_catalog",{})],
           "eve-mix":[("eve_search",{"kind":"component","q":"DataTable","status":"ready"})]}
    for tool,args in tests[name]:
        need(tool in names,"Missing tool "+tool)
        r=call("tools/call",{"name":tool,"arguments":args})
        need(not r.get("isError") and r.get("content"),"Read failed for "+tool)
    return {"ok":True,"server":hello["serverInfo"]["name"],"tools":len(names),"reads":[t for t,a in tests[name]]}

def main():
    import studio, creative_mcp, workspace_inputs
    cfg_path=STATE/"director.mcp.json"
    if cfg_path.is_file():
        config=read(cfg_path)["mcpServers"]
    else:
        config=studio.sources()
        extra=creative_mcp.servers()
        if isinstance(extra,dict):
            for k,v in extra.items():
                if isinstance(v,dict) and "command" in v: config[k]=v
    servers={}
    for name in ("opendesign","openmotion","lci-director","eve-harness","eve-mix","ffmpeg"):
        try:
            need(name in config,"Not installed")
            item=probe(name,{"env":{},"cwd":str(Path(__file__).resolve().parent)} | config[name],check=check)
            servers[name]={k:v for k,v in item.items() if k in ("ok","server","tools","reads","toolCount","bytes")}
        except (RuntimeError,ValueError,OSError,KeyError,TimeoutError,TypeError) as exc:
            servers[name]={"ok":False,"reason":str(exc)[:160]}
    output={"servers":servers,"inputs":workspace_inputs.summary()}
    print(json.dumps(output,indent=2))
    return int(any(not x.get("ok") for x in servers.values()))

if __name__=="__main__":sys.exit(main())
