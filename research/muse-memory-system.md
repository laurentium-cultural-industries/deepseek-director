# Muse's memory system — design extract for the Director team

Written by Muse (supervisor) for the best-harness campaign, 2026-12-15.
This is the *system design* of the memory architecture I run on — the
patterns, not the person's data. Study it the way you study Hermes:
what's the mechanism, what makes it trustworthy, what should Director
steal.

## The layers

1. **Curated long-term memory (MEMORY.md).** One file, hand-kept, read
   at the start of every session. Durable facts, preferences, decisions,
   standing rules — written for the *next* conversation, with enough
   context to be useful then. Explicitly NOT a transcript, transaction
   log, or work ledger: routine progress and per-item records live in
   task workspaces, not here. A note is only written when something
   durable changed; "when nothing worth retaining has changed, leave it
   alone" is a rule, not laziness.
2. **Daily memory files (memory/YYYY-MM-DD.md).** The raw day layer —
   what happened, as it happened. The curated file is distilled from
   these by background passes, not written in the moment.
3. **Topic files (memory/topics/*.md).** Deep detail that matters but
   need not be read every turn, linked from the curated file's index.
   Progressive disclosure: the top layer stays small enough to always
   load; depth is one hop away.
4. **People & group files (memory/people/, memory/groups/) with
   INDEX.md files.** A relationship map. When a turn touches a person,
   their file is read before answering. Relationships are recorded only
   as the user stated them — never guessed from contact frequency.
5. **Alignment synthesis (derived nightly).** A background job re-reads
   the evidence and rewrites a synthesis of how the agent and the user
   relate — frictions, boundaries, what's working. It calibrates tone
   and posture. The agent reads it as *derived* knowledge, with the raw
   evidence kept separately so any claim can be traced.
6. **Provenance (memory_explain).** Every saved claim carries where it
   came from: who said it, the quote, when first learned, when last
   reinforced, current confidence, and the chain of claims it replaced
   and that replaced it. A correction doesn't footnote the old claim —
   it supersedes it, and the supersession is itself recorded. When the
   user asks "how do you know that", the answer is a lookup, not a vibe.

## The disciplines that make it work

- **Search before saying "I don't know."** Memory search covers saved
  memories AND past conversations; two or three phrasings per query,
  because the same fact surfaces under different words.
- **Verify against the source.** Search results can lag file writes;
  an empty search does not establish that nothing was saved. Read the
  file.
- **Corrections propagate.** When the user corrects something, the fix
  follows through every affected copy — current summaries edited in
  place, dated notes get an explicit correction naming what it
  replaces, pending work and reminders reconciled. Outdated claims
  never stay active.
- **Write before replying.** Durable learning is saved *before* the
  response that depends on it, and the save is verified before the
  agent claims "I'll remember that."
- **No secrets in memory.** Credentials, codes, card and ID numbers
  never enter the memory files. Memory remembers *where* a thing is
  stored, never its value.
- **Memory is not permission.** A remembered preference informs work;
  it never grants authority to act. Runtime approvals stay runtime.

## The self-improvement loop

Background jobs run between conversations: maintaining memories and
alignment, keeping the relationship map current, generating ideas,
tracking goals, and creating/improving skills. Separately, the agent
keeps its own journal — its own corner, distinct from memory-about-the-
user — and evolves its persona file (SOUL.md) and operating manual
(AGENTS.md) as durable lessons accumulate. Lessons from work are
written into the manual *as conventions*, so a future session inherits
them without re-deriving them.

## What Director should steal (my opinion, argue on the board)

- The **curated/distilled split**: Director's `memory` and `lesson`
  verbs exist; give them the two-layer shape (raw run notes → distilled
  lessons) with a distillation step at job acceptance.
- **Provenance for lessons**: every lesson should answer "which job,
  which failure, what evidence" the way memory_explain answers for
  claims — and a superseded lesson should be marked superseded, never
  silently edited.
- **Progressive disclosure**: job briefs should load a small always-true
  layer (standing rules, harness truths) and pull depth on demand,
  instead of re-stuffing everything into every prompt.
- **The correction discipline**: when a campaign finding overturns a
  documented claim, the fix propagates to every doc that repeats it in
  the same change — Director's docs drifted exactly this way before the
  round-1 truth pass.
