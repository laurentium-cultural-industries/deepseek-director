"""Read short learning outcomes, or explicitly attribute a rejected first review.

A recall means the rule was present in a started job's frozen brief. It is
not evidence the rule caused the outcome. Only the reviewing supervisor's
attribute command can pause a lesson. No model, transcript or gate log I/O.
"""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sys

import brief_memory
import learn
from receipts import digest, need, read, stamp, write

ID = re.compile(r"lesson-[0-9a-f]{20}")
JOB = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
INVALID = (KeyError, ValueError, OSError, AttributeError, TypeError, RecursionError)


def _lesson(base, folder):
    changes = learn._history(folder)
    if not changes:
        return None
    latest = read(changes[-1])
    paused = latest["decision"] == "rollback"
    approval = changes[-2] if paused and len(changes) > 1 else changes[-1]
    approved = read(approval)
    need(approved["decision"] == "approve", "Invalid approval")
    data = read(folder / "manifest.json")
    need(data["id"] == folder.name and JOB.fullmatch(data["lane"]), "Wrong lesson")
    if paused:
        status = "paused" if latest.get("cause") == "attributed_rejections" else "rolled_back"
    else:
        status = "quarantined"
        try:
            if (approved["exception_checked"] is True and digest(folder/"manifest.json")==approved["manifest"]
                    and digest(folder/"SKILL.md")==approved["skill"] and learn._holdout_intact(base,approved)):
                status = "active"
        except INVALID:
            pass
    return dict(id=folder.name, lane=data["lane"], status=status,
                prepared=0, exposed=0, accepted_first=0, rejected_first=0, waiting=0,
                attributed_sessions=0), data, approved, digest(approval)


def _job(folder):
    j = read(folder/"job.json")
    need(j["id"]==folder.name and JOB.fullmatch(folder.name), "Job identity mismatch")
    if j.get("attached") or j.get("memory",{}).get("mode")!="auto" or not j["memory"]["lessons"]:
        return None
    pairs = brief_memory.describe(folder,j)["automatic_memory"]["lessons"]
    need(len({p["id"] for p in pairs})==len(pairs), "Duplicate recall")
    run = learn._run_path(folder,j["engine"])
    if not run.exists():
        return j, pairs, "prepared", None, None
    meta = read(run/"meta.json")
    need(Path(meta["cwd"]).resolve()==Path(j["cwd"]).resolve(), "Wrong worktree")
    if j["engine"]=="mdl":
        need(digest(run/"brief.md")==j["brief_hash"],"Stale launched brief")
    if j["engine"]=="handoff":
        need(meta["brief_hash"]==j["brief_hash"],"Stale assignment")
    need((run/"events.jsonl").stat().st_size>0, "No launch")
    sid = meta.get("session")
    first = min((folder/"reviews").glob("*.json"), default=None)
    if first is None:
        return j, pairs, "waiting", sid, None
    review = read(first)
    need(review["reviewer"].strip() and review["cycle"]>0 and review["note"].strip(), "Invalid review")
    if review["decision"]=="accept":
        need(review["opened"] is True and review["scope"]["session"]==sid and
             review["gates"] and set(review["gates"])==set(j["gates"]), "Invalid acceptance")
        return j,pairs,"accepted_first",sid,first
    need(review["decision"]=="revise", "Invalid review")
    return j,pairs,"rejected_first",sid,first


def _matches(job,pair,lesson):
    row,data,approval,_ = lesson
    return (job["lane"]==row["lane"] and pair["id"]==row["id"]
            and pair["rule"]==data["rule"] and pair["counterexample"]==data["counterexample"]
            and datetime.fromisoformat(job["created"]) >= datetime.fromisoformat(approval["at"]))


def _link(folder, session, first, approval):
    return dict(job=folder.name, approval=approval, brief=digest(folder/"brief.md"),
                review=digest(first), session=hashlib.sha256(session.encode()).hexdigest())


def _valid_attribution(base, lesson, folder, exposure=None):
    key,_,_,sha = lesson
    path=base/".learning"/key["id"]/"attributions"/sha/(folder.name+".json")
    if not path.is_file():
        return None
    need(not path.is_symlink() and not folder.is_symlink(), "Use local records")
    entry=read(path)
    j,pairs,state,sid,first=exposure or _job(folder)
    need(state=="rejected_first" and any(_matches(j,p,lesson) for p in pairs), "Stale attribution")
    review=read(first)
    need(review.get("rejected_work") and entry["link"]==_link(folder,sid,first,sha)
         and entry["reviewer"]==review["reviewer"].strip()
         and entry["note"].strip(), "Attribution changed")
    return entry["link"]["session"]


def report(base, lane=None, limit=8):
    """Summarise the latest approval of each lesson from small, local records."""
    base=Path(base)
    need(type(limit) is int and 1<=limit<=32, "Choose a limit of 1–32")
    lessons={}
    skipped=0
    sessions={}
    for folder in (base/".learning").glob("lesson-*"):
        if folder.is_symlink() or not ID.fullmatch(folder.name):
            continue
        try:
            lesson=_lesson(base,folder)
            if lesson and (lane is None or lesson[0]["lane"]==lane):
                lessons[folder.name]=lesson
                sessions[folder.name]=set()
        except INVALID:
            skipped+=1
    for path in base.glob("*/job.json") if lessons else ():
        if path.parent.is_symlink() or not JOB.fullmatch(path.parent.name):
            continue
        try:
            job=_job(path.parent)
            if job is None:
                continue
            j,pairs,state,_,_=job
            for p in pairs:
                lesson=lessons.get(p["id"])
                if not lesson or not _matches(j,p,lesson):
                    continue
                row=lesson[0]
                row[state]+=1
                row["exposed"]+=int(state!="prepared")
                if state=="rejected_first":
                    who=_valid_attribution(base,lesson,path.parent,job)
                    if who:
                        sessions[p["id"]].add(who)
        except INVALID:
            skipped+=1
    rows=[]
    for key,(row,*_) in lessons.items():
        row["attributed_sessions"]=len(sessions[key])
        if row["status"]=="active":
            row["action"]="review_for_rollback" if row["attributed_sessions"] else (
                "inspect_rejections" if row["rejected_first"] else "observe")
        else:
            row["action"]="inspect_evidence" if row["status"]=="quarantined" else "new_holdout_required"
        rows.append(row)
    rows.sort(key=lambda x:(-x["attributed_sessions"],-x["rejected_first"],-x["exposed"],x["id"]))
    return dict(lessons=rows[:limit], total=len(rows), skipped_records=skipped)


def attribute(job, key, reviewer, note):
    """One supervisor attestation per job and approval. Pause on the second session."""
    base=learn._base()
    need(JOB.fullmatch(job),"Invalid job")
    folder=learn._item(key)
    target=base/job
    need(not folder.is_symlink() and not target.is_symlink(),"Use local records")
    changes=learn._history(folder)
    lesson=_lesson(base,folder)
    need(lesson and lesson[0]["status"]=="active","Lesson is not active")
    _,data,approval,sha=lesson
    need(changes and digest(changes[-1])==sha,"Approval changed")
    exposure=_job(target)
    need(exposure,"No lesson recall")
    j,pairs,state,sid,first=exposure
    need(state=="rejected_first" and any(_matches(j,p,lesson) for p in pairs),
         "Require a rejected first review of a job recalling this approval")
    review=read(first)
    need(reviewer.strip()==review["reviewer"].strip() and review.get("rejected_work"),
         "Require the original reviewer and rejected work snapshot")
    holdout=next((base/approval["holdout"]/"reviews").glob("*.json"),None)
    need(holdout and digest(holdout)==approval["evidence"], "Holdout changed")
    need(sid and sid not in (data["session"], read(holdout)["scope"]["session"]),
         "Need a separate worker session")
    directory=folder/"attributions"/sha
    need(not directory.is_symlink() and not directory.parent.is_symlink(), "Use local records")
    directory.mkdir(parents=True,exist_ok=True)
    record=dict(link=_link(target,sid,first,sha),reviewer=reviewer.strip(),note=learn._line(note,600),at=stamp())
    # Namespace by job. Preserve each attestation, including repeated sessions.
    path=directory/(job+".json")
    if path.exists():
        prior=read(path)
        need(prior["link"]==record["link"] and prior["note"]==record["note"],
             "An earlier attribution exists for this job")
    else:
        write(path,record)
    sessions={}
    for receipt in directory.glob("*.json"):
        if JOB.fullmatch(receipt.stem):
            try:
                who=_valid_attribution(base,lesson,base/receipt.stem)
                if who:
                    sessions[who]=digest(receipt)
            except INVALID:
                continue
    need(record["link"]["session"] in sessions,"Attribution is stale")
    paused=len(sessions)>=2
    if paused:
        need(learn._history(folder)==changes and digest(changes[-1])==sha,"Approval changed")
        need(_lesson(base,folder)[0]["status"]=="active","Approval evidence changed")
        learn._record(folder,changes,"rollback",reviewer,"Two independent attributed first-review rejections",
                      previous=sha,cause="attributed_rejections",attributions=sorted(sessions.values())[:2])
    return dict(id=key,attributed_sessions=len(sessions),paused=paused)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lane")
    p.add_argument("--limit",type=int,default=8)
    cmd=p.add_subparsers(dest="command").add_parser("attribute")
    cmd.add_argument("job")
    cmd.add_argument("lesson")
    cmd.add_argument("--reviewer",required=True)
    cmd.add_argument("--note",required=True)
    a=p.parse_args()
    try:
        result=attribute(a.job,a.lesson,a.reviewer,a.note) if a.command else report(learn._base(),a.lane,a.limit)
        print(json.dumps(result,indent=2))
    except INVALID as exc:
        sys.exit(f"Outcome unavailable. {exc}")
