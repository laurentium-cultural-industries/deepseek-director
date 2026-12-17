"""Read-only discovery for Lexi's verstak-demo, laurentium-motion, and motion-foundry workspace inputs."""
from pathlib import Path
import os
import re

HERE = Path(__file__).resolve().parent
SHA = re.compile(r"[0-9a-f]{40}")


def _resolve_dir(candidates):
    for raw in candidates:
        if not raw:
            continue
        p = Path(raw).expanduser()
        if p.is_dir():
            return p.resolve()
    return None


def _git_head(repo_dir):
    git_entry = repo_dir / ".git"
    if git_entry.is_file():
        try:
            text = git_entry.read_text(encoding="utf-8", errors="replace").strip()
            if text.startswith("gitdir:"):
                git_entry = (repo_dir / text.split(":", 1)[1].strip()).resolve()
        except OSError:
            return None
    head_file = git_entry / "HEAD"
    if not head_file.is_file():
        return None
    try:
        head = head_file.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None
    if head.startswith("ref: "):
        ref = head[5:].strip()
        if not ref.startswith("refs/heads/") or ".." in ref.split("/") or Path(ref).is_absolute():
            return {"branch": None, "head": None}
        branch = ref.removeprefix("refs/heads/")
        sha = None
        try:
            base = git_entry.resolve()
            ref_file = (base / ref).resolve()
            if ref_file.is_relative_to(base) and ref_file.is_file():
                value = ref_file.read_text(encoding="utf-8", errors="replace").strip()
                if SHA.fullmatch(value):
                    sha = value[:12]
        except OSError:
            sha = None
        return {"branch": branch, "head": sha}
    return {"branch": None, "head": head[:12] if SHA.fullmatch(head) else None}


def _subdirs(folder, limit=64):
    if not folder or not folder.is_dir():
        return []
    return [p.name for p in sorted(folder.iterdir()) if p.is_dir() and not p.name.startswith(".")][:limit]


def verstak_demo(explicit=None):
    """Return read-only descriptor for verstak-demo components, pieces, tokens, and rules."""
    candidates = [explicit, os.environ.get("DIRECTOR_VERSTAK_DEMO"), "/workspace/site-wright/verstak-demo", str(HERE.parent / "verstak-demo")]
    root = None
    for raw in candidates:
        p = _resolve_dir([raw])
        if p and (p / "package.json").is_file() and (p / "src").is_dir():
            root = p
            break
    if not root:
        return {"available": False, "env": "DIRECTOR_VERSTAK_DEMO", "root": None}
    rules = [str(root / rel) for rel in ("AGENTS.md", "site-wright/SITE-WRIGHT.md", "site-wright/MEMORY.md") if (root / rel).is_file()]
    no_boxes = root / "site-wright/tools/check-no-boxes.mjs"
    css_dir = root / "src/app"
    tokens_css = [str(p) for p in sorted(css_dir.glob("*.css"))] if css_dir.is_dir() else []
    components_dir = root / "src/components"
    presets_dir = root / "src/presets"
    return {
        "available": True,
        "read_only": True,
        "env": "DIRECTOR_VERSTAK_DEMO",
        "root": str(root),
        "rules": rules,
        "no_boxes_check": str(no_boxes) if no_boxes.is_file() else None,
        "components_dir": str(components_dir) if components_dir.is_dir() else None,
        "tokens_css": tokens_css,
        "presets_dir": str(presets_dir) if presets_dir.is_dir() else None,
    }


def laurentium_motion(explicit=None):
    """Return read-only descriptor for laurentium-motion v2 engine, compose/render skills, and agent-tools."""
    candidates = [explicit, os.environ.get("DIRECTOR_LAURENTIUM_MOTION"), "/workspace/laurentium-motion", str(HERE.parent / "laurentium-motion")]
    root = None
    for raw in candidates:
        p = _resolve_dir([raw])
        if p and (p / "engine/loom.mjs").is_file():
            root = p
            break
    if not root:
        return {"available": False, "env": "DIRECTOR_LAURENTIUM_MOTION", "root": None}
    skills = [str(root / rel) for rel in ("skills/compose-motion", "skills/render-motion") if (root / rel).is_dir()]
    agent_tools = root / "agent-tools/laurentium-motion-tools"
    mixer = root / "Laurentium-Mixer.html"
    instruments = _subdirs(root / "instruments")
    return {
        "available": True,
        "read_only": True,
        "env": "DIRECTOR_LAURENTIUM_MOTION",
        "root": str(root),
        "engine": str(root / "engine/loom.mjs"),
        "mixer": str(mixer) if mixer.is_file() else None,
        "skills": skills,
        "agent_tools": str(agent_tools) if agent_tools.is_dir() else None,
        "instruments": instruments,
    }


def motion_foundry_workspace(explicit=None):
    """Return read-only inventory of Motion Foundry kits, components, engines, skills, films, and active projects."""
    candidates = [
        explicit,
        os.environ.get("DIRECTOR_MOTION_FOUNDRY"),
        os.environ.get("LCI_FOUNDRY"),
        "/workspace/motion-foundry-repo",
        "/workspace/mf-toolskit",
        "/workspace/mf-oneturn",
    ]
    root = None
    for raw in candidates:
        p = _resolve_dir([raw])
        if p and ((p / "components").is_dir() or (p / "kits").is_dir() or (p / "refs/refs.json").is_file()):
            root = p
            break

    parent_raw = os.environ.get("DIRECTOR_MOTION_FOUNDRY_PARENT")
    parent = _resolve_dir([parent_raw]) if parent_raw else (root.parent if root else _resolve_dir(["/workspace"]))
    active_projects = []
    if parent and parent.is_dir():
        seen = set()
        for entry in sorted(parent.iterdir()):
            if not entry.is_dir():
                continue
            if not (entry.name.startswith("mf-") or entry.name == "lm-gaps"):
                continue
            resolved = entry.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            git_info = _git_head(resolved) or {}
            docs = [str(resolved / d) for d in ("LOG.md", "WORKFLOW.md", "MEMORY.md", "AGENTS.md") if (resolved / d).is_file()]
            active_projects.append({
                "name": entry.name,
                "path": str(resolved),
                "branch": git_info.get("branch"),
                "head": git_info.get("head"),
                "docs": docs,
            })

    if not root and not active_projects:
        return {"available": False, "env": "DIRECTOR_MOTION_FOUNDRY", "root": None, "active_projects": []}

    comps = _subdirs(root / "components", limit=200) if root else []
    return {
        "available": True,
        "read_only": True,
        "env": "DIRECTOR_MOTION_FOUNDRY",
        "root": str(root) if root else None,
        "kits": _subdirs(root / "kits") if root else [],
        "components_count": len(comps),
        "components": comps,
        "engines": _subdirs(root / "engines") if root else [],
        "skills": _subdirs(root / "skills") if root else [],
        "films": _subdirs(root / "films") if root else [],
        "active_projects": active_projects,
    }


def _existing_inputs():
    from direction import foundry
    try:
        import creative_mcp
        rec = creative_mcp.recorded()
        od = os.environ.get("DIRECTOR_OPENDESIGN") or rec.get("DIRECTOR_OPENDESIGN") or r"D:\SkillRepos\nexu-io_open-design"
        om = os.environ.get("DIRECTOR_OPENMOTION") or rec.get("DIRECTOR_OPENMOTION") or r"D:\VerstakPrivate\openmotion"
        motion = Path(creative_mcp.motion_data_dir())
    except Exception:
        od, om, motion = (os.environ.get("DIRECTOR_OPENDESIGN", r"D:\SkillRepos\nexu-io_open-design"),
                          os.environ.get("DIRECTOR_OPENMOTION", r"D:\VerstakPrivate\openmotion"), None)
    verstak = Path(os.environ.get("VERSTAK_ROOT", r"D:\verstak"))
    opendesign, openmotion = Path(od).expanduser(), Path(om).expanduser()
    f = foundry()
    existing = {
        "verstak": {"env": "VERSTAK_ROOT", "path": str(verstak), "available": verstak.is_dir()},
        "foundry": {"env": "LCI_FOUNDRY", "path": str(f) if f else None, "available": bool(f)},
        "opendesign": {"env": "DIRECTOR_OPENDESIGN", "path": str(opendesign), "available": opendesign.is_dir()},
        "openmotion": {"env": "DIRECTOR_OPENMOTION", "path": str(openmotion), "available": openmotion.is_dir()},
    }
    if motion is not None:
        existing["motion_data_dir"] = {"env": "DIRECTOR_MOTION_DATA_DIR", "path": str(motion), "available": motion.is_dir()}
    return existing


def summary():
    """Return both existing and newly wired workspace inputs without duplicating existing wiring."""
    return {
        "existing": _existing_inputs(),
        "new": {
            "verstak_demo": verstak_demo(),
            "laurentium_motion": laurentium_motion(),
            "motion_foundry": motion_foundry_workspace(),
        },
    }


def for_scope(scope="all"):
    """Return read-only details for one scope or all newly wired workspace inputs."""
    if scope == "verstak-demo":
        return verstak_demo()
    if scope == "laurentium-motion":
        return laurentium_motion()
    if scope == "motion-foundry":
        return motion_foundry_workspace()
    return summary()


def brief_lines(lane):
    """Build concise read-only workspace reference bullets for job briefs."""
    lines = []
    vd = verstak_demo()
    lm = laurentium_motion()
    mf = motion_foundry_workspace()
    if vd["available"] and lane in ("site", "studio", "mix", "motion", "one-turn", "odyssey", "code"):
        lines.append(f"- verstak-demo (read-only components/tokens/rules) — {vd['root']}")
        if vd.get("no_boxes_check"):
            lines.append(f"  no-boxes gate — {vd['no_boxes_check']}")
    if lm["available"] and lane in ("motion", "one-turn", "demo04", "odyssey", "site", "studio"):
        lines.append(f"- laurentium-motion v2 (read-only engine/loom.mjs, compose-motion, render-motion, agent-tools) — {lm['root']}")
    if mf["available"] and lane in ("motion", "one-turn", "demo04", "odyssey", "site", "studio"):
        lines.append(
            f"- motion-foundry workspace (read-only kits={len(mf['kits'])}, components={mf['components_count']}, "
            f"engines={len(mf['engines'])}, skills={len(mf['skills'])}, films={len(mf['films'])}, "
            f"active_projects={len(mf['active_projects'])}) — {mf['root'] or 'workspace clones'}"
        )
    return lines
