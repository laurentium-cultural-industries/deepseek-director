# Claude in Director

Claude joins Director as a **worker**, the same way Codex and Grok do. Director stays the app: it owns the brief, the edit token, the checks and the review. Claude only supplies the work.

## Connection

`.mcp.json` at the repo root registers Director's local worker port (`agent.py serve`) for any Claude Code session opened here. It exposes four tools and nothing else:

| Tool | Use |
|---|---|
| `director_start` | Open or recover a job. Use `worker: "claude"`. No model is called. |
| `director_next` | Read the action, cycle, fresh edit token and latest correction. |
| `director_deliver` | Submit the whole file with the latest token and a short honest note. |
| `director_check` | Run the fixed structural check. `open_for_review` means a person still reviews. |

Job folders go to `.runtime/work`, controller state to `.state`. Both are gitignored. On Windows, if `python3` is not on PATH, change `command` to `python` (or `py` with `-3` first in `args`).

## Rules for Claude as worker

- Follow `plugin/skills/director-worker/SKILL.md` step by step.
- Read `director_next` again right before delivering; a correction or resume invalidates old tokens.
- Never mark your own work accepted. Review, gates, publishing and lessons belong to the supervisor (`director.py`, or `agent.py serve --supervisor`).
- One role per host: don't also load the supervisor entry in the same session.

## Check the wiring

`python3 -B -m unittest test_claude_wiring` starts the port over stdio, opens a job as `claude`, delivers a file and runs the check.
