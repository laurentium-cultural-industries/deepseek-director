# Run a worker you already have

Use this when an existing Codex, Grok or other agent can edit a shared Git worktree. Director prepares the brief, tracks the delivery, runs the checks and records your review. The host assigns the agent and keeps its conversation open. No provider account is needed for this route. The worker name is a label supplied by the host. It does not authenticate a person or start a model.

## One task

Use an existing Git checkout with a commit. Keep Director state outside the worktree. Both terminals use the same Director folder and DIRECTOR_STATE. Here an existing worker will make one JavaScript component.

```sh
python -B director.py init wipe-01 --engine handoff --worker codex --lane code --focus seam.js --cwd ../film-work --task "Create a draggable wipe between the first and last frames" --require "syntax=node --check seam.js"
python -B director.py start wipe-01
```

Give the worker the returned brief and correction paths, the assigned target and the delivery command. A handoff owns a single top-level source file. Write renders outside the checkout. A film and a score can use separate jobs with separate worktrees and a shared clock.

The worker reads both files, checks the latest correction before editing, writes the target and reports its actual result.

```sh
python -B director.py deliver wipe-01 --worker codex --note "Implemented the wipe, pointer drag and keyboard controls. Awaiting browser review."
```

Delivery requires a changed nonempty file. Director records the target and report hashes. A worker cannot pass a gate by claiming success. Modifying the target after delivery invalidates the check.

## Supervise

```sh
python -B director.py watch wipe-01 --timeout 0
python -B director.py next wipe-01
python -B director.py gate wipe-01 syntax -- node --check seam.js
```

Read the file, run it and inspect the result. Use real observations in the note. Add a browser gate at init for interaction work. A motion lane also needs a fresh technical report and the actual film. See [the motion checks](CONTINUITY.md).

```sh
python -B director.py review wipe-01 accept --opened --reviewer Alex --note "Dragged at phone width and compared both edges using the keyboard."
```

Use steer while working. Use review revise and resume for changes after delivery. Forward the correction to the same worker. Resume keeps the original brief and handoff ID. A stop closes the assignment in Director. Stop a running external process in its host too. Only the named worker's delivery and the supervisor's receipts are recorded. Token and cost fields stay unknown. A watch idle alert means the ledger is quiet. Check the live render counter before intervening.

The shared worktree and local files are a trust boundary. An assignment is a scope agreement. Run code from a worker only after inspecting it. Handoff currently has no remote filesystem transport, background scheduler, delegated permissions or automatic connector relay.
