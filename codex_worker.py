"""Run one active Director handoff through the installed Codex CLI."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from uuid import UUID, uuid4

import director
import focus
import handoff
import steering
from receipts import digest, need, read, stamp, write


def executable():
    program = shutil.which("codex")
    need(program, "Install the Codex CLI and sign in first")
    path = Path(program).absolute()
    if path.suffix.lower() in {".cmd", ".bat", ".ps1"}:
        # npm on Windows installs a shell shim. Run its JS entry point directly.
        script = path.parent / "node_modules/@openai/codex/bin/codex.js"
        node = shutil.which("node.exe")
        need(node and script.is_file(), "Use codex.exe or a standard npm installation with node.exe")
        return [node, str(script)]
    return [str(path)]


def outside_focus(path, folder) -> str:
    """Hex SHA-256 fingerprint of HEAD, staged changes and other dirty/untracked project files.

    Returns the full 64-character hex string (``hashlib.sha256(...).hexdigest()``), the same
    text form every other receipt digest in Director uses (``receipts.digest``); callers compare
    fingerprints for equality, so the type is fixed as ``str`` and never bytes.
    """
    def git(*args):
        return subprocess.check_output(["git", "-C", str(path.parent), *args], stderr=subprocess.PIPE)

    root = Path(os.fsdecode(git("rev-parse", "--show-toplevel").rstrip(b"\r\n"))).resolve()
    need(root not in (folder.resolve(), *folder.resolve().parents), "Keep DIRECTOR_STATE outside the worker repo")
    h = hashlib.sha256(git("rev-parse", "HEAD"))
    h.update(git("diff", "--cached", "--raw", "--no-abbrev", "-z", "HEAD"))
    dirty = git("ls-files", "--full-name", "--modified", "--others", "--exclude-standard", "-z", "--", ":/")
    for name in sorted(set(dirty.split(b"\0")) - {b""}):
        other = root / os.fsdecode(name)
        if other == path:
            continue
        h.update(name + b"\0")
        if other.is_symlink():
            h.update(os.fsencode(os.readlink(other)))
        elif other.is_file():
            h.update(digest(other).encode())
        else:
            need(not other.exists(), "Resolve dirty submodules before starting")
            h.update(b"missing")
    return h.hexdigest()


def events(stream, session_file, identity, prior, receipt):
    """Keep one bounded final message and numeric usage. Never log the event stream."""
    state, report = "new", ""
    while True:
        line = stream.readline(4 * 1024 * 1024 + 1)
        if not line:
            break
        receipt["events"] += 1
        receipt["bytes"] += len(line)
        need(len(line) <= 4 * 1024 * 1024 and receipt["bytes"] <= 64 * 1024 * 1024,
             "Codex event stream exceeded limit")
        row = json.loads(line)
        need(isinstance(row, dict) and isinstance(row.get("type"), str), "Invalid Codex event")
        kind = row["type"]
        need(kind not in {"turn.failed", "error"} and not row.get("error"), "Codex reported an error")
        if kind == "thread.started":
            sid = row.get("thread_id")
            need(state == "new" and isinstance(sid, str) and str(UUID(sid)) == sid, "Invalid Codex thread")
            if prior:
                need(prior["thread_id"] == sid, "Codex resumed a different thread")
            else:
                write(session_file, dict(**identity, thread_id=sid))
            state = "thread"
        elif kind == "turn.started":
            need(state == "thread", "Unexpected Codex turn")
            state = "running"
        elif kind == "turn.completed":
            need(state == "running", "Unexpected Codex completion")
            usage = row.get("usage") or {}
            need(isinstance(usage, dict), "Invalid Codex usage")
            receipt["usage"] = {k: usage[k] for k in ("input_tokens", "cached_input_tokens", "output_tokens",
                                                      "reasoning_output_tokens")
                                if type(usage.get(k)) is int and usage[k] >= 0}
            state = "completed"
        elif kind in {"item.started", "item.updated", "item.completed"}:
            item = row.get("item")
            need(state == "running" and isinstance(item, dict) and item.get("type") != "error",
                 "Invalid or failed Codex item")
            if kind == "item.completed" and item.get("type") == "agent_message":
                message = item.get("text")
                need(isinstance(message, str), "Invalid Codex message")
                report = message.strip().encode()[:steering.LIMIT].decode("utf8", errors="ignore")
        else:
            raise ValueError("Unknown Codex event")
    need(state == "completed" and report, "Missing completed Codex turn or report")
    return steering.pack(report).decode()


def _drop_lock(lock, token=None):
    """Unlink a lock only while it is still our own: a fresh empty steer.lock we touched, or a
    start.lock still carrying our token. Never removes a claim another process has taken over."""
    try:
        if token is None:
            if lock.stat().st_size == 0: lock.unlink(missing_ok=True)
            return
        if json.loads(lock.read_text(encoding="utf8")).get("token") == token:
            lock.unlink(missing_ok=True)
    except (OSError, ValueError):
        pass


def invoke(argv, cwd, prompt, session, identity, prior, receipt):
    # stdin carries the brief, so user content never appears on the command line.
    with tempfile.TemporaryFile() as source:
        source.write(prompt.encode())
        source.seek(0)
        with subprocess.Popen(argv, cwd=cwd, stdin=source, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, shell=False) as proc:
            try:
                note = events(proc.stdout, session, identity, prior, receipt)
            finally:
                if proc.poll() is None and sys.exc_info()[0] is not None:
                    proc.kill()
                receipt["exit"] = proc.wait()
            need(receipt["exit"] == 0, "Codex exited unsuccessfully")
            return note


def run(job, model=None):
    folder = director.BASE / director.ident(job)
    j = read(folder / "job.json")
    need(j["id"] == job and j["engine"] == "handoff" and j["worker"] == "codex",
         "Expected --engine handoff --worker codex")
    assignment = folder / "handoff"
    current = handoff.summary(assignment)
    need(current["state"] == "running", "Start or resume this handoff first")
    target = focus.target(j["cwd"], j["focus"])
    need(focus.checksum(target) == current["baseline"], "Target changed before Codex started")
    scope = outside_focus(target, folder)
    logs = folder / "codex"
    logs.mkdir(mode=0o700, exist_ok=True)
    session = logs / "session.json"
    prior = read(session) if session.exists() else None
    if prior and model is None:
        model = prior["model"]
    need(model is None or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}", model),
         "Invalid Codex model")
    identity = dict(job=job, session=current["session"], brief_hash=j["brief_hash"], model=model)
    argv = executable() + ["exec", "--sandbox", "workspace-write"]
    if prior is not None:
        need(current["cycles"] > 1 and all(prior.get(k) == v for k, v in identity.items()),
             "Codex session or model mismatch")
        sid = prior["thread_id"]
        need(isinstance(sid, str) and str(UUID(sid)) == sid, "Invalid stored Codex thread")
        argv += ["resume"]
        task = f"Continue the same assignment. Edit only {j['focus']} in this worktree."
    else:
        need(not any(logs.glob("turn-*.json")), "Missing prior Codex thread. Inspect the previous attempt")
        brief = (folder / "brief.md").read_bytes()
        need(hashlib.sha256(brief).hexdigest() == j["brief_hash"], "Brief changed")
        task = brief.decode()
    argv += ["--json"] + (["--model", model] if model else []) + ([sid] if prior else []) + ["-"]
    steer = assignment / "STEER.md"
    correction = steer.read_bytes()
    note = "(none)" if correction == steering.EMPTY else steering.pack(correction.decode()).decode()
    prompt = (task + "\n\nCurrent STEER.md supplied inline (no separate file lookup needed)\n" + note +
              "\n\nSave only the assigned file. Do not stage, commit, delegate, run gates, or invoke Director. "
              "Return a short factual report of changes and limitations, under 900 UTF-8 bytes.")
    cycle = current["cycles"]
    receipt = dict(cycle=cycle, started=stamp(), resumed=bool(prior), events=0, bytes=0, delivered=False)
    turn = logs / f"turn-{cycle}.json"
    lock = logs / "worker.lock"
    write(lock, dict(pid=os.getpid(), at=stamp()))
    try:
        # Exclusive file creation also prevents submitting the same turn twice after a failure.
        write(turn, receipt)
        started = time.monotonic()
        try:
            report = invoke(argv, j["cwd"], prompt, session, identity, prior, receipt)
            # Keep stop/resume and steering from racing the final eligibility check.
            start_lock, steer_lock = folder / "start.lock", folder / "steer.lock"
            lock_owner = dict(pid=os.getpid(), action="deliver", at=stamp(), token=uuid4().hex)
            write(start_lock, lock_owner)
            try:
                steer_lock.touch(exist_ok=False)
                try:
                    need(handoff.summary(assignment) == current and read(folder / "job.json") == j
                         and steer.read_bytes() == correction, "Assignment changed while Codex ran")
                    need(outside_focus(target, folder) == scope, "Changes outside assigned scope")
                    result = handoff.finish(assignment, j, "codex", report)
                    receipt.update(delivered=True, target_sha256=result["target_sha256"])
                    return result
                finally:
                    _drop_lock(steer_lock)
            finally:
                _drop_lock(start_lock, lock_owner["token"])
        finally:
            receipt["elapsed_ms"] = int((time.monotonic() - started) * 1000)
            tmp = turn.with_suffix(".tmp")
            write(tmp, receipt)
            os.replace(tmp, turn)
    finally:
        lock.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job")
    parser.add_argument("--model", help="Codex model for the initial turn, pinned on resume")
    args = parser.parse_args()
    try:
        director.emit(run(args.job, args.model))
    except FileExistsError:
        parser.error("Worker already attempted this cycle or operation locked. Inspect status before resuming")
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc)[:240])


if __name__ == "__main__":
    main()
