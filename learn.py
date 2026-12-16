"""Promote a Director lesson after one separate, accepted job. Local data only.

An approval may supersede an older active lesson in the same lane (Muse's
"supersede, never silently edit" provenance rule): the superseded lesson's
manifest and SKILL.md are never rewritten; the chain lives in the newer
approval's change record (`supersedes: <id>`) and in outcomes.report's
derived state.
"""
import argparse
import hashlib
import tempfile
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from hermes_rank import CatalogEntry, _corpus_stats, _tokenize, search_catalog
from receipts import boundary, check_review, checked_gate, digest, need, read, require_repair, stamp, write


def _base():
    return Path(os.getenv("DIRECTOR_STATE", Path(__file__).parent / ".state")).resolve()


def _item(key):
    need(re.fullmatch(r"lesson-[a-f0-9]{20}", key), "Invalid lesson ID")
    return _base() / ".learning" / key


def _line(s, size=280):
    need(isinstance(s, str) and 0 < len(s.strip()) <= size, f"Supply 1–{size} characters")
    return " ".join(s.split())


def _accepted(folder):
    """Check the historical gate receipts bound to this review, not today's Git HEAD."""
    j = read(folder / "job.json")
    need(j["id"] == folder.name and j["engine"] in ("native", "mdl", "handoff"), "Wrong job")
    need(not j.get("attached"), "An attached brief cannot prove what the worker received")
    need(digest(folder / "brief.md") == j["brief_hash"], "Brief changed")
    docs = sorted((folder / "reviews").glob("*.json"))
    need(docs, "No review")
    a = read(docs[-1])
    need(a["decision"] == "accept" and a["opened"] is True and a["reviewer"].strip(),
         "Last review must accept opened work")
    need(a["scope"]["session"] and a["scope"]["cycle"] == a["cycle"], "Incorrect session scope")
    need(j["gates"] and set(j["gates"]) == set(a["gates"]), "Gate set changed")
    for name, sha in a["gates"].items():
        need(re.fullmatch(r"[A-Za-z0-9][\w.-]*", name), "Invalid gate ID")
        need(checked_gate(folder, name, j["gates"][name], a["scope"]) == sha,
             "Gate missing, changed or superseded")
    for proof in a["proofs"].values():
        need(digest(Path(proof["report"])) == proof["sha256"], "Proof report changed")
    return j, docs, a


def _candidate(path):
    path = Path(path).resolve(strict=True)
    folder = path.parent
    need(folder.parent == _base(), "Select a lesson in this Director state")
    x = read(path)
    need(path.name == x["id"] + ".json" and x["id"].startswith("director-" + folder.name + "-")
         and x["confidence"] == "candidate", "Invalid lesson")
    j, docs, accepted = _accepted(folder)
    rejects = [p for p in docs[:-1] if read(p)["decision"] == "revise"]
    need(rejects and x["evidence"] == [digest(rejects[-1]), digest(docs[-1])]
         and x["symptom"] == read(rejects[-1])["note"] and j["lane"] == x["project"],
         "Lesson must bind the most recent repair and acceptance")
    require_repair(read(rejects[-1]), accepted)
    rule, exception = (_line(x[k]) for k in ("rule", "counterexample"))
    need(rule.casefold() != exception.casefold(), "Distinguish the exception")
    cause, fix = (_line(x[k], 600) for k in ("cause", "fix"))
    key = "lesson-" + digest(path)[:20]
    trial = f"Trial {key}\nRule: {rule}\nException: {exception}\n"
    desc = json.dumps(f"Apply when working in {j['lane']} on {cause[:110]}", ensure_ascii=False)
    skill = (f"---\nname: {key}\ndescription: {desc}\n---\n\n# {j['lane']}\n\n"
             f"{rule}\n\n## Exception\n\n{exception}\n\n## Repair\n\n{fix}\n")
    data = dict(id=key, lane=j["lane"], source=folder.name, session=accepted["scope"]["session"],
                candidate=path.name, sha256=digest(path), rule=rule, counterexample=exception,
                keywords=" ".join([cause, fix, x["symptom"][:300], j["task"][:300]]))
    return data, trial, skill


def stage(candidate):
    data, trial, skill = _candidate(candidate)
    folder = _item(data["id"])
    folder.mkdir(parents=True, exist_ok=False)
    for filename, content in [("SKILL.md", skill), ("trial.md", trial)]:
        (folder / filename).write_bytes(content.encode())
    write(folder / "manifest.json", dict(data, staged=stamp()))
    return dict(id=data["id"], trial=str(folder / "trial.md"), skill=str(folder / "SKILL.md"),
                approved=False)


def _history(folder):
    return sorted(folder.glob("change-*.json"))


def _record(folder, changes, decision, reviewer, note, **extra):
    row = dict(decision=decision, reviewer=_line(reviewer, 96), note=_line(note, 600),
               at=stamp(), **extra)
    # Exclusive create. Concurrent decisions for one revision cannot both succeed.
    write(folder / f"change-{len(changes)+1:08d}.json", row)
    return dict(id=folder.name, **row)


def _run_path(target, engine):
    if engine in ("native","handoff"):
        return target / engine
    need(engine=="mdl", "Invalid holdout engine")
    return Path(os.getenv("LCI_RUNS", "/workspace/model-delegate/runs")) / target.name


def _run_mark(run):
    """Detect ordinary resumes and rewrites without loading the transcript."""
    need((run / "status").read_text(encoding="utf-8-sig").strip()=="done", "Holdout reopened")
    events=(run / "events.jsonl").stat()
    result=(run / "result.md").stat()
    return [events.st_size, events.st_mtime_ns, result.st_size, result.st_mtime_ns]


def _holdout_intact(base, approval):
    # Historical approval always included the review digest. New ones also pin
    # the completed invocation so a resume suppresses recall before rereview.
    name=approval["holdout"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", name):
        return False
    target=base/name
    docs=list((target/"reviews").glob("*.json"))
    if (target/"start.lock").exists() or len(docs)!=1 or digest(docs[0])!=approval["evidence"]:
        return False
    review=read(docs[0])
    if review["decision"]!="accept" or review["opened"] is not True:
        return False
    if "run_mark" in approval or "engine" in approval:
        if _run_mark(_run_path(target, approval["engine"]))!=approval["run_mark"]:
            return False
    # A newer check invalidates the original approval even if it failed before
    # producing a receipt. Read only small receipts here, never gate output.
    for key, expected in review.get("gates", {}).items():
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", key):
            return False
        dirs=sorted((target/"checks"/key).glob("*"))
        if not dirs or digest(dirs[-1]/"receipt.json")!=expected:
            return False
    return True


def _approval(folder):
    """(manifest, approval record, approval digest) of the current approval."""
    changes = _history(folder)
    need(changes and read(changes[-1])["decision"] == "approve", "No active approval")
    approval = changes[-1]
    data = read(folder / "manifest.json")
    need(data["id"] == folder.name, "Wrong lesson")
    return data, read(approval), digest(approval)


def _lesson_active(folder, approval, data=None):
    """True when this approval still holds: intact manifest, skill and holdout evidence."""
    return (isinstance(approval.get("at"), str) and approval.get("exception_checked") is True
            and isinstance(data, dict) and data.get("id") == folder.name
            and (approval.get("lane") is None or approval.get("lane") == data.get("lane"))
            and digest(folder / "manifest.json") == approval["manifest"]
            and digest(folder / "SKILL.md") == approval["skill"]
            and _holdout_intact(_base(), approval))


def approve(key, holdout, reviewer, note, checked_exception=False, supersedes=None):
    need(checked_exception, "Check the exception against the result first")
    folder = _item(key)
    changes = _history(folder)
    need(not changes or read(changes[-1])["decision"] == "rollback", "Already approved")
    original = read(folder / "manifest.json")
    staged = original.pop("staged")
    data, trial, skill = _candidate(_base() / original["source"] / original["candidate"])
    need(data == original and key == data["id"] and (folder / "trial.md").read_bytes() == trial.encode()
         and (folder / "SKILL.md").read_bytes() == skill.encode(), "Staged content changed")
    need(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", holdout)
         and holdout != data["source"], "Use a different job")
    target = _base() / holdout
    j, docs, a = _accepted(target)
    run = _run_path(target, j["engine"])
    need(not (target / "start.lock").exists(), "Holdout session operation in progress")
    mark = _run_mark(run)
    check_review(target, j, a, boundary(j, run))
    need(j["lane"] == data["lane"] and data["session"] != a["scope"]["session"],
         "Use a separate session in the same lane")
    need(datetime.fromisoformat(j["created"]) >= datetime.fromisoformat(staged)
         and trial.strip() in (target / "brief.md").read_text(encoding="utf8"),
         "Start a later job with the exact trial as context")
    need(len(docs) == 1, "Holdout failed first review. Rework this candidate before promotion")
    need(not any(read(p).get("holdout") == holdout for p in changes), "Use a new holdout")
    need(mark == _run_mark(run) and not (target / "start.lock").exists(), "Holdout changed during approval")
    extra = {}
    if supersedes is not None:
        need(isinstance(supersedes, str) and re.fullmatch(r"lesson-[a-f0-9]{20}", supersedes),
             "Invalid supersedes lesson ID")
        need(supersedes != key, "A lesson cannot supersede itself")
        older = _item(supersedes)
        need(older.is_dir() and not older.is_symlink(), "Superseded lesson not found")
        try:
            old_data, old_approval, _ = _approval(older)
            intact = _lesson_active(older, old_approval, old_data)
        except (*_BAD, TypeError):
            old_data, intact = {}, False
        need(old_data.get("lane") == data["lane"], "Supersede a lesson in the same lane")
        need(intact, "Superseded lesson is not active")
        # Never name a lesson another active same-lane lesson already supersedes.
        import outcomes
        current = outcomes._states(_base())
        need(current.get(supersedes) == ("active", None),
             "Superseded lesson is already superseded")
        extra["supersedes"] = supersedes
        extra["lane"] = data["lane"]
    result = _record(folder, changes, "approve", reviewer, note, holdout=holdout,
                   engine=j["engine"], run_mark=mark,
                   evidence=digest(docs[-1]), exception_checked=True,
                   manifest=digest(folder / "manifest.json"), skill=digest(folder / "SKILL.md"), **extra)
    try:
        index(refresh=False)
    except (OSError, ValueError, RecursionError):
        pass  # The authoritative approval succeeded. Indexing is optional.
    return result


def rollback(key, reviewer, note):
    folder = _item(key)
    changes = _history(folder)
    need(changes and read(changes[-1])["decision"] == "approve", "No active approval")
    return _record(folder, changes, "rollback", reviewer, note, previous=digest(changes[-1]))


_INDEX = ".term-index-v1.json"
_BAD = (ValueError, OSError, TypeError, KeyError, AttributeError, RecursionError)


def _terms(text):
    # Fingerprints reduce duplication of project text. They are not encryption.
    return sorted({hashlib.sha256(t.encode()).hexdigest()[:16] for t in _tokenize(text)})


def _load_index(vault):
    try:
        data = read(vault / _INDEX)
        if isinstance(data, dict):
            return data
    except _BAD:
        pass
    return {}


def _entries(vault, *, refresh=False):
    """Stream discovery hints. One manifest stat per directory, no gate or transcript reads."""
    cached = {} if refresh else _load_index(vault)
    for folder in vault.glob("lesson-*"):
        if not re.fullmatch("lesson-[0-9a-f]{20}",folder.name):
            continue
        try:
            path = folder / "manifest.json"
            stat = path.stat()
            mark = [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino]
            hint = cached.get(folder.name)
            if not (isinstance(hint, dict) and hint.get("mark")==mark
                    and isinstance(hint.get("lane"), str)
                    and all(isinstance(hint.get(k), list) for k in ("rule","extra"))):
                data = read(path)
                hint = dict(mark=mark, lane=data["lane"], rule=_terms(data["rule"]),
                            extra=_terms(data["keywords"]))
            yield folder, hint
        except _BAD:
            continue


def index(*, base=None, refresh=True):
    """Refresh the optional lookup hints. No rule text, verdicts or approvals stored."""
    vault = (Path(base) if base is not None else _base()) / ".learning"
    entries = {folder.name: hint for folder,hint in _entries(vault,refresh=refresh)}
    if vault.is_dir():
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=vault, mode="w", encoding="utf8",
                                             delete=False) as out:
                tmp = Path(out.name)
                json.dump(entries, out, separators=(",",":"))
            os.replace(tmp, vault / _INDEX)
        finally:
            if tmp:
                tmp.unlink(missing_ok=True)
    return {"indexed": len(entries)}


def recall(query: str, lane: str, limit: int = 3, *, base=None) -> list[dict]:
    """Only approved, relevant same-lane rules. No raw feedback, logs or user content."""
    return _recall(query, lane, limit, base=base, direct=False)


def _recall(query, lane, limit, *, base, direct):
    query_terms = _tokenize(query[:4000])
    if not query_terms or limit <= 0:
        return []
    wanted = set(_terms(query[:4000]))
    actual = set(query_terms)
    matches = []
    root = Path(base) if base is not None else _base()
    for folder, hint in _entries(root / ".learning"):
        try:
            if hint["lane"] != lane or (wanted.isdisjoint(hint["rule"]) and
                                        (direct or wanted.isdisjoint(hint["extra"]))):
                continue
            changes = _history(folder)
            if not changes:
                continue
            last = read(changes[-1])
            if last.get("decision") != "approve" or last.get("exception_checked") is not True:
                continue
            # Re-open every candidate. Hash the exact bytes parsed, never rely on cached
            # text or a prior verdict, and recheck decision ordering before returning.
            raw = (folder / "manifest.json").read_bytes()
            if hashlib.sha256(raw).hexdigest() != last["manifest"]:
                continue
            data = json.loads(raw.decode("utf-8-sig"))
            if data["lane"] != lane or data["id"] != folder.name:
                continue
            tokens = _tokenize(data["rule"] + " " + data["keywords"])
            if actual.isdisjoint(_tokenize(data["rule"]) if direct else tokens):
                continue
            if (digest(folder / "SKILL.md") != last["skill"] or not _holdout_intact(root, last)
                    or _history(folder) != changes or not isinstance(last["at"],str)):
                continue
            row = {k: data[k] for k in ("id", "lane", "source", "rule", "counterexample")}
            row.update(holdout=last["holdout"], skill=str(folder / "SKILL.md"))
            entry = CatalogEntry(data["id"], data["rule"], row, "other", lane, tokens)
            matches.append((last["at"], folder.name, entry))
        except _BAD:
            continue  # Unreadable records are never injected.
    best = {}
    for _, _, entry in sorted(matches, reverse=True):
        best.setdefault(entry.description.casefold(), entry)
    catalog = list(best.values())
    # BM25 scores use the live same-lane candidates, not off-topic documents.
    stats = _corpus_stats(catalog)
    # Full job prose usually contains terms unseen in any lesson.
    known = " ".join(dict.fromkeys(q for q in query_terms if q in stats[2]))
    hits = search_catalog(catalog, known, min(5, limit), corpus_stats=stats)
    return [entry.schema for entry in hits]


def main():
    sub = argparse.ArgumentParser(description=__doc__)
    actions = sub.add_subparsers(dest="action", required=True)
    actions.add_parser("index")
    actions.add_parser("stage").add_argument("candidate", type=Path)
    for verb in ("approve", "rollback"):
        p = actions.add_parser(verb)
        p.add_argument("key")
        p.add_argument("--reviewer", required=True)
        p.add_argument("--note", required=True)
        if verb == "approve":
            p.add_argument("--holdout", required=True)
            p.add_argument("--checked-exception", action="store_true")
            p.add_argument("--supersedes", metavar="LESSON",
                           help="Lesson ID this approval supersedes (same lane, currently active)")
    p = actions.add_parser("recall")
    p.add_argument("lane")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=3)
    args = vars(sub.parse_args())
    function = {"index":index, "stage":stage, "approve":approve, "recall":recall, "rollback":rollback}[args.pop("action")]
    print(json.dumps(function(**args), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, TypeError, KeyError) as error:
        sys.exit(f"Learning stopped. {error}")
