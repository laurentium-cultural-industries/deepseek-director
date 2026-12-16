"""One current correction for native workers. Older copies stay with the supervisor."""
import hashlib
import json
import os
import tempfile
import time
from receipts import need

import re
from pathlib import Path

LIMIT = 1024
MAX_ATTACH_BYTES = 262144
EMPTY = b"# Supervisor\n"
LOCK_STALE_SECONDS = 600
LOCK_STALE_ENV = "DIRECTOR_STEER_LOCK_STALE_SECONDS"


def lock_window():
    """Seconds a lock whose owner cannot be proven dead is honoured. Bounded, default 600."""
    raw = os.getenv(LOCK_STALE_ENV, "").strip()
    try:
        value = int(raw)
    except ValueError:
        return LOCK_STALE_SECONDS
    return value if 1 <= value <= 86400 else LOCK_STALE_SECONDS


def _owner(lock):
    try:
        data = json.loads(lock.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _owner_alive(owner):
    """True/False when the recorded owner PID can be proven alive/dead here; None when it cannot."""
    pid = (owner or {}).get("pid")
    if type(pid) is not int or pid <= 0 or pid > 0x7FFFFFFF:
        return None
    if os.name == "nt":
        return None  # Windows PID probes can terminate or be reused; rely on age alone.
    if pid == os.getpid():
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return None
    return True


def _abandoned(lock, window):
    """A lock is taken over when its owner is provably dead, or when no owner can be proven and
    the lock is older than the window. An empty young lock is a writer mid-creation: never stolen.

    Idea (not code) from Hermes Agent agent/idle_schedule.py (_abandoned/_owner_alive/claim_run,
    MIT (c) 2025 Nous Research): owner identity plus age, and never remove a claim another
    process has since taken over.
    """
    try:
        stat = lock.stat()
    except OSError:
        return False
    raw = _owner(lock)
    if raw is not None:
        alive = _owner_alive(raw)
        if alive is not None:
            return not alive
    return time.time() - stat.st_mtime > window


class _Guard:
    """Cross-process mutex via O_EXCL guard file; a guard older than 30 s is itself stale."""

    def __init__(self, lock):
        self.path = Path(str(lock) + ".guard")
        self.fd = None

    def __enter__(self):
        for _ in range(2):
            try:
                self.fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                return self
            except FileExistsError:
                try:
                    if time.time() - self.path.stat().st_mtime > 30:
                        self.path.unlink(missing_ok=True)
                except OSError:
                    pass
        return self  # The guard directory is unwritable: proceed; the lock's own O_EXCL still decides.

    def __exit__(self, *_):
        if self.fd is not None:
            try:
                os.close(self.fd)
            finally:
                self.path.unlink(missing_ok=True)
        return False


def _create_lock(lock):
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.write(json.dumps({"pid": os.getpid(), "at": time.time()}))
    return True


def _take_lock(lock):
    """O_EXCL claim; in the guard, recover one abandoned lock. Never unlinks a lock it did not judge stale."""
    if _create_lock(lock):
        return True
    try:
        with _Guard(lock):
            if _create_lock(lock):
                return True
            if not _abandoned(lock, lock_window()):
                return False
            lock.unlink(missing_ok=True)
            return _create_lock(lock)
    except OSError:
        return False


def _release_lock(lock):
    """Drop this process's claim; a claim another process has taken over stays."""
    try:
        with _Guard(lock):
            owner = _owner(lock)
            if owner is not None and owner.get("pid") == os.getpid():
                lock.unlink(missing_ok=True)
    except OSError:
        pass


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


def replace(run, message=None):
    """Archive before replacing. Never show a half-written note. None clears at resume.

    A stale lock (owner proven dead, or no owner and older than the window) is recovered so a
    crashed writer cannot block steering forever; a live owner or a fresh empty lock still blocks.
    """
    data = EMPTY if message is None else pack(message)
    path = run / "STEER.md"
    lock = run.parent / "steer.lock"
    if not _take_lock(lock):
        raise ValueError("Steering in progress. Check steer.lock before retrying.")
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
        _release_lock(lock)
