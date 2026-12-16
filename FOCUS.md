# Small jobs and memory

Use a focused lead when the interface is settled and one file is missing. Use a team when multiple files, a skill library or connected tools are needed.

1. In a terminal at the Director root set a real project directory, then prepare the brief. This example writes a new motion function in a separate worktree with a Git commit. The task and a small contract go into the brief. Nothing starts during preparation.
2. Inspect the memory receipt and brief. Run start in the foreground only when ready to use the model. Authenticate by the signed-in account, an API key through your environment, or a routed provider — see Native authentication in GUIDE.md.
3. Run watch in a second terminal with the same state directory. After completion, use next to list the exact gates. Open the output before review.

```powershell
$env:DIRECTOR_DSH_AUTH='account'
python -B director.py init sculpture-01 --engine native --lane code --cwd 'D:\work\sculpture' --focus iris.js --task 'Write the motion function in iris.js' --context studies/iris/brief.txt --require 'syntax=node --check iris.js'
python -B director.py memory sculpture-01
python -B director.py start sculpture-01
```

```powershell
python -B director.py watch sculpture-01 --timeout 90
python -B director.py next sculpture-01
python -B director.py gate sculpture-01 syntax -- node --check iris.js
```

A focused assignment names one ordinary, top-level file. The prompt requests native file tools and leaves checks to the supervisor. Director omits its extra MCP servers, skill roots, reference search and team plan. It checks that the target changed, binds the file hash to the review and refuses a changed target before first launch. Always inspect the entire diff. This scope is a working instruction. dsh retains workspace-write permissions.

## How much context enters

| New native job | Focus | Standard team |
|---|---|---|
| Effort (DeepSeek routes; a `DIRECTOR_MODEL` route to another provider or a local gateway omits the field on the session model, focused or not) | high | max |
| Lead input warning | 48,000 | 120,000 |
| dsh compaction threshold ratio | 0.0625 | 0.125 |
| Approximate trigger on a 1,048,576-token window | 65,536 | 131,072 |
| Recent tokens requested for retention | 8,192 | 24,576 |
| Tool result pruning threshold, characters | 4,096 | 8,192 |

The rc.2 basic compactor uses the smaller of the ratio target and its available pressure budget. Retention is a setting for compaction. A large tool call or generation can cross the threshold before another step. These values are not hard caps. Compaction can discard detail and cause a cache miss. Keep the task contract on disk and write a short steer if a requirement drops out. The profile is saved at launch. Existing sessions, remote mdl and separate Eve agent sessions keep their own settings.

Approved rules are selected once per new job. Each includes an exception. Two pairs and 1,024 UTF-8 bytes are the maximum for the entire automatic supplement. Zero matches add zero bytes. The budget excludes your explicit brief, handoffs, skill reads, provider prefix and live session history. Keep them intentional. Use `--no-memory` to omit automatic recall or choose **No automatic memory** in Prepare job. Explicit tool lookups remain available on standard teams.

See [learning and rollback](LEARNING.md), [watch](WATCH.md) and [the Iris run](studies/iris).
