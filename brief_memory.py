"""A frozen, size-bounded supplement for a new brief. Never called on resume."""
import json
from receipts import need, digest, read

MAX_BYTES=1024
TITLE="\n\nApproved precedents. Current task and permissions take priority.\n"

def freeze(j, base, enabled):
    from relevance import select
    rows=[]
    block=""
    if enabled and not j["attached"]:
        query=j["task"]+" "+j.get("cause","")
        for pair in select(query,j["lane"],base=base,limit=2):
            line=json.dumps(pair,ensure_ascii=False,separators=(",",":"))+"\n"
            candidate=(block or TITLE)+line
            if len(candidate.encode("utf-8"))<=MAX_BYTES:
                rows.append(pair)
                block=candidate
    j["memory"]={"mode":"attached" if j["attached"] else "auto" if enabled else "off",
                 "max_bytes":MAX_BYTES,"bytes":len(block.encode("utf-8")),"lessons":rows}
    return block

def describe(folder, j):
    brief=folder/"brief.md"
    need(digest(brief)==j["brief_hash"],"Brief changed since preparation")
    report=j.get("memory") or {"mode":"legacy","bytes":None,"lessons":[]}
    if report.get("mode")!="legacy":
        rows=report["lessons"]
        suffix=(TITLE+"".join(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n"
                for row in rows)).encode() if rows else b""
        need(len(suffix)==report["bytes"]<=MAX_BYTES and len(rows)<=2 and
             brief.read_bytes().endswith(suffix),"Memory snapshot differs from the brief")
    return {"job":j["id"],"lane":j["lane"],"brief_bytes":brief.stat().st_size,
            "explicit_context_bytes":len(j.get("context","").encode("utf-8")),
            "automatic_memory":report,"focus":j.get("focus")}
