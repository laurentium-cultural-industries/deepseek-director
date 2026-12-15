# Watch a native job

Leave the foreground job running. Use a second terminal in the same Director installation and set the same `DIRECTOR_STATE` if you changed it.

```sh
python -B director.py watch shot-01 --timeout 0
python -B director.py watch shot-01 poster-02 --stall 5 --timeout 90
```

The first command samples once. The second watches two jobs for up to 90 seconds and flags five minutes of silence. The defaults are five idle minutes and a 900-second wait. Native timeouts are whole seconds from 0 to 86400. Use a separate command for mdl jobs. Director passes those to the existing mdl watcher without a native timeout.

Read `jobs` in the JSON response. The command returns when any job needs attention, with one row per job. It checks every two seconds and reuses prior counters when the job files remain unchanged. `timed_out: true` means all rows still say `wait`. Re-arm the same watch. The agent keeps running.

| Action | Supervisor response |
| --- | --- |
| `read_brief` | Read the prepared job before starting it. |
| `relay` | Open each pending request once. `approval_ids` identifies requests needing an explicit decision. Answer through Director. |
| `inspect_progress` | Check the target diff, render counter and requests. Steer the same session if the work has stalled. |
| `investigate` | Inspect the job with `python -B director.py next JOB`. Confirm the foreground process and any render are actually stopped before recovery. |
| `run_checks`, `open_for_review`, `repair`, `review_recorded` | Use `next JOB` to see the exact checks, artifact or review. Open the output yourself. |

## Keep the next message short

For a started job, `watch`, `status` and `next` include a `context` object. Its `input_tokens` estimate adds input, cache reads and cache writes from the latest completed lead step in the current invocation. It resets on resume. Missing or incomplete measurements produce `null`. The separate `usage` totals cover the entire job.

`warning` turns on at `warn_tokens`, initially 48,000 for new focused jobs and 120,000 for teams. Set `DIRECTOR_CONTEXT_WARN_TOKENS` to a positive whole number in the supervisor terminal to change it. Invalid values fall back to the job default. This is a local advisory threshold. A pending relay comes first. If the agent needs direction, keep the same session and give one brief summary of progress, blockers and the next edit. Director leaves history intact.

`session_ref` is a short fingerprint for correlating snapshots. It cannot resume a job. Director resumes by job ID. The watcher withholds raw session IDs, prompts, reasoning, tool arguments, review notes and gate commands. It checks the launcher's local PID, which may be reused, and the event file's modification time. A live launcher alone says nothing about its child's progress. The watcher never starts, stops, approves, accepts or removes locks.
