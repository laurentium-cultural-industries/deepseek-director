"""Read mdl + dsh rc.2 headless output. Eligibility opens review, never accepts it.

Data sources: ops/model-delegate/bin/mdl and dsh-v0.3.0-rc.2
packages/bundle/headless/src/json-stream.ts. No child sessions or tool bodies
are added to the returned lead counters. One NDJSON record is read at a time.
"""
import hashlib
import json
import os
from collections import Counter, deque
from datetime import datetime
from pathlib import Path

BUCKETS = ("inputTokens", "cacheReadTokens", "cacheWriteTokens", "outputTokens")
WAIT = {"wait_agent", "job_output", "ask_user_question"}
BOOKKEEPING = {"todo_write", "team_task_update", "update_goal"}
INSPECTION = {"read", "glob", "grep", "list", "list_dir", "read_file"}
DEFAULT_WARN_TOKENS = 120_000
CONTEXT_WARNING = "Large input. Keep this session and summarize progress, blockers and the next edit briefly."


def _context(latest_input, advice, focused=False):
    """One lead request in this invocation. Aggregated billing totals stay separate."""
    fallback=48_000 if focused else DEFAULT_WARN_TOKENS
    raw = os.environ.get("DIRECTOR_CONTEXT_WARN_TOKENS", str(fallback)).strip()
    try:
        limit = int(raw) if raw.isascii() and raw.isdecimal() else 0
    except ValueError:
        limit = 0
    if limit <= 0:
        limit = fallback
        advice.append(f"Invalid DIRECTOR_CONTEXT_WARN_TOKENS. Using {limit}.")
    warning = None if latest_input is None else latest_input >= limit
    if warning:
        advice.append(CONTEXT_WARNING)
    return dict(input_tokens=latest_input, warn_tokens=limit, warning=warning)


def _invalid(*_):
    raise ValueError("invalid JSON record")


def _unique(pairs):
    obj = dict(pairs)
    return obj if len(obj) == len(pairs) else _invalid()


def _decode(data):
    return json.loads(data, parse_constant=_invalid, object_pairs_hook=_unique)


def _identifier(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 256


def _stamp(path):
    try:
        stat = path.stat()
        return stat.st_size, stat.st_mtime_ns
    except OSError:
        return None


def summary(run: Path) -> dict:
    run = Path(run)
    if run.name=="handoff" and (run.parent/"job.json").is_file():
        from handoff import summary as worker_summary
        return worker_summary(run)
    status, log, meta, result = (run / n for n in
        ("status", "events.jsonl", "meta.json", "result.md"))
    tracked = (status, log, meta, result, run / "requests", run / "responses")
    before = list(map(_stamp, tracked))
    reasons, advice, pending = [], [], []
    try:
        state = status.read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeError):
        state = "unknown"
    if state != "done":
        reasons.append("Wrapper status is not done.")
    try:
        metadata = _decode(meta.read_text(encoding="utf-8-sig"))
        if not isinstance(metadata, dict) or metadata.get("harness") != "dsh":
            _invalid()
    except (OSError, ValueError, RecursionError):
        reasons.append("Missing or invalid dsh metadata.")
        metadata = {}
    expected = metadata.get("session")
    if state == "done" and not _identifier(expected):
        reasons.append("Missing session in meta.json.")
    try:
        with result.open(encoding="utf-8-sig") as handle:
            if not any(line.strip() for line in handle):
                reasons.append("Empty result.md.")
    except (OSError, UnicodeError):
        reasons.append("Missing or unreadable result.md.")

    exchange = hashlib.sha256()
    relay_count = 0
    try:
        requests = run / "requests"
        responses = run / "responses"
        if not requests.is_dir() or not responses.is_dir():
            reasons.append("Missing relay directory.")
        for path in sorted(requests.iterdir()):
            if path.suffix != ".json":
                continue
            try:
                request_raw = path.read_bytes()
                request = _decode(request_raw.decode("utf-8-sig"))
                if not isinstance(request, dict) or not request:
                    _invalid()
                response_raw = (responses / path.name).read_bytes()
                response = _decode(response_raw.decode("utf-8-sig"))
                if not isinstance(response, dict) or not response:
                    _invalid()
                if request.get("kind") == "approval" and response.get("answer") not in ("yes", "no"):
                    _invalid()
                # Bind the actual pair without returning connector arguments or results.
                for payload in (os.fsencode(path.name), request_raw, response_raw):
                    exchange.update(hashlib.sha256(payload).digest())
                relay_count += 1
            except (OSError, ValueError, RecursionError):
                pending.append(path.stem)
    except OSError:
        reasons.append("Cannot read relay directory.")
    if pending:
        reasons.append("Unanswered or invalid relay exchange.")
        advice.append("Resolve pending IDs once. Check the connector receipt before any retry.")

    tools, totals, seen = Counter(), Counter(), Counter()
    latest_input = None
    tail = deque(maxlen=5)
    inspection_steps, inspection_only = 0, True
    session = ""
    cycles = events = malformed = truncated = thinking = errors = steps = samples = 0
    repeats = peak = 0
    prior = code = started = None
    opened = final = completed = failed = exited = mismatch = False
    bad_lines = []
    try:
        with log.open("rb") as handle:
            for number, raw in enumerate(handle, 1):
                if not raw.strip():
                    continue
                events += 1
                try:
                    event = _decode(raw.decode("utf-8-sig"))
                    if not isinstance(event, dict):
                        _invalid()
                    kind = event.get("type")
                    if kind == "mdl":
                        action = event.get("event")
                        if action in ("start", "resume"):
                            if action != ("resume" if cycles else "start"):
                                _invalid()
                            cycles += 1
                            latest_input = None
                            inspection_steps, inspection_only = 0, True
                            tail.clear()
                            opened = final = completed = failed = exited = False
                            prior = code = started = None
                            repeats = 0
                            if "at" in event:
                                started = datetime.fromisoformat(event["at"].replace("Z", "+00:00"))
                            continue
                        if action != "exit" or not cycles or exited or type(event.get("code")) is not int:
                            _invalid()
                        code = event["code"]
                        exited = True
                        continue
                    if not cycles or exited or final:
                        _invalid()
                    if kind == "error":
                        failed = True
                        continue
                    if kind == "session":
                        sid = event.get("sessionId")
                        if opened or not _identifier(sid):
                            _invalid()
                        opened = True
                        session = session or sid
                        mismatch |= sid != session or bool(expected and sid != expected)
                        continue
                    if not opened:
                        _invalid()
                    if kind == "final":
                        final = True
                        mismatch |= event.get("sessionId") != session
                        why = event.get("reason")
                        completed = isinstance(why, dict) and why.get("kind") == "completed"
                        if event.get("truncated"):
                            _invalid()
                        continue
                    if kind not in ("status", "thinking", "text", "tool_call", "tool_result"):
                        _invalid()
                    if event.get("truncated"):
                        truncated += 1
                    if kind == "thinking":
                        thinking += 1
                    elif kind == "tool_result":
                        errors += event.get("status") == "error"
                    elif kind == "tool_call":
                        name = event.get("tool")
                        if event.get("truncated"):
                            inspection_only = False
                            prior, repeats = None, 0
                            continue
                        if not _identifier(name) or "input" not in event:
                            _invalid()
                        tools[name] += 1
                        tail.append(name)
                        if name not in INSPECTION and name not in BOOKKEEPING:
                            inspection_only = False
                        if name in WAIT:
                            prior, repeats = None, 0
                        elif name not in BOOKKEEPING:
                            args = event["input"]
                            if isinstance(args, dict):
                                args = {k: v for k, v in args.items() if k != "description"}
                            key = hashlib.sha256(json.dumps([name, args], sort_keys=True).encode()).digest()
                            repeats = repeats + 1 if key == prior else 1
                            prior, peak = key, max(peak, repeats)
                    elif kind == "status" and event.get("phase") == "step_end":
                        latest_input = None
                        steps += 1
                        inspection_steps = inspection_steps + 1 if inspection_only else 0
                        inspection_only = True
                        if "usage" in event:
                            usage = event["usage"]
                            if not isinstance(usage, dict):
                                _invalid()
                            for key in BUCKETS:
                                if key in usage:
                                    value = usage[key]
                                    if type(value) is not int or value < 0:
                                        _invalid()
                                    seen[key] += 1
                                    totals[key] += value
                            samples += 1
                            if not event.get("truncated") and all(k in usage for k in BUCKETS[:3]):
                                latest_input = sum(usage[k] for k in BUCKETS[:3])
                except (ValueError, TypeError, AttributeError, RecursionError):
                    malformed += 1
                    if len(bad_lines) < 5:
                        bad_lines.append(number)
    except OSError:
        reasons.append("Missing or unreadable events.jsonl.")

    if malformed:
        reasons.append("Malformed or out-of-order event records.")
    if mismatch:
        reasons.append("Session identity changed.")
    if not cycles or not opened:
        reasons.append("Missing invocation or session.")
    if not exited or code != 0:
        reasons.append("Latest invocation lacks a zero mdl exit.")
    if failed or not final or not completed:
        reasons.append("Latest invocation lacks a clean completed final.")
    if started and started.tzinfo and before[3] and before[3][1] / 1e9 < started.timestamp():
        reasons.append("result.md predates latest invocation.")
    if before != list(map(_stamp, tracked)):
        reasons.append("Run changed while reading. Refresh before review.")

    usage = {key: totals[key] if steps and seen[key] == steps else None for key in BUCKETS}
    usage.update(steps=steps, samples=samples, cacheHitRate=None)
    if all(usage[key] is not None for key in BUCKETS[:3]):
        inputs = sum(usage[key] for key in BUCKETS[:3])
        if inputs:
            usage["cacheHitRate"] = usage["cacheReadTokens"] / inputs
    if not steps or any(usage[key] is None for key in BUCKETS):
        advice.append("Usage is incomplete. Reconcile provider receipts before costing.")
    if repeats >= 3:
        advice.append("Compare repeated calls with output changes and render progress before steering.")
    if errors or truncated:
        advice.append("Inspect failed or truncated tool records in the durable session.")
    if not reasons:
        advice.append("Open the artifact or diff and check independent gate receipts before acceptance.")
    return dict(eligible=not reasons, session=session, state=state, pending=pending,
                relay_sha256=exchange.hexdigest() if relay_count else None,
                context=_context(latest_input, advice, metadata.get("focused") is True),
                reasons=reasons, advice=advice, cycles=cycles, usage=usage,
                inspection_steps=inspection_steps,
                tool_counts=dict(tools), tool_errors=errors, recent_tools=list(tail),
                repeats=repeats, peak_repeats=peak, exit_code=code, completed=completed,
                stopped=state == "stopped", malformed=malformed, bad_lines=bad_lines,
                truncated=truncated, events=events, thinking_blocks=thinking)
