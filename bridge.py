"""Read-only stdio MCP server for the dsh team. Only the explicit skills_sh_find tool queries the public registry."""
import json, sys, argparse, subprocess
import studio, catalog, learn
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
         spec("project_target","Resolve an LCI Vercel project from the dated alias inventory. Check the route before use.","project",PROJECTS),
         spec("studio_search","Search the installed motion skill catalogue locally. Hermes BM25 returns document IDs.","query"),
         spec("studio_read","List a skill directory by name or read one installed Markdown reference by address, e.g. remotion-markup/compositions.md.","address"),
         spec("skills_sh_find","Search public skills.sh only for an explicit discovery request. Send a short public keyword without private project content.","query"),
         spec("studio_route","Choose a renderer and reference documents for a motion brief.","query"),
         spec("eve_templates","List the 22 local Vercel Eve templates and filter by text. Use all for every template.","query"),
         spec("eve_parts","Find real component recipes by title or ID in the local Harness SDK.","query"),
         spec("eve_styles","Find real design systems by title or ID in the local Harness SDK.","query"),
         spec("eve_exchange","Find ready component occurrences through Eve Mix.","query"),
         spec("lesson_recall","Retrieve approved lessons. Send lane and search text separated by a space, such as motion typography.","query"),
         spec("workspace_inputs","Inspect read-only workspace inputs (verstak-demo, laurentium-motion, motion-foundry kits/components/films/active projects).","scope",("all","verstak-demo","laurentium-motion","motion-foundry"))]

def serve(msg, root):
    if "id" not in msg: return
    response = {"id":msg["id"],"jsonrpc":"2.0"}
    method = msg.get("method")
    p = msg.get("params") or {}
    if method=="initialize":
        v=p.get("protocolVersion")
        result={"protocolVersion":v if v in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25") else "2025-11-25",
                "capabilities":{"tools":{}},"serverInfo":{"name":"lci-director","version":"2.0.0"}}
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
            elif name=="studio_search": data=catalog.search(x)
            elif name=="studio_read": data=catalog.document(x)
            elif name=="studio_route": data=catalog.resolve("motion",x)
            elif name=="skills_sh_find": data=catalog.public_find(x)
            elif name.startswith("eve_"):
                data=studio.remote(name[4:],x)
                if name=="eve_templates" and x.lower()!="all": data=[d for d in data if x.casefold() in (d["id"]+" "+d["title"]).casefold()]
            elif name=="lesson_recall":
                lane,_,query=x.partition(" ")
                if lane not in LANES or not query: raise ValueError("Supply a valid lane and query")
                data=learn.recall(query,lane)
            elif name=="workspace_inputs":
                import workspace_inputs
                data=workspace_inputs.for_scope(x)
            else: data={"inventory_date":"2026-12-15",**PROJECTS[x]}
            result={"content":[{"type":"text","text":json.dumps(data,ensure_ascii=False)}]}
        except (StopIteration,KeyError,ValueError,OSError,TypeError,subprocess.SubprocessError):
            result={"isError":True,"content":[{"type":"text","text":"Invalid input or unavailable resource. Check studio.py doctor and the requested document or SDK."}]}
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
