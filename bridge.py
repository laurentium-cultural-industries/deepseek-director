"""Read-only stdio MCP server for the dsh team. No network or arbitrary file/tool execution."""
import json, sys, argparse
from pathlib import Path
from direction import LANES, PROJECTS
from library_index import search

def spec(name, desc, key, values=None):
    prop = {"type":"string","minLength":1,"maxLength":360}
    if values: prop["enum"] = list(values)
    return {"name":name,"description":desc,"inputSchema":{"type":"object",
        "properties":{key:prop},"required":[key],"additionalProperties":False}}

TOOLS = [spec("foundry_search","Find local Motion Foundry references and components by technique, title or material.","query"),
         spec("art_direction","Load the selected LCI production brief and proof preset.","lane",LANES),
         spec("project_target","Resolve an LCI Vercel project from the dated alias inventory. Check the route before use.","project",PROJECTS)]

def serve(msg, root):
    if "id" not in msg: return
    response = {"id":msg["id"],"jsonrpc":"2.0"}
    method = msg.get("method")
    p = msg.get("params") or {}
    if method=="initialize":
        v=p.get("protocolVersion")
        result={"protocolVersion":v if v in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25") else "2025-11-25",
                "capabilities":{"tools":{}},"serverInfo":{"name":"lci-director","version":"1.0.0"}}
    elif method=="ping": result={}
    elif method=="tools/list": result={"tools":TOOLS}
    elif method=="tools/call":
        name, args=p.get("name"),p.get("arguments",{})
        try:
            tool=next(t for t in TOOLS if t["name"]==name)
            key=tool["inputSchema"]["required"][0]
            if not isinstance(args,dict) or list(args)!=[key] or not isinstance(args[key],str) or not 1<=len(args[key].strip())<=360:
                raise ValueError("Invalid tool arguments")
            x=args[key]
            if name=="foundry_search":
                if not root or not root.is_dir(): raise ValueError("No Foundry root here. Ask the supervisor for the shortlist.")
                data=search(root,x,6)
            elif name=="art_direction":
                data=dict(zip(("preset","rules"),LANES[x]))
            else: data={"inventory_date":"2026-12-15",**PROJECTS[x]}
            result={"content":[{"type":"text","text":json.dumps(data,ensure_ascii=False)}]}
        except (StopIteration,KeyError,ValueError,OSError,TypeError):
            result={"isError":True,"content":[{"type":"text","text":"Unknown tool, invalid arguments or unavailable local catalogue."}]}
    else: return {**response,"error":{"code":-32601,"message":"Unsupported method"}}
    return {**response,"result":result}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--foundry", type=Path)
    root=parser.parse_args().foundry
    for line in sys.stdin.buffer:
        try: out=serve(json.loads(line),root)
        except (ValueError,TypeError,AttributeError):
            out={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Invalid message"}}
        if out: print(json.dumps(out),flush=True)

if __name__=="__main__": main()
