"""One lead, one target file, workstation runs the predeclared checks."""
import hashlib
import re
from pathlib import Path

def target(cwd, filename):
    if not re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9._-]{0,126}',filename) or filename.endswith('.') or filename.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}:
        raise ValueError('Focus needs a plain project-root filename')
    path=Path(cwd)/filename
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink!=1)):
        raise ValueError('Focus target must be an ordinary file')
    return path

def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None

def prepare(a,j):
    import workspace_inputs
    if j['engine'] not in ('native','handoff') or j['attached'] or j['selfmod'] or a.visual_scope or a.behaviour_scope or a.eve or a.cue or a.find:
        raise ValueError('Focus is for new native or handoff single-file work, without team scopes, templates or catalogue search')
    path=target(j['cwd'],a.focus)
    j.update(focus=a.focus, bind_focus=True, original=checksum(path), team_plan=[], matches=[])
    parts = [j['task'], j['cause'], j['context']]
    ws_lines = workspace_inputs.brief_lines(j['lane'])
    pack_refs = [f"- {r['path']} ({r['bytes']} bytes)" for r in j.get('refs', [])]
    if ws_lines or pack_refs:
        parts.append("Reference packs and workspace inputs (read-only):\n" + "\n".join([*pack_refs, *ws_lines]))
    return '\n'.join(filter(None,parts))

def prompt(j,run,task,*,resuming=False):
    path=target(j['cwd'],j['focus'])
    action='Read the target, then edit it' if path.exists() else 'Create it now using the native write tool'
    contract=(f"Apply the correction above to the existing assignment. If needed, recover the contract from {run.parent / 'brief.md'}."
              if resuming else "The complete brief is above.")
    return f"""One focused assignment. You are the sole designer and implementer.
The only project file you own is {path}. {action}.
{task}

{contract} Read {run / 'STEER.md'} for any supervisor correction, then write the project file. Use native file tools only. No shell, installations, delegation, parent-folder searches or external actions. The supervisor will run all tests and render the result separately.
After saving, write {run / 'result.md'} with the filename, your design choice and any limitation. State that gates await supervisor review. Then end the turn."""

def changed(j):
    if j.get('focus'):
        path=target(j['cwd'],j['focus'])
        if not path.exists() or not path.read_bytes().strip() or checksum(path)==j.get('original'):
            raise ValueError('Focused job produced no new or changed file')
        return checksum(path)
