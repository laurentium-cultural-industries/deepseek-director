"""One current correction for native workers. Older copies stay with the supervisor."""
import hashlib
import os
import tempfile
import time
from receipts import need

import re
from pathlib import Path

LIMIT = 1024
MAX_ATTACH_BYTES = 262144
EMPTY = b"# Supervisor\n"


def pack(message):
    data = message.strip().encode("utf-8")
    need(data and b"\0" not in data, "Supply a nonempty correction without NUL")
    need(len(data) <= LIMIT, f"Correction is {len(data)} bytes. Keep it within {LIMIT} UTF-8 bytes.")
    return data


def build_file_pointer(run, source_path, summary_text=None):
    """Copy a longer UTF-8 correction note into run/steer-notes and return a <=1024B pointer message."""
    given = Path(source_path)
    need(not given.is_symlink() and given.is_file(), "Correction file must be an ordinary file")
    src = given.resolve(strict=True)
    raw = src.read_bytes()
    need(raw.strip() and b"\0" not in raw, "Correction file must be nonempty UTF-8 without NUL")
    need(len(raw) <= MAX_ATTACH_BYTES, f"Correction file exceeds {MAX_ATTACH_BYTES} bytes")
    text = raw.decode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", src.name).strip("._") or "note.md"
    notes_dir = run / "steer-notes"
    notes_dir.mkdir(parents=True, exist_ok=True)
    staged = notes_dir / f"{digest[:12]}-{safe_name}"
    if not staged.exists():
        with tempfile.NamedTemporaryFile(dir=notes_dir, delete=False) as tmp:
            tmp_path = Path(tmp.name)
            tmp.write(raw)
        os.replace(tmp_path, staged)
    head = (summary_text or "").strip() or next((ln.strip() for ln in text.splitlines() if ln.strip()), src.name)
    tail = f"\nRead full correction note: {staged}\nSource: {src} ({len(raw)} bytes, sha256:{digest[:12]})"
    budget = LIMIT - len(tail.encode("utf-8")) - 12
    summary_bytes = head.encode("utf-8")
    if len(summary_bytes) > max(16, budget):
        head = summary_bytes[:max(16, budget)].decode("utf-8", errors="ignore").rstrip()
    msg = head + tail
    pack(msg)
    return dict(message=msg, staged=str(staged), source=str(src), bytes=len(raw), sha256=digest)


def attach_file(run, source_path, summary_text=None):
    """Attach a long correction file by path and update STEER.md with the bounded pointer."""
    info = build_file_pointer(run, source_path, summary_text)
    res = replace(run, info["message"])
    res.update({k: info[k] for k in ("staged", "source", "bytes", "sha256")})
    return res


def replace(run, message=None):
    """Archive before replacing. Never show a half-written note. None clears at resume."""
    data = EMPTY if message is None else pack(message)
    path = run / "STEER.md"
    lock = run.parent / "steer.lock"
    try:
        lock.touch(exist_ok=False)
    except FileExistsError as exc:
        raise ValueError("Steering in progress. Check steer.lock before retrying.") from exc
    tmp = None
    try:
        need(not path.is_symlink(), "Unexpected STEER.md link")
        old = path.read_bytes() if path.exists() else EMPTY
        changed = old != data
        if changed:
            if old.strip() and old.replace(b"\r\n", b"\n") != EMPTY:
                archive = run.parent / "steers"
                archive.mkdir(exist_ok=True)
                with (archive / f"{time.time_ns()}-{hashlib.sha256(old).hexdigest()[:12]}.md").open("xb") as stream:
                    stream.write(old)
            with tempfile.NamedTemporaryFile(dir=run, delete=False) as staged:
                tmp = type(path)(staged.name)
                staged.write(data)
            os.replace(tmp, path)
        return dict(changed=changed, active_bytes=len(data), max_bytes=LIMIT)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)
