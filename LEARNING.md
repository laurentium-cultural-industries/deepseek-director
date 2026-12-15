# Director learning

Director records what failed, what fixed it and where a rule should stop. The reviewer decides which lessons to try. Recall reads only approved lessons for the requested lane. The files live under `DIRECTOR_STATE/.learning/<id>/`. With no override this is `.state/.learning/<id>/` beside the scripts. This module never edits the live dsh profile, AGENTS.md or a running session.

## What the next job sees

Once at preparation, Director selects at most two approved rule-and-exception pairs for the same lane, with a 1,024-byte limit on the whole supplement including identifiers. A whole pair either fits or stays on disk. The matcher removes generic terms, ranks direct rule matches and suppresses close duplicates and simple opposite instructions. It can miss synonyms. No match means no automatic context. The same policy applies to new CLI and editor-prepared jobs. Raw reviews, traces and historical conversations stay out of the supplement.

Run `python -B director.py memory JOB` to see the exact frozen pairs, byte count and total brief size. To opt out, use `--no-memory` at init. A rollback affects new jobs. Reopening an existing job preserves the original brief. Use a new revision when a prepared draft needs fresh retrieval. Keep unrelated or private projects in separate DIRECTOR_STATE directories.

This is local retrieval. The model weights stay unchanged. Director does not automatically write guessed lessons from a conversation. A supervisor supplies a short rule and exception from a reviewed repair. The trial below supplies the evidence for promotion.

## Run one experiment

Work in the same Director state throughout. Replace uppercase arguments with actual values. Use two ordinary jobs. The commands below assume Git and a code lane.

1. After recording a revision, a repair, gate evidence and acceptance of SOURCE, write the candidate. Keep the rule and exception under 280 characters each.

```sh
python -B director.py lesson SOURCE --cause "Remount during reorder" --fix "Keep stable item keys" --rule "Retain keyboard focus when the selector order changes" --counterexample "When the selected item is removed, move focus to the next available item"
python -B learn.py stage PATH_TO_CANDIDATE_JSON
```

2. Read the staged SKILL.md and trial.md. The stage command returns an ID and both paths. Choose a different real task before seeing its outcome. Include the trial in the next brief. Use the actual test suite and gate plan for that project. This minimal illustration uses a diff check.

```sh
python -B director.py init HOLDOUT --engine native --lane code --task "Preserve keyboard focus while reordering and deleting saved views" --cwd WORKTREE --context PATH_TO_TRIAL_MD --require "diff=git diff --check"
```

3. Use Director to start, monitor, run the declared gates and inspect the held-out artifact. Check both a reorder and a deletion. Record the actual outcome. The holdout must be a later same-lane job in another session with the trial in its brief, one acceptance on first review and intact evidence. Either engine can supply either job. Attached supplements cannot establish which brief was launched. A failed trial stays unapproved.

4. Approve only after observing the exception. Replace the note with what actually happened. Query the new record, then roll back if it causes a regression.

```sh
python -B learn.py approve ID --holdout HOLDOUT --reviewer Grok --checked-exception --note "Observed both reorder and deletion paths"
python -B learn.py recall code "selector keyboard focus"
python -B learn.py rollback ID --reviewer Grok --note "Describe the regression and cite the affected job"
```

Approval and rollback append separate numbered records. Rollback immediately excludes the rule from future recall and preserves the receipts. Reapproval requires a different holdout. A changed manifest or skill file suppresses recall. Keep the learning vault separate from globally scanned skill directories. A staged skill file alone is not approval.

## Integration and limits

For manual catalogue inspection only, use `learn.recall(query, lane, limit=3)`. The bounded brief path uses `brief_memory.freeze` and `relevance.select` instead. Returned rows expose `id`, `lane`, `rule`, `counterexample`, `source`, `holdout` and `skill`. Maximum five. Include both rule and exception. Current task constraints take precedence. Preserve the original brief across steers and resumes. An unmatched query returns an empty list. The local lexical matcher does not translate or infer synonyms.

Promotion checks historical review, brief, gate and proof report hashes. It does not rerun an old checkout. Reviewer attestations are local records, not cryptographic identities. A successful holdout is an admission threshold, not an estimate of uplift. Compare later rejection rates, cost and quality in comparable jobs. To test offline, run `python -B -m unittest -v test_learn`. The suite uses a temporary Git repository, real Director review and gate functions, and synthetic dsh events.

## Source record

- [Nous Research, Hermes Agent ranking code](https://github.com/NousResearch/hermes-agent/blob/db2ebb47bf76cb6978d3e021c7d4fadce6a1bcf0/tools/tool_search_catalog.py#L118-L208) and [license](https://github.com/NousResearch/hermes-agent/blob/db2ebb47bf76cb6978d3e021c7d4fadce6a1bcf0/LICENSE), accessed 2026-12-15. `hermes_rank.py` contains the actual CatalogEntry, BM25 and retrieval functions, with the MIT and third-party notices. Director supplies Unicode tokenization, filters query words absent from the lane, and breaks ties by newest approval. No external package or service is needed.
- [Hermes memory](https://hermesagent.com/docs/user-guide/features/memory), [skills](https://hermesagent.com/docs/user-guide/features/skills) and [curator](https://hermesagent.com/docs/user-guide/features/curator), accessed 2026-12-15. Director adapts a fixed session snapshot, short references with on-demand detail and reversible changes.
- [Vercel, persistent memory for eve agents](https://vercel.com/changelog/persistent-memory-for-eve-agents), 2026-09-09. Director uses the idea of scoped retrieval, with the lane as its scope and explicit promotion as the write path. Lesson retrieval is local and runs independently of the Eve servers.

## Review integrity in 3.2

After a revision rerun every declared check. A retry alone cannot teach a rule. New rejections record the Focus target hash, film hashes when --film is supplied, or the Git worktree fingerprint. The subsequent approval must show a change before the repair can become a lesson. When submitting a film revision include the rejected movie even if technical checks failed. A Focus job uses its assigned source file. Legacy rejections with no recorded baseline cannot seed a lesson.

Recall checks the accepted trial review digest and its current gate receipts. New approvals also bind the trial's event and result file sizes and modification times. Reopening that trial or superseding its evidence suppresses recall for new jobs. These local checks detect ordinary drift. They do not authenticate the worker or guarantee resistance to deliberate file tampering. Existing briefs stay frozen. Handoff jobs share the same review and lesson rules.
