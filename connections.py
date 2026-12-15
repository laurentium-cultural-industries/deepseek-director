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
    config=read(STATE/"director.mcp.json")["mcpServers"]
    result={}
    for name in ("opendesign","openmotion","lci-director","eve-harness","eve-mix"):
        try:
            need(name in config,"Not installed")
            item=probe(name,{"env":{},"cwd":str(Path(__file__).resolve().parent)} | config[name],check=check)
            result[name]={k:v for k,v in item.items() if k in ("ok","server","tools","reads","toolCount","bytes")}
        except (RuntimeError,ValueError,OSError,KeyError,TimeoutError,TypeError) as exc:
            result[name]={"ok":False,"reason":str(exc)[:160]}
    print(json.dumps(result,indent=2))
    return int(any(not x.get("ok") for x in result.values()))

if __name__=="__main__":sys.exit(main())
