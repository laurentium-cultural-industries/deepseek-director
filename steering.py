"""One current correction for native workers. Older copies stay with the supervisor."""
import hashlib
import os
import tempfile
import time
from receipts import need

LIMIT = 1024
EMPTY = b"# Supervisor\n"


def pack(message):
    data = message.strip().encode("utf-8")
    need(data and b"\0" not in data, "Supply a nonempty correction without NUL")
    need(len(data) <= LIMIT, f"Correction is {len(data)} bytes. Keep it within {LIMIT} UTF-8 bytes.")
    return data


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
