"""A shared-worktree job for an existing worker, without model-specific event emulation."""
import json
import os
from uuid import uuid4

from focus import checksum, target
from receipts import digest, need, read, stamp, write
from steering import pack, replace


def record(run, kind, **fields):
    row = dict(type="handoff", event=kind, at=stamp(), **fields)
    with (run/"events.jsonl").open("ab") as stream:
        stream.write((json.dumps(row,sort_keys=True)+"\n").encode())


def begin(folder, j, run, correction=None):
    current = checksum(target(j["cwd"], j["focus"]))
    need(digest(folder/"brief.md")==j["brief_hash"], "Prepared brief changed")
    if correction is None:
        need(current==j["original"],"Target changed since preparation")
        run.mkdir()
        write(run/"meta.json", dict(harness="handoff", session=uuid4().hex, worker=j["worker"],
                                    cwd=j["cwd"], focus=j["focus"], brief_hash=j["brief_hash"]))
        (run/"STEER.md").write_bytes(b"# Supervisor\n")
    else:
        pack(correction)
        prior = summary(run)
        need(prior["state"] in ("done","stopped") and prior["session"] and not prior["malformed"],
             "Resolve the existing handoff first")
        replace(run, correction)
    (run/"status").write_text("running",encoding="ascii")
    record(run,"start" if correction is None else "resume",baseline=current,worker=j["worker"],
           brief=j["brief_hash"],session=read(run/"meta.json")["session"])
    return dict(worker=j["worker"], focus=j["focus"], baseline_sha256=current,
                brief=str(folder/"brief.md"), correction=str(run/"STEER.md"),
                target=str(target(j["cwd"],j["focus"])), action="assign_to_worker",
                delivery=["director.py","deliver",j["id"],"--worker",j["worker"],"--note","SHORT_REPORT"])


def finish(run, j, worker, note):
    need(worker==j["worker"], "Wrong worker")
    report=pack(note)
    s=summary(run)
    need(s["state"]=="running" and not s["malformed"],"No active handoff")
    path=target(j["cwd"],j["focus"])
    current=checksum(path)
    need(current and current!=s["baseline"] and current!=j["original"] and path.read_bytes().strip(), "This turn made no change")
    out=run/"result.md"
    tmp=run/("report-"+uuid4().hex)
    tmp.write_bytes(report)
    os.replace(tmp,out)
    record(run,"deliver",target=current,result=digest(out),session=s["session"],worker=worker)
    (run/"status").write_text("done",encoding="ascii")
    return dict(job=j["id"], worker=worker, target_sha256=current, action="run_checks")


def stop(run):
    s=summary(run)
    need(s["state"]=="running" and not s["malformed"],"No active handoff")
    record(run,"stop",session=s["session"],worker=s["worker"])
    (run/"status").write_text("stopped",encoding="ascii")
    return dict(state="stopped",worker_still_external=True)


def summary(run):
    """Validate the actual assignment ledger. No synthetic model usage or tool events."""
    meta=read(run/"meta.json")
    j=read(run.parent/"job.json")
    state=(run/"status").read_text(encoding="ascii").strip()
    worker=meta["worker"]
    sid=meta["session"]
    need(j["engine"]=="handoff" and j["worker"]==worker and j["focus"]==meta["focus"]
         and meta["harness"]=="handoff" and j["cwd"]==meta["cwd"] and sid
         and meta["brief_hash"]==j["brief_hash"]==digest(run.parent/"brief.md"),"Handoff metadata changed")
    expected=None
    cycles=events=0
    baseline=None
    delivery={}
    with (run/"events.jsonl").open("rb") as stream:
        for line in stream:
            row=json.loads(line)
            events+=1
            need(row["type"]=="handoff" and row["session"]==sid and row["worker"]==worker and row["at"],
                 "Wrong handoff ledger")
            action=row["event"]
            if action in ("start","resume"):
                need((action=="start" if not cycles else action=="resume" and expected in ("done","stopped"))
                     and row["brief"]==j["brief_hash"], "Invalid assignment")
                baseline=row["baseline"]
                cycles+=1
                expected="running"
            else:
                need(expected=="running" and action in ("deliver","stop"), "Invalid handoff event")
                expected="done" if action=="deliver" else "stopped"
                delivery=row
    need(expected and state==expected,"Incomplete handoff ledger")
    reasons=[]
    if state!="done":
        reasons.append("Await an explicit worker delivery.")
    elif (delivery["result"]!=digest(run/"result.md") or delivery["target"]==baseline or
          delivery["target"]!=checksum(target(j["cwd"],j["focus"]))):
        reasons.append("Target or report differs from the delivery.")
    usage=dict(inputTokens=None,cacheReadTokens=None,cacheWriteTokens=None,outputTokens=None,
               steps=None,samples=0,cacheHitRate=None)
    return dict(engine="handoff",worker=worker,session=sid,eligible=not reasons,state=state,
                cycles=cycles,baseline=baseline,pending=[],reasons=reasons,events=events,usage=usage,
                completed=state=="done",context=dict(warning=None,input_tokens=None,warn_tokens=None),
                inspection_steps=0,tool_errors=None,recent_tools=[],repeats=0,malformed=0,
                advice=["Externally managed worker. Check the assigned file, then run the declared gates."])
