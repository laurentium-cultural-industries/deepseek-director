"""Fetch pinned skill directories as data. No npx, pip, hooks, telemetry or global config."""
import argparse
import concurrent.futures as cf
import hashlib
import http.client
import json
import os
from pathlib import Path, PurePosixPath
import tempfile
import subprocess
import threading
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

BASE = Path(__file__).resolve().parent
LOCK = BASE / "packs.lock.json"
TARGET = BASE / ".creative" / "packs"
THREAD = threading.local()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe(rel):
    parts = rel.split("/")
    require(all(p not in ("", ".", "..") and ":" not in p and "\\" not in p
                and p.rstrip(" .") == p for p in parts), f"Unsafe source path {rel!r}")
    return PurePosixPath(rel)


def manifest(root):
    """Hash relative names and raw content. Line endings are significant."""
    entries = []
    total = 0
    for path in root.rglob("*"):
        require(not path.is_symlink() and not getattr(path, "is_junction", lambda: False)(),
                f"Linked entry {path}")
        if path.is_file():
            data = path.read_bytes()
            entries.append((path.relative_to(root).as_posix(), hashlib.sha256(data).hexdigest()))
            total += len(data)
    digest = hashlib.sha256(json.dumps(sorted(entries), separators=(",", ":")).encode()).hexdigest()
    return {"files": len(entries), "bytes": total, "sha256": digest}


def github(url):
    """Read a GitHub API document, authenticated when a token is in the environment."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    headers = {"User-Agent": "Director-skill-mirror/1"}
    if token:
        headers["Authorization"] = "Bearer " + token
    with urlopen(Request(url, headers=headers), timeout=45) as response:
        return json.load(response)


def git_tree(repo, rev):
    """Same shape as the GitHub trees API, read from a shallow Git fetch. Used when the API is unreachable."""
    with tempfile.TemporaryDirectory() as tmp:
        run = lambda *a: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True, text=True).stdout
        run("init", "-q")
        run("fetch", "-q", "--depth", "1", f"https://github.com/{repo}", rev)
        require(run("rev-parse", "FETCH_HEAD^{commit}").strip() == rev, "Unexpected fetched commit")
        tree_sha = run("rev-parse", "FETCH_HEAD^{tree}").strip()
        items = []
        for line in run("ls-tree", "-r", "-t", "-l", "-z", "FETCH_HEAD").split("\0"):
            if not line:
                continue
            meta, path = line.split("\t", 1)
            mode, kind, sha, size = meta.split()
            items.append({"path": path, "mode": mode, "type": kind, "sha": sha,
                          **({"size": int(size)} if kind == "blob" else {})})
    return {"sha": rev, "tree_sha": tree_sha, "truncated": False, "tree": items}


def tree(repo, rev):
    """Recursive tree for repo@rev: the GitHub API first, then Git itself if the API refuses."""
    try:
        return github(f"https://api.github.com/repos/{repo}/git/trees/{rev}?recursive=1")
    except OSError:
        return git_tree(repo, rev)


def plan(source):
    repo, rev = source["repo"], source["commit"]
    listing = tree(repo, rev)
    require(not listing["truncated"] and listing["sha"] == rev, "Incomplete or unexpected Git tree")
    paths = {}
    for obj in listing["tree"]:
        raw = obj["path"]
        if obj["type"] == "tree":
            continue
        if raw == "LICENSE":
            rel = "_notices/" + repo.replace("/", "--") + ".txt"
        elif raw.startswith("skills/") and raw.split("/")[1] in source["skills"]:
            rel = raw[len("skills/"):]
        else:
            continue
        require(obj["mode"] in ("100644", "100755"), f"Unsupported Git mode for {raw}")
        paths[safe(rel)] = (f"/{repo}/{rev}/" + quote(raw), obj["sha"], obj["size"])
    return paths


def download(task):
    dest, (url, expected, size) = task
    for attempt in range(4):
        conn = getattr(THREAD, "conn", None)
        if not conn:
            conn = THREAD.conn = http.client.HTTPSConnection("raw.githubusercontent.com", timeout=22)
        try:
            conn.request("GET", url, headers={"User-Agent": "Director-skill-mirror/1"})
            response = conn.getresponse()
            data = response.read(size + 1)
            require(response.status == 200 and len(data) == size, f"HTTP {response.status} for {url}")
            blob = hashlib.sha1(f"blob {size}\0".encode() + data).hexdigest()
            require(blob == expected, f"Git object mismatch for {url}")
            break
        except (OSError, ValueError, http.client.HTTPException):
            conn.close()
            THREAD.conn = None
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)


def inspect(root, lock):
    require(root.is_dir() and not root.is_symlink(), f"Missing or linked directory {root}")
    expected = {name for src in lock["sources"] for name in src["skills"]}
    found = {p.parent.name for p in root.glob("*/SKILL.md")}
    require(found == expected, f"Unexpected skill set: {sorted(found ^ expected)}")
    for name in sorted(found):
        text = (root / name / "SKILL.md").read_text(encoding="utf-8-sig")
        require(text.strip(), f"Missing instructions in {name}")
    state = manifest(root)
    require(state == lock.get("manifest"), f"Content differs from lock: {state}")
    return state


def install(target, lock):
    if target.exists():
        return inspect(target, lock)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".packs-") as tmp:
        stage = Path(tmp) / "new"
        tasks = {}
        seen = set()
        for src in lock["sources"]:
            rows = plan(src)
            for path, spec in rows.items():
                key = str(path).casefold()
                require(key not in seen, f"Duplicate target {key}")
                seen.add(key)
                tasks[stage / path] = spec
            print(src["repo"], len(rows), "files", flush=True)
        with cf.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(download, tasks.items()))
        state = inspect(stage, lock)
        require(not target.exists(), "Destination changed during download")
        stage.rename(target)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--install", action="store_true", help="Fetch pinned files if absent")
    group.add_argument("--check", action="store_true", help="Offline verification (default)")
    args = parser.parse_args()
    lock = json.loads(LOCK.read_text(encoding="utf-8-sig"))
    require(lock["format"] == 1, "Unsupported lock format")
    require("manifest" in lock, "Missing pinned checksum")
    if args.install:
        result = install(TARGET, lock)
    else:
        result = inspect(TARGET, lock)
    print(json.dumps({"skills": sum(len(s["skills"]) for s in lock["sources"]), **result}))


if __name__ == "__main__":
    main()
