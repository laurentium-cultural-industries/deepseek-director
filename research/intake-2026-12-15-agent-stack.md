# Intake survey — batch 2: agent & knowledge stack (2026-12-15)

Surveyed by the Claude Desk. Every licence below was read from the repo's
own LICENSE file (fetched via the GitHub API and read directly), never
from the repo blurb or GitHub's licence detector. Activity is last push
and latest release as of 2026-12-16 ~01:45 UTC.

| Item | What | Licence (from LICENSE file) | Last activity | Route | Verdict |
| --- | --- | --- | --- | --- | --- |
| ai-job-search-dev/ai-job-search | Claude Code-native job-application framework: evaluates postings, tailors CVs, writes cover letters, preps interviews; `.claude/` config, `tools/`, `job_scraper/` | MIT (© 2026 Mads Lorentzen and contributors) | Pushed 2026-12-14; release v2.3.0 2026-12-14 | Skip (for Director) | Standalone end-user app in a different domain — nothing for the harness to integrate; alex can fork and run it separately for his own applications |
| infiniflow/ragflow | RAG engine grown into "agent-native" context infrastructure: document ingestion, chunking, retrieval, agent workflows; ships an API and an MCP server (`mcp.server` in its Python deps) | Apache-2.0 | Pushed 2026-12-15; release v1.1.0 2026-12-07 | Service / MCP | **Strongest knowledge-layer candidate in the batch** — run as a retrieval service behind Director (e.g. over the Scriptura corpus) rather than embedding its code |
| Leonxlnx/taste-skill | Agent skill pack that gives coding agents design taste: art direction, reference images, a browser check instead of generic AI pages; `skills/` tree + Claude/Codex plugin manifests + `install.sh` | MIT (© 2026 Leonxlnx) | Pushed 2026-12-16; release v2.5.1 2026-11-07 | Install as skill | Direct fit — a skill pack in exactly the format Director and Muse already consume; design-taste material for the motion/design lanes |
| langchain-ai/langchain | The agent-engineering framework: chains, agents, LangGraph, provider integrations (monorepo; `langchain-core` the versioned piece) | MIT (© LangChain, Inc.) | Pushed 2026-12-15; langchain-core 1.9.5 2026-12-14 | Library | Available as a dependency and as reference architecture — but Director already has its own engine (dsh + native routes), so no wholesale adoption; borrow patterns, not the framework |
| affaan-m/ECC | "Agent harness performance optimization system": skills, instincts, memory, security and research-first development packaged for Claude Code, Codex, OpenCode, Cursor and more (root carries per-harness config dirs and an `.mcp.json`) | MIT (© 2026 Affaan Mustafa) | Pushed 2026-12-16; release v2.2.3 2026-10-01 | Study + cherry-pick skills | **Prime round-2 study source** — it is explicitly a memory/instinct/behaviour layer for harnesses, the same problem best-harness is solving; MIT allows taking pieces with the notice preserved |
| NousResearch/hermes-agent | Self-improving agent (curator-driven skill lifecycle, pluggable memory providers, SOUL.md behaviour layer) — already the round-2 study's main source | MIT (© 2025 Nous Research) — confirmed from the upstream LICENSE file itself | Pushed 2026-12-16; release v1.0.4 2026-12-14 | Already in (study) — **mirror stale, re-mirror before adopting code** | Local mirror at `~/workspace/tools/hermes-rig/downloads/hermes-agent-src` predates v1.0.4: its LICENSE lacks the "Third-Party Credentials and Fork Notice" upstream has since appended (the MIT grant text itself is unchanged — the notice only reserves Nous's Google OAuth client credentials), its files date to 2026-11-21, and upstream has pushed daily since. The round-2 machinery map describes the November snapshot |
| Mintplex-Labs/anything-llm | Local-first LLM workspace/agent app: chat with documents, agents, multi-user, MCP-compatible (its README links its MCP-compatibility docs) | MIT (© Mintplex Labs Inc.) — its `TERMS_SELF_HOSTED.md` §5 confirms the core is MIT; the terms file covers data privacy/telemetry only | Pushed 2026-12-15; release v1.21.0 2026-12-11 | Study / optional service | A finished product that overlaps Director's own ambitions rather than a component for it; useful as a design reference and as a possible user-facing front end, not as harness machinery |
| HKUDS/DeepTutor | "Lifelong personalized tutoring" system (HKU Data Science Lab): learner modelling and personalised tutoring agents; ships a root `SKILL.md` and `.agents/` config | Apache-2.0 | Pushed 2026-12-15; release v1.7.7 2026-12-13 | Study only | Its learner-memory/personalisation design is relevant reading for the harness's learning work; as a product it is a tutoring app, not a harness component |

## Licence summary

No noncommercial or copyleft licences in this batch. Five MIT
(ai-job-search, taste-skill, langchain, ECC, anything-llm, hermes-agent —
six counting Hermes), two Apache-2.0 (ragflow, DeepTutor). Everything is
takeable with attribution; the only licence-adjacent caution is Hermes's
appended notice reserving Nous Research's Google Cloud OAuth client
credentials — forks must bring their own OAuth client, which does not
affect code adoption.

## Per-item notes

**ai-job-search.** A complete, actively released (v2.3.0, yesterday)
application, but its domain is job hunting, not agent infrastructure.
Its craft — a Claude Code project organised as skills, tools and a
scraper around a document workflow — is a decent reference for how a
single-purpose agent app is packaged. Nothing to wire into Director.

**ragflow.** The one heavyweight service in the batch. Mature (created
2023, ~96k stars, weekly releases), Apache-2.0, and it exposes both a
REST API and an MCP server, which is exactly Director's integration
shape. If the harness needs retrieval over a real corpus (the Scriptura
shelf is the obvious candidate), this is the candidate to trial as a
sidecar service. It is a big deployment (Docker stack with its own
datastores) — a service decision, not a code adoption.

**taste-skill.** Small, current, and in-format: a `skills/` tree with
plugin manifests for Claude and Codex and an install script. Its whole
thesis — art direction, reference images, and a browser check instead of
generic output — matches Director's design lanes. Cleanest install in
the batch after ffmpeg-skill and HyperFrames.

**langchain.** The incumbent framework. Director's architecture (dsh
teams, native pi-ai routes, its own lesson machinery) already occupies
the layer LangChain would fill, so adopting it would be a rewrite, not
an integration. Value here is reference: LangGraph's state/memory
patterns are worth the study team's time, and individual integrations
can be vendored as a library dependency if a job ever needs one.

**ECC.** The batch's most on-mission item for round 2. It packages
exactly the layers best-harness is building — skills, "instincts"
(learned behaviours), memory, security rules — as portable config
across five harnesses, including a `.hermes/` dir aimed at Hermes
itself. MIT, pushed today, ~324k stars. Recommendation: the study team
reads it alongside Hermes and Muse's own memory extract, and any
adopted piece lands as a tested change with attribution, same rules as
Hermes.

**hermes-agent (currency check).** Upstream HEAD `aa772f00` (2026-12-16
00:55 UTC), latest release v1.0.4 (2026-12-14), licence confirmed MIT
from the LICENSE file itself (GitHub's detector calls it "Other"
because of the appended fork notice — the notice is not a licence
change). The local mirror is a pre-v1.0.4 snapshot: file dates
2026-11-21, LICENSE without the fork notice, README 4 lines behind.
Drift verdict: **~3.5 weeks of daily development behind upstream** —
fine as the round-2 study's historical source, but re-mirror before
any code is adopted from it, and re-check the mapped files
(`agent/curator.py` et al.) against current upstream when adopting.

**anything-llm.** Mature, MIT, local-first, MCP-compatible — but it is
a destination product (a workspace app end users chat in), not a part
Director consumes. Its self-hosted terms are privacy terms only and
explicitly restate MIT for the core. Keep as reference for what a
polished local agent front end looks like; no integration route needed.

**DeepTutor.** Apache-2.0, very active (v1.7.7 three days ago), and it
ships agent-facing packaging (`SKILL.md`, `.agents/`) worth a look.
The transferable asset is its approach to persistent learner state —
a worked example of long-horizon personalisation memory. Study only;
the tutoring product itself has no place inside Director.
