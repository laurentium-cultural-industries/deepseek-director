"""Read-only native supervisor watch. Keep transcript, requests and session IDs private."""
import hashlib
import os
import re
import subprocess
import time

from receipts import need, read
from telemetry import summary


def _alive(pid):
    """Return True, False or None for an inaccessible foreground controller.

    Never use os.kill on Windows, where 0 can terminate a process.
    """
    if type(pid) is not int or not 0 < pid <= 0x7fffffff:
        return None
    if os.name != 'nt':
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except OSError:
            return None
        return True
    import ctypes
    from ctypes import wintypes as w
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (w.DWORD, w.BOOL, w.DWORD)
    kernel.OpenProcess.restype = w.HANDLE
    kernel.WaitForSingleObject.argtypes = (w.HANDLE, w.DWORD)
    kernel.WaitForSingleObject.restype = w.DWORD
    kernel.CloseHandle.argtypes = (w.HANDLE,)
    handle = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE only
    if not handle:
        return False if ctypes.get_last_error() == 87 else None  # ERROR_INVALID_PARAMETER
    try:
        return {0: False, 258: True}.get(kernel.WaitForSingleObject(handle, 0))
    finally:
        kernel.CloseHandle(handle)


def _stamp(path):
    try:
        stat = path.stat()
        return stat.st_size, stat.st_mtime_ns
    except OSError:
        return None


def _snapshot(run, cache):
    # Reuse the compact counters while nothing changes, including long renders.
    paths = [run / n for n in ("events.jsonl", "status", "result.md", "meta.json",
                               "requests", "responses")]
    for sub in ("requests", "responses"):
        paths.extend(sorted((run / sub).glob("*.json")))
    key = [(p, _stamp(p)) for p in paths]
    previous, data = cache.get(run, (None, None))
    if previous != key:
        data = summary(run)
        cache[run] = (key, data)
    return data


def _sample(folder, job, dispatch, stall_seconds, cache):
    run = folder / job["engine"]
    lock = folder / "start.lock"
    row = {"job": job["id"]}
    running = False
    if not run.exists() or not (run / "status").exists():
        if not lock.exists():
            if run.exists():
                return dict(row, state="unknown", action="investigate", issue="missing_status")
            return dict(row, state="prepared", action="read_brief")
        row.update(state="starting", action="wait")
        running = True
        stamp = _stamp(lock)
        if stamp and time.time() - stamp[1]/1e9 >= stall_seconds:
            row.update(action="inspect_progress", issue="startup_stalled")
    else:
        data = summary(run) if job["engine"]=="handoff" else _snapshot(run, cache)
        state = data["state"]
        if state not in {"running", "queued", "stopped", "done", "failed"}:
            return dict(row, state="unknown", action="investigate", issue="invalid_status")
        running = state in {"running", "queued"}
        row.update(state=state, cycle=data["cycles"], steps=data["usage"]["steps"], context=data["context"],
                   events=data["events"], tool_errors=data["tool_errors"])
        sid = data["session"]
        if sid:
            row["session_ref"] = hashlib.sha256(sid.encode()).hexdigest()[:12]
        if "Session identity changed." in data["reasons"]:
            return dict(row, action="investigate", issue="session_mismatch")
        # Keep only fixed action labels, counters, numeric request IDs and supervisor signals.
        # In particular, dispatch may contain a review note, file paths and gate arguments.
        choice = dispatch(folder, job, run, snapshot=data, stall_seconds=stall_seconds)
        row["action"] = choice["action"]
        if choice.get("signals"):
            row["signals"] = choice["signals"]
        if data["pending"]:
            ids = [i for i in data["pending"] if re.fullmatch(r"[0-9]{1,32}", i) and int(i)>0]
            if len(ids) != len(data["pending"]):
                return dict(row, action="investigate", issue="invalid_request_id")
            row["ids"] = ids
            row["approval_ids"] = [i for i in ids
                                   if read(run/"requests"/(i+".json")).get("kind")=="approval"]
        if running:
            stamp = _stamp(run/"events.jsonl")
            if stamp:
                row["idle_seconds"] = max(0, int(time.time() - stamp[1]/1e9))
                if row["action"] == "wait" and row["idle_seconds"] >= stall_seconds:
                    row.update(action="inspect_progress", issue="idle")
    if running and job["engine"]!="handoff":
        if not lock.is_file():
            return dict(row, action="investigate", issue="missing_controller_lock")
        alive = _alive(read(lock).get("pid"))
        if alive is not True:
            issue = "controller_exited" if alive is False else "controller_unknown"
            row.update(action="investigate", issue=issue)
    return row


def watch(base, jobs, dispatch, stall_seconds, timeout=None):
    timeout = 900 if timeout is None else timeout
    need(0 <= timeout <= 86400, "Use a native timeout between 0 and 86400 seconds")
    deadline = time.monotonic() + timeout
    cache = {}
    while True:
        rows = []
        for key, job in jobs.items():
            try:
                row = _sample(base/key, job, dispatch, stall_seconds, cache)
            except (ValueError, TypeError, OSError, AttributeError, KeyError, subprocess.SubprocessError):
                row = {"job": key, "action": "investigate", "issue": "inconsistent_state"}
            rows.append(row)
        ready = any(row["action"] != "wait" for row in rows)
        remaining = deadline - time.monotonic()
        if ready or remaining <= 0:
            return {"timed_out": not ready, "jobs": rows}
        time.sleep(min(2, remaining))
