"""Read short learning outcomes, or explicitly attribute a rejected first review.

A recall means the rule was present in a started job's frozen brief. It is
not evidence the rule caused the outcome. Only the reviewing supervisor's
attribute command can pause a lesson. No model, transcript or gate log I/O.

Derived lesson states (read-only, never written to the vault; adopted from
Hermes Agent's pure `agent/curator.py:apply_automatic_transitions` idea, MIT
(c) 2025 Nous Research, plus Muse's "a superseded lesson is marked superseded,
never silently edited" provenance rule):

- active: approved, integrity intact, not superseded, not stale.
- stale: currently active, not superseded, with `exposed == 0` (no started
  job has carried it in its frozen brief) and an approval `at` older than
  `stale_after_days` (default 7; env DIRECTOR_LESSON_STALE_DAYS, an integer
  >= 1; invalid, 0 or negative falls back to 7 like Hermes' bounded count).
  A future-dated approval is fresh. Exposure evidence keeps a lesson active:
  exposures are only counted for jobs created after the approval, so
  `exposed > 0` means a worker has actually seen the rule and the
  accepted/rejected first-review counters (not a clock) drive its action.
  Stale is advisory: the lesson still recalls; it is a hint to review or
  rollback.
- superseded: currently active, and a newer currently active lesson in the
  same lane either records `supersedes: <id>` in its approval change record
  (always wins) or has a rule subject overlapping the older rule's subject
  (`relevance._terms(rule)` minus negation words, Jaccard overlap >= 0.8 of
  the union, the same duplicate threshold relevance.select uses). The newer
  approval `at` wins, then the higher lesson id. The chain is unrolled
  through explicit records, so A<-B<-C reports A superseded_by B and B
  superseded_by C; a rolled-back or quarantined newer lesson supersedes
  nothing.

`report` attaches `state` to every row and `superseded_by` to superseded
rows. Paused, rolled-back and quarantined lessons keep state
paused/rolled_back/quarantined and are neither superseders nor superseded;
`status`, `action`, `attribute` and pause semantics are unchanged, and a
stale or superseded lesson still recalls (the integrity checks govern).
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys

import brief_memory
import learn
import relevance
from receipts import digest, need, read, stamp, write

ID = re.compile(r"lesson-[0-9a-f]{20}")
JOB = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
INVALID = (KeyError, ValueError, OSError, AttributeError, TypeError, RecursionError)
STALE_AFTER_DAYS = 7
STALE_ENV = "DIRECTOR_LESSON_STALE_DAYS"
SUPERSEDE_OVERLAP = 0.8


def stale_after_days():
    """Days without exposure after which an active lesson reports stale. Bounded, default 7."""
    raw = os.getenv(STALE_ENV, "").strip()
    value = int(raw) if raw.isascii() and raw.isdecimal() else 0
    return value if value >= 1 else STALE_AFTER_DAYS


def _moment(value):
    """Aware UTC datetime from an ISO string or datetime. ValueError if unusable."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    raise ValueError("Use an ISO timestamp")


def _subject(rule, cache):
    """relevance._terms(rule) minus negation words, cached; empty on unreadable rules."""
    if rule not in cache:
        try:
            cache[rule] = frozenset(relevance._terms(rule) - relevance._NEGATIVE)
        except INVALID:
            cache[rule] = frozenset()
    return cache[rule]


def _overlap(older, newer, cache):
    """>= 0.8 of the union of both rule subjects, the duplicate bar relevance.select uses."""
    a, b = _subject(older, cache), _subject(newer, cache)
    return bool(a and b) and len(a & b) >= SUPERSEDE_OVERLAP * len(a | b)


def _supersedes(newer, older, cache):
    """(explicit, derived): does *newer*'s approval supersede *older*?"""
    if newer["lane"] != older["lane"] or newer["id"] == older["id"]:
        return False, False
    explicit = newer["supersedes"] == older["id"]
    return explicit, _overlap(older["rule"], newer["rule"], cache)


def _newer(a, b):
    """True when approval a is newer than approval b: `at` first, then the higher lesson id."""
    return a["key"] > b["key"] or (a["key"] == b["key"] and a["id"] > b["id"])


def _target(newer, active, cache):
    """The active lesson *newer* supersedes, if any.

    A recorded `supersedes` names exactly one target: that target if it is
    still active, and never a fallback to derived overlap. Without a record,
    an older same-lane lesson whose rule subject overlaps (>= 0.8 of the
    union) is superseded, choosing the newest such target. Ties on `at` break
    on the higher lesson id, so exactly one direction can hold.
    """
    if newer["supersedes"] is not None:
        # An explicit record names exactly one target: it wins over the derived
        # overlap, and falls back to no edge when that target is not active.
        older = active.get(newer["supersedes"])
        return older["id"] if older is not None and _supersedes(newer, older, cache)[0] else None
    candidates = []
    for key, older in active.items():
        if key == newer["id"] or not _newer(newer, older):
            continue
        if _supersedes(newer, older, cache)[1]:
            candidates.append((older["key"], key))
    return max(candidates)[1] if candidates else None


def _states(base, active=None):
    """Derived state per active lesson: {id: (state, superseded_by)}.

    *active* maps id -> {"id","lane","rule","supersedes","key"} (the approval
    timestamp). Only currently active lessons take part; unreadable records are
    skipped, never raised. The chain is unrolled: A<-B<-C means A is superseded
    by B and B by C.
    """
    base = Path(base)
    if active is None:
        active = {}
        for folder in (base / ".learning").glob("lesson-*"):
            if folder.is_symlink() or not ID.fullmatch(folder.name):
                continue
            try:
                lesson = _lesson(base, folder)
            except INVALID:
                continue
            if lesson and lesson[0]["status"] == "active":
                approved = lesson[2]
                active[folder.name] = dict(
                    id=folder.name, lane=lesson[1]["lane"], rule=lesson[1]["rule"],
                    supersedes=approved.get("supersedes") if isinstance(approved.get("supersedes"), str) else None,
                    key=approved["at"] if isinstance(approved.get("at"), str) else "")
    # Each active lesson supersedes at most one other (its target); an edge
    # newer -> older marks the older superseded by the newer. A<-B<-C unrolls
    # as A superseded_by B and B superseded_by C: every supersedee points at the
    # lesson that directly names or overlaps it. With ties only one direction
    # holds (via _newer); a hand-edited cycle still resolves deterministically.
    edge, cache = {}, {}
    for key in active:
        try:
            edge[key] = _target(active[key], active, cache)
        except INVALID:
            edge[key] = None
    by_older = {}
    for key, older in edge.items():
        if older is not None and older != key and older in active:
            by_older.setdefault(older, []).append(key)
    states = {}
    for key in active:
        superseders = sorted(by_older.get(key, ()), key=lambda k: (active[k]["key"], active[k]["id"]), reverse=True)
        states[key] = ("superseded", superseders[0]) if superseders else ("active", None)
    return states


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


def _stale(approval, now, window):
    """True when an approval's `at` is older than the window. A future date is fresh."""
    try:
        return now - _moment(approval["at"]) > window
    except INVALID:
        return False


def report(base, lane=None, limit=8, *, now=None):
    """Summarise the latest approval of each lesson from small, local records.

    Each row gains `state` (active / stale / superseded / paused / rolled_back
    / quarantined) and, when superseded, `superseded_by`. `now` is injectable
    for the stale clock (aware datetime or ISO string; default the current
    time). States are derived from the whole vault: a lane filter only hides
    rows, it never changes which lesson supersedes which.
    """
    base=Path(base)
    need(type(limit) is int and 1<=limit<=32, "Choose a limit of 1–32")
    now=_moment(now if now is not None else datetime.now(timezone.utc))
    window=timedelta(days=stale_after_days())
    lessons={}
    skipped=0
    sessions={}
    for folder in (base/".learning").glob("lesson-*"):
        if folder.is_symlink() or not ID.fullmatch(folder.name):
            continue
        try:
            lesson=_lesson(base,folder)
            if lesson:
                lessons[folder.name]=lesson
                sessions[folder.name]=set()
        except INVALID:
            skipped+=1
    active={key:dict(id=key, lane=data["lane"], rule=data["rule"],
                     supersedes=(approval.get("supersedes")
                                 if isinstance(approval.get("supersedes"), str) else None),
                     key=approval["at"] if isinstance(approval.get("at"), str) else "")
            for key,(row,data,approval,_) in lessons.items() if row["status"]=="active"}
    states=_states(base, active)
    for path in base.glob("*/job.json"):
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
    for key,(row,_,approval,_) in lessons.items():
        if lane is not None and row["lane"]!=lane:
            continue
        row["attributed_sessions"]=len(sessions[key])
        if row["status"]=="active":
            row["action"]="review_for_rollback" if row["attributed_sessions"] else (
                "inspect_rejections" if row["rejected_first"] else "observe")
        else:
            row["action"]="inspect_evidence" if row["status"]=="quarantined" else "new_holdout_required"
        if row["status"]=="active":
            state,by=states.get(key,("active",None))
            if state=="superseded":
                row["state"]="superseded"
                row["superseded_by"]=by
            elif row["exposed"]==0 and _stale(approval,now,window):
                row["state"]="stale"
            else:
                row["state"]="active"
        else:
            row["state"]=row["status"]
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
    p.add_argument("--now",help="ISO timestamp for the stale clock (default: current time)")
    cmd=p.add_subparsers(dest="command").add_parser("attribute")
    cmd.add_argument("job")
    cmd.add_argument("lesson")
    cmd.add_argument("--reviewer",required=True)
    cmd.add_argument("--note",required=True)
    a=p.parse_args()
    try:
        result=(attribute(a.job,a.lesson,a.reviewer,a.note) if a.command
                else report(learn._base(),a.lane,a.limit,now=a.now))
        print(json.dumps(result,indent=2))
    except INVALID as exc:
        sys.exit(f"Outcome unavailable. {exc}")
