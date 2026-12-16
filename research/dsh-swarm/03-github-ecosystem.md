# 03 — GitHub Ecosystem: deepseek-ai/deepseek-harness (dsh)

**Leg:** ECOSYSTEM (worker leg 3), dsh research swarm for the "ultimate design harness" inside Director.
**Method:** `gh` CLI against the GitHub API + `browser.search` / `browser.open` for pages the API cannot reach, plus a read-only text cross-check against the local upstream clone at `~/workspace/tools/deepseek-harness-src` (HEAD `5cbf6b8d61`, 2026-12-14, the 0.3.0-rc.2 release-sync merge — the version Director pins). Nothing in the clone was executed, built, installed, or `git`-queried; text files only.
**Checked:** 2026-12-15/16 (API `updated_at` at check time: 2026-12-16T01:38:16Z).
**Canonical repo:** https://github.com/deepseek-ai/deepseek-harness

> Headline: dsh is a **closed-core / open-ecosystem** project — a quarter-million-star monorepo that accepts **no public issues and no external PRs at all**, funnels all feedback into 15.5k Discussions, and pushes all third-party energy into plugins and forks. The ecosystem responded exactly as designed: downstream work is almost entirely *shells, ports, and plugin directories*, not core forks.

---

## 1. Repo vitals

All values from `gh api repos/deepseek-ai/deepseek-harness`. Source: https://github.com/deepseek-ai/deepseek-harness

| Field | Value |
|---|---|
| Description | "DeepSeek Harness: Everything is a Plugin." |
| Created | 2026-08-13T11:56:32Z |
| Last push | 2026-12-14T08:37:38Z (0.3.0-rc.2 release sync) |
| Stars | **295,611** (GraphQL recount minutes later: 295,612) |
| Forks | **37,189** (network count; GraphQL fork total 36,975 — GitHub's own counters differ slightly) |
| Subscribers | **1,202** |
| Open issues | **0 — by design** (`has_issues: false`, §4) |
| Discussions | Enabled; **15,513 total** (GraphQL `discussions.totalCount`) |
| Default branch | `master` |
| Licence | MIT (LICENSE in tree confirms) |
| Primary language | TypeScript — 93,578,177 bytes of ~99M total; also CSS 1.3M, Swift 1.08M, Python 971k, JavaScript 701k, C# 595k, C++ 535k, PowerShell 280k (languages API) |
| Repo size | 493,322 KB (~482 MB) |
| Topics | `ai-agents`, `cordis`, `dsh`, `dsh-plugin` |
| Archived / disabled | No / No |
| Community profile | 62% — README, CONTRIBUTING, licence, PR template present; no code of conduct (community profile API) |

Growth context (secondary, for scale): ~176,220 stars / 19,110 forks eight days after launch (2026-08-21, Sean Kim launch-week post); 210,610 / 24,639 on 2026-09-03 (DSH Field Guide); 286,917 / 35,777 on 2026-11-25 (Termdex). Roughly **+85k stars in ~3.5 months** — slower than the launch spike, not stopped. Full secondary URLs in §9.

Contributors (API): `tianyicui` 6,988 · `LegGasai` 4,171 · `imccyu` 2,924 · `CreatixChu` 2,446 · `turtle1999` 2,281 · `kermanx` 1,496 · `Chinesezjc` 1,407 · `Dudu-0223` 1,174 · `ZiyaZhang` 688 · `pku-xht` 659. Counts this large in four months confirm the public repo is a **sync target of a much larger internal history** (§7). A secondary snapshot put total commits at 23,934 as of 2026-12-15 (Info-Agent-IA profile).

---

## 2. Releases and cadence

Source: https://github.com/deepseek-ai/deepseek-harness/releases

- **48 GitHub releases, 49 tags** (release-list Link header: last page = 48; tags API: 49). **Every release is `prerelease: true`. There has never been a stable release.**
- Latest: **`dsh-v0.3.0-rc.2`, 2026-12-14T08:36:36Z** — https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.3.0-rc.2

| Tag | Published |
|---|---|
| dsh-v0.3.0-rc.2 | 2026-12-14 |
| dsh-v0.3.0-rc.1 | 2026-12-12 |
| dsh-v0.3.0-alpha.1 | 2026-12-11 |
| dsh-v0.2.3-alpha.4 | 2026-12-05 |
| dsh-v0.2.3-alpha.3 | 2026-11-28 |
| dsh-v0.2.3-alpha.2 / alpha.1 | 2026-11-22 |
| dsh-v0.2.2-rc.5 → rc.1 | 2026-11-18 → 2026-11-04 |
| dsh-v0.2.1-rc.5 → alpha.1 | 2026-10-30 → 2026-10-16 |
| dsh-v0.1.0-rc.7 / rc.8 | 2026-08-17 / 2026-08-19 |

Pattern: **version trains, not versions** — each minor line ships as a burst of alpha/rc tags, one every 2–7 days at peak, ~12/month over four months. Numbering is irregular (0.2.3 never got an rc; 0.3.0 went alpha.1 → rc.1 in a day), so tags are **not a semver promise**; the README warns in capitals that there will be compatibility-breaking changes (quoted in DSH Field Guide, §9). A secondary claim that "the project publishes no numbered releases" (Info-Agent-IA) is **wrong as of this check** — the API returns 48. Aggregators go stale; the API is authoritative.

### rc.2 release body (read in full)

https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.3.0-rc.2 — New: Computer Use enableable from Built-in plugin configuration in the Plugins page. Fixes: sign the npm-distributed Computer Use helper; fix startup failures from deprecated `agents` config in legacy profiles; fix unexpected section-expansion in the session panel. Chore: official `cua-mcp` profile template (`dsh --profile cua-mcp`). That is the whole public note; in-tree upgrade guides document materially more (§7) — **release notes understate breaking change**.

---

## 3. Forks

37,189 forks; new ones were created minutes before this check (newest-fork sample: five on 2026-12-16, 01:25–01:49 UTC). Most are untouched mirrors. Below: forks API sorted by stars (source list: https://github.com/deepseek-ai/deepseek-harness/forks ); READMEs of the starred changers were read in full via the API. Forks are named in `owner/repo` form (resolve under github.com).

| Fork (owner/repo) | ★ / forks | Last push | What it changes (README/description) |
|---|---|---|---|
| flaqai/open-deepseek-harness-desktop | 266 / 7 | 2026-12-15 | Community desktop edition: robust plugin management, process orchestration, dynamic tool discovery, removable pre-installed plugins. Own release train (`odsh-v0.2.3-alpha.4`), READMEs in 8 languages, SHA256SUMS on releases. Most productised fork. |
| salathleizhang/deepseek-harness-desktop | 188 / 8 | 2026-11-16 | Thin Electron shell: spawns `dsh web` supervised, hosts official Web GUI **unchanged**, owns shutdown/crash-restart. "No UI is reimplemented." macOS signed/notarised; Windows unsigned. Stale since mid-Nov. |
| Ajwyunsx/deepseek-harness-mobile | 182 / 16 | 2026-11-20 | Android port: proot + Ubuntu 22.04 container running Node + `@deepseek-ai/dsh web`, WebView with mobile CSS/touch, container SSH, background keep-alive. Changes isolated in `dsh-mobile/`; upstream untouched. APK via Releases. |
| shiguredo/deepseek-harness | 154 / 16 | 2026-12-14 | README is upstream verbatim — a kept-current mirror; value is currency, not changes. |
| Foreverlearners-cpu/deepseek-harness-multi-user | 141 / 21 | 2026-08-27 | Most ambitious re-architecture: multi-user platform — Kafka typed events, MySQL, Redis invalidation, Elasticsearch projections, CDC ("foundation complete"); identity/auth "in progress"; authorisation/admin UI "planned". **No push since 2026-08-27 — stalled.** |
| Sakana-yuyu/deepseek-harness-desktop | 57 / 2 | 2026-09-29 | Desktop client rebuilt in Rust ("smaller, more convenient"); Mac/Win/Linux claimed complete. |
| LunFengChen/deepseek-harness (`xfdsh`) | 44 / 10 | 2026-12-13 | True **hard fork** ("魔改版 — fixes many bugs, adds many practical features"). Tracks upstream 0.3.0-rc.1; republishes under own npm scopes (`@x1a0f3n9/dsh-*`), CLI renamed `xfdsh`, Web UI port 3080 → 7777, dual publishing lines. A renamed downstream is carryable — at the cost of re-branding every package. |
| cipherTing/deepseek-harness-desktop-pure | 34 / 1 | 2026-10-30 | Tauri desktop build under an "absolute purity" (minimal-additions) principle. |
| coldmountein/deepseek-harness-intel | 28 / 2 | 2026-12-15 | Intel-Mac packaging only; README upstream verbatim. Ships the x64 macOS installer upstream's preview lacks (Termdex likewise notes no Intel Mac build upstream). |
| Akunimal/free-code-deepseek-harness | 23 / 1 | 2026-12-08 | "Portable cross-platform GUI fork… for almost-free OpenCode vibecoding" — cost-optimised repackaging. |
| nyaoyingkeji/deepseek-harness | 18 / 0 | 2026-12-14 | Deepin Linux desktop adaptation, tracking master closely (pushed ~1 min after upstream's rc.2 push). |
| G36maid/deepseek-harness | 14 / 0 | 2026-08-17 | zh-TW localisation fork. FlyPB/deepseek-harness-BR (12★) is the pt-BR equivalent. Localisation-by-fork recurs. |
| ZhouJoer/seclab-dsh | 7 / 0 | 2026-12-15 | Vertical fork: security-research workbench (RE, Web/Android/IoT), traceable evidence, specialist agents, analyst-approved validation. README: "DSH and Cordis supply the agent runtime and plugin framework; this project focuses on security investigation, evidence management and the analyst experience." Clearest dsh-as-platform domain product. |
| ljnljn2005/SeeUForensicsAgentPlus | 10 / 3 | 2026-12-11 | Forensics-agent vertical (shell + plugin code). |

**Fork patterns:**

1. **Shells are the #1 category** (desktop ×4 in the top 10, mobile, Intel-Mac, Deepin, Ubuntu packaging — Lain-Ego0/dsh-desktop-ubuntu, 8★). Upstream shipped Web-first; the biggest unmet need was a native-feeling app per platform.
2. **Nobody forks the agent loop.** No starred fork advertises a different loop, memory model, or Cordis kernel. Changes live at packaging, platform, i18n, plugin-bundling — exactly the layers the plugin architecture leaves open.
3. **Hard forks pay a renaming tax** (xfdsh re-scoped everything; multi-user stalled). Core forking is possible but expensive and, so far, unsustained.
4. **Velocity ≠ maintenance:** two of the top six have been silent 1–3.5 months while upstream shipped ~20 more tags.

---

## 4. Issues and PRs: there are none — and that is the story

- Repo flags: `has_issues: false`, `has_discussions: true`, `has_wiki: false`, `has_projects: false`.
- Search API: `type:pr` → **total_count 0**; `type:issue` → **total_count 0**. There is no public issue or PR to read; "read the open issues/PRs" resolves to *the tracker is switched off*.
- CONTRIBUTING.md (read in full, identical via API and in tree) — https://github.com/deepseek-ai/deepseek-harness/blob/master/CONTRIBUTING.md :

  > "DeepSeek Harness is still at an early stage and under active development. **We are sorry that we cannot accept external pull requests at the moment.** … Identify and report issues or bugs in GitHub Discussions… Create a plugin… Associate your GitHub project with the `dsh-plugin` topic… You may consider this repository an idea, an official showcase, and a source of inspiration, but not a mandate from us."

- Secondary write-ups converge: launch-week post — Issues disabled, reports routed to Discussions/Discord, "no public, searchable, triageable defect history"; Termdex — "an open repository that does not take pull requests," contributors pointed to `dsh-plugin` plugins (§9).

**Tree nuance (important):** the shipped repo contains a full *internal* GitHub workflow the public settings hide — `.github/ISSUE_TEMPLATE/{bug,feature,task}.md`, `.github/issue-management/` (lifecycle/policy automation + tests), `.github/stale-pull-requests/`, `.github/review-ownership/` (weighted-approval machine), PR template, ~40 workflows (`pr-check-*`, `issue-lifecycle.yml`). Root AGENTS.md carries detailed PR rules (label taxonomy, PR-description and pre-push skills). **Conclusion: maintainers run a normal, heavily-tooled issue/PR process somewhere internal and publish code as periodic syncs; the public repo is a read-only window.** No defect history, no roadmap-via-issues, no merge signal beyond release tags.

---

## 5. Discussions: where the issues actually live

Source: https://github.com/deepseek-ai/deepseek-harness/discussions

- **15,513 discussions**; numbering reached #15785 by 2026-12-16T01:11Z. The 30 newest at check time were all created within the previous ~11 hours — hundreds of threads/day.
- Categories (GraphQL): Announcements, General, Ideas, Polls, Q&A, "Show Your Plugins!"
- Early snapshot (60 threads, 2026-09-03, secondary — DSH Field Guide): General 23, Show Your Plugins! 14, Ideas 13, Q&A 9, Polls 1; most-commented: `dsh-vault` encrypted-credentials plugin (222 comments, Ideas); second: source-build bug "`--expose-internals` is required for HMR service" (37 comments, Q&A).

### 5.1 Newest 30 threads (read directly, 2026-12-15/16)

Roughly ~17 bug reports, ~9 ideas/proposals, ~3 showcases, ~1 process thread.

**(a) Windows desktop + sandbox + Computer Use — biggest pain cluster.**
- Desktop host crash in long sessions, Crashpad "not connected", exit `0xFFFF7003`, no minidump, on 0.2.2-rc.5 and 0.3.0-rc.2: https://github.com/deepseek-ai/deepseek-harness/discussions/15784 (body read in full: Electron host dies mid-session; no crash dump anywhere.)
- `workspace-write` sandbox denies **all** writes when the workspace path crosses a junction/volume mount point — reproduced with the runner alone (no agent/model) on 0.2.2-rc.5, 0.2.3-alpha.4 **and** 0.3.0-rc.2; real path works; bundled ACL-diagnosis skill reports NOT_THIS_CLASS: https://github.com/deepseek-ai/deepseek-harness/discussions/15781
- Sandbox grant fails, `SetNamedSecurityInfoW` Win32 5, despite FullControl/WRITE_DAC/WRITE_OWNER: https://github.com/deepseek-ai/deepseek-harness/discussions/15778
- Low-integrity label from workspace-write **leaks to user executables** in the workspace and breaks them: https://github.com/deepseek-ai/deepseek-harness/discussions/15758
- CUA Windows: `getScreenshot()` always throws `WINDOW_CHANGED` (discussion 15759); `getScreenshot()` **terminates Desktop 0.3.0-rc.2** capturing dsh's own window (15775); modal WinForms dialogs missing from `getWindows()` (15776); creating any workspace makes **all** Desktop API requests fail until restart (15756). (All under the discussions URL above.)

**(b) Context / system-prompt bloat in 0.3.**
- On 0.3.0-rc.2, system messages grow ~25–35k tokens **per turn**; a ~3-hour session re-sent the `tools:sdk` section **43 times** (84–110 KB each); ~350k of ~700k context was system messages. Reporter root-caused it to per-step tool-set re-rendering + admission re-sending the whole section on any change, with ~25 conditionally-registered tools flapping in/out: https://github.com/deepseek-ai/deepseek-harness/discussions/15785 (body read in full; includes a concrete throttling fix proposal.)

**(c) Plugin-system hazards.**
- `plugin_manager install_bundle` hangs forever after pnpm succeeds: no timeout; `session/cancel` waits for the running tool to settle, so the **main session is permanently `running`** until the process is killed; both plugins had actually installed: https://github.com/deepseek-ai/deepseek-harness/discussions/15764 (body read in full.)
- Duplicate YAML key in a profile `cordis.patch.yml` → Desktop **fatal on startup**, failed sessions bricked (posted twice, 15768/15769): discussion 15769 under the discussions URL above.
- Raw tool registration unvalidated: one plugin's malformed `parameters` schema makes **every native chat in the profile fail** at the provider, even in unrelated workspaces; PTC mode masks it: https://github.com/deepseek-ai/deepseek-harness/discussions/15772 (body read in full, minimal repro included.)

**(d) Subagent/team semantics.**
- `send_message` to a finished subagent should offer resume or return `AGENT_TERMINATED` (with patch): discussion 15766.
- A subagent's progress `send_message` causes its *different* final report to be silently dropped by `omitClosingText`: discussion 15765.
- Proposal (patch + 7 integration-test groups): hard read-only / write-path allowlists for subagents: discussion 15767.
- Idea: per-provider concurrency limits + capacity-aware load balancing for subagents: discussion 15780.

**(e) Smaller but telling:** retry defaults omit `MALFORMED_RESPONSE`/`STREAM_CLOSED` declared retry-eligible (15771); permission-preset flips before first message queue one notice *per click* (15773); Lark adapter wraps bodies in `<p>`, so slash commands are ignored (15760); keyless/local-provider users get the API-key welcome prompt on **every launch** (15762).

**(f) Show Your Plugins! works:** Kivio Desktop — cross-agent dispatch between dsh, Claude Code and Codex in one window (15774); Agent Library — handing half-finished work from other AIs to dsh (15761).

### 5.2 Pain points (synthesis)

1. **Windows is the weak platform** — sandbox ACL/token machinery, junctions, integrity labels, CUA screenshots, Electron/Crashpad stability dominate newest reports; several reproduce across three release lines, surviving the rapid cadence unfixed (reports sit in Discussions at 0–1 comments, no visible triage state).
2. **Install friction:** recurring JS heap OOM under `npx` resolution; ~25-min Windows `npx` installs vs ~20 s via `pnpm` (DSH Field Guide).
3. **No triage surface:** reporters cannot tell known/fixed/intended. Root-cause reports with patches (15781, 15785) sit unread alongside noise — **signal drowns at 15.5k-thread scale.**
4. **Security posture is explicitly "not production":** SAFETY.md (read in full, API + tree) — "It has not undergone a security audit and must not be treated as secure or production-ready… Sandboxing, approval prompts, and permission controls can reduce risk, but they do not guarantee isolation." https://github.com/deepseek-ai/deepseek-harness/blob/master/SAFETY.md — An automated OSV scan (2026-12-14, secondary — StackGrade) counted 8 critical + 63 high runtime-dependency advisories.
5. **Plugin trust is load-it-and-pray:** plugins run with user permissions; the main curated list itself warns listing is not a security review (awesome-dsh-plugin README, via search extract). #15772 shows one bad plugin breaking a whole profile.
6. **Breaking-change treadmill:** every release a prerelease; per-version breaking changes in nearly every train (§7) — downstream shells visibly stall keeping up.

---

## 6. Plugin ecosystem and downstream dependents

Where the downstream energy went — by upstream design (§4).

- **Discovery = one GitHub topic, `dsh-plugin`** (github.com/topics/dsh-plugin). No central registry; the topic *is* the index (DSH Field Guide). Repository search for `topic:dsh-plugin` returned **39,544** at check time — an upper bound polluted by forks/mirrors carrying the topic, not a plugin count.
- **Curated layers** (numbers the directories themselves claim): deepseekharness.io community directory — **5,627 plugins indexed**; DSH Get — **2,400+ plugins**; dsh-suite — **785+**, hourly refresh, daily compatibility CI (AgentRadar guide); awesome-deepseek-harness (from the `dsh-external/hub` catalog + topic) — bundles, deep-research, plan/execute dual-model routing, a plugin hub claiming a static index of "500+ plugins / 300 skills" and one-click upgrade with auto-rollback (Agents.md mirror); Nicholaskin's awesome-dsh-plugin — "well over a thousand community plugins"; dshbase classified all **209 first-weeks "Show and tell" posts** into 10 categories (UI/themes, memory/sessions, tools, workflow, messaging…). In-app stores exist as plugins (`dsh-plugin-workshop`, `dsh-plugins-store` — Workshop-style browser inside the Web UI; AgentRadar).
- **Stock surface:** a stock install mounts **159 plugins** (Settings → Plugins), all optional (deepseekharness.io).
- **Dependents: not cleanly discoverable — itself a finding.** The dependents UI (https://github.com/deepseek-ai/deepseek-harness/network/dependents ) is per-package across hundreds of monorepo packages; for the sampled package it reports **"We haven't found any dependents for this repository yet"** (0 repositories, 1 package). The REST API has no dependents endpoint (404). Its package list reveals the wild pattern: whole families republished under third-party scopes (`@alatastudio/dsh-*`, `@240xu/dsh-zcode-*`) — downstream consumption happens by **republishing under a new scope**, not by depending on `@deepseek-ai/*`. Use topic/directory counts (§6) and the fork table (§3) as the adoption proxy, not the dependency graph.

---

## 7. Cross-check: local clone (0.3.0-rc.2, HEAD 5cbf6b8d61) vs GitHub

Read-only text comparison, clone at `~/workspace/tools/deepseek-harness-src`; its AGENTS.md house rules were read and honoured (no execution, no git).

| Check | Result |
|---|---|
| Root `package.json` version | **`0.3.0-rc.2`** — exactly the latest GitHub release tag (2026-12-14). Director's pin is current upstream. |
| Toolchain pins | Tree: `pnpm@11.28.5`, Node `^24.22.3 \|\| >=26.13.1`. Sept–Nov secondary sources quote pnpm 11.7.0 / Node `^22.19.0 \|\| >=24` — **the Node floor rose to 24 in the 0.2.3 train** (in-tree guide `v0.2.3-alpha.1/node-24-22-3/`). Aggregator install instructions are stale. |
| CHANGELOG | **No `CHANGELOG.md` exists in tree.** History = GitHub release bodies + `docs/upgrade-guide/`. |
| Upgrade guides vs release notes | Guides exist for **every train v0.1.7-rc.2 → v0.3.0-rc.2**, one folder per breaking change. rc.2 has **4**, none mentioned in the GitHub release body: (1) `agent-testing-register` — `ctx.agents.register()` **removed**; migrate to `registerTestAgent` from `@deepseek-ai/dsh-agent-loop-testkit`; (2) `pi-ai-1-10-model-catalog` — pi-ai 1.10 **removes 39 chat model entries**, lowers 6 OpenRouter output limits, drops reasoning levels on 3 models; stored `modelOverrides` for removed IDs are reported/rejected; (3) `pi-image-dimensions` — request images now default-cap each unspecified dimension at **2000 px** (was uncapped; silently downscales long screenshots to custom providers); (4) `cua-native-cleanup` — stale native build output under old `packages/experimental/` CUA paths can make `make clean` abort. **Anyone tracking only GitHub releases misses the breaking changes; the upgrade-guide tree is the real changelog.** |
| CONTRIBUTING / SAFETY | Equivalent in substance to the API versions in §4/§5.2. |
| Internal GitHub machinery | `.github/` in tree corroborates §4's "internal process, public window" conclusion. |
| Postmortems | `docs/postmortem/` ships 4 numbered incident write-ups (ACP default-export drops inject; JS-expression-disabled filesystem tools; Web agent GUI feedback loop; Landlock partial-notice misclassification) — failure analysis lives in docs, not issues. |

---

## 8. Activity summary

- **Core:** extremely active — commit-activity API ~600–1,300 commits/week through autumn, 103 in the most recent (partial, release-week) bucket; 48 prereleases in 123 days.
- **Community:** extremely active, unstructured — 15,513 discussions, forks every few minutes, thousands of topic-tagged plugin repos, competing directories/stores.
- **Downstream products:** thin but real — one productised desktop fork (still releasing), one stalled multi-user re-architecture, one renamed hard fork, two vertical workbenches (security/forensics), long tail of shells and translations.

---

## Steal this

For the ultimate design harness built inside Director:

**Take**

1. **Plugins-not-forks as the extension contract — it demonstrably works.** Upstream refused all external PRs and still got thousands of plugins, multiple in-app stores, and domain workbenches, because the plugin surface (Cordis services/events, profile patch layers) makes contribution *cheaper* than forking. Director's design surface should be a plugin/manifest surface first; a design tool needing a core patch is a design failure. (§4, §6)
2. **The topic trick: zero-infrastructure discovery, then let curators compete.** One GitHub topic seeded the index; four+ independent directories/stores with different curation models (counts, compatibility CI, leaderboards) grew on top. Ship a topic/tag convention + generated static index on day one; do not build a registry server. (§6)
3. **Per-breaking-change upgrade guides as the real changelog.** One folder per change (Change + Migration + Affected), machine-checked in CI (their pre-merge check rejects guides filed under the wrong version). Copy verbatim for Director's patch/profile format. (§7)
4. **Postmortems in-tree, numbered, as a docs tier.** Four public postmortems (sandbox misclassification, GUI feedback loop…) build more trust than a status page. Adopt for the design harness's own failures. (§7)
5. **Fork patterns = free market research:** loudest unmet needs were (a) real desktop shell per platform, (b) mobile/remote access, (c) Intel/legacy builds, (d) localisation. If the design harness ships Web-first, budget shells immediately or the community forks unevenly to get them. (§3)
6. **Showcase as a category, not an afterthought.** "Show Your Plugins!" + in-UI stores turned users into marketing (209 showcase posts in the first weeks). Give design-harness extensions a first-class in-product showcase. (§5.1f, §6)

**Avoid**

7. **Do NOT copy the closed tracker.** Issues-off + no external PRs bought focus at the price of: no searchable defect history, patch-bearing root-cause reports unread at 0 comments, the same Windows sandbox bugs re-reported across three release lines, and a fork whose whole pitch is "fixes many bugs" upstream can't accept. Director is itself a fork/modification — keep a real triaged tracker and a contrib path, or inherit this failure mode. (§4, §5)
8. **Do NOT let release notes understate breaking change.** rc.2's notes omit a removed public API, 39 deleted model entries, and a silent image-downscale default. Pinning upstream (Director does: 0.3.0-rc.2) requires diffing the upgrade-guide tree, not the releases page — build that diff into Director's upstream-sync checklist. (§2, §7)
9. **Validate at registration, always.** A malformed tool schema breaking every chat in a profile (#15772), a duplicate YAML key bricking startup (#15769), and a hanging plugin install wedging the main session because cancel waits on the tool (#15764) are one lesson ×3: **schema-validate every plugin artefact at load, timeout every tool call, and never let cancel depend on the thing being cancelled.** Non-negotiable for a harness loading community design plugins. (§5.1c)
10. **Beware dynamic tool-set churn → context blow-up.** 0.3's on-demand exposure made the visible tool set flap per step and re-sent an ~100 KB tool section 43 times (~350k wasted tokens). With large design tool catalogues (Figma/OpenMotion/HyperFrames…): keep the rendered tool section byte-stable, throttle re-admission, ship a context-cost inspector early — upstream's users found this via a third-party cost plugin. (§5.1b)
11. **Windows sandboxing is a research project, not a feature.** Junctions/mount points, integrity-label leakage, ACL grants failing under valid permissions, CUA screenshots killing the host — budget disproportionate Windows testing for sandboxed writes / computer use, and never claim isolation SAFETY.md disclaims. (§5.1a, §5.2)
12. **Prerelease-forever is a downstream tax.** 48 tags, zero stable, Node floor 22 → 24.22.3 in one quarter; two of the top six forks already abandoned against the treadmill. Pin (done: 0.3.0-rc.2) **and** maintain a compatibility shim + upgrade-guide diff per sync instead of chasing HEAD. (§2, §3, §7)

---

## 9. Sources (primary first)

- GitHub API via `gh`, 2026-12-15/16: repo, releases, forks, contributors, languages, community profile, discussions (GraphQL) — https://github.com/deepseek-ai/deepseek-harness · https://github.com/deepseek-ai/deepseek-harness/releases · https://github.com/deepseek-ai/deepseek-harness/discussions
- In-tree texts (read-only clone, HEAD 5cbf6b8d61): `package.json`, `CONTRIBUTING.md`, `SAFETY.md`, `docs/upgrade-guide/v0.3.0-rc.2/*/guide.md`, `.github/`, `docs/postmortem/`
- Fork READMEs read in full via API: the eight forks detailed in §3 (flaqai desktop, salathleizhang desktop, Ajwyunsx mobile, LunFengChen/xfdsh, Foreverlearners-cpu multi-user, ZhouJoer/seclab-dsh, coldmountein intel, shiguredo mirror)
- Discussion bodies read in full: #15764, #15772, #15781, #15784, #15785
- Secondary (labelled in-line): DSH Field Guide GitHub page (deepseekai.works/github), Sean Kim launch-week post (blog.imseankim.com), Termdex profile (termdex.dev), StackGrade scan (stackgrade.app), Info-Agent-IA profile (info-agent-ia.com), deepseekharness.io directory, AgentRadar plugin guide (agentradar.net), dshbase ecosystem analysis (dshbase.com), Agents.md mirror of awesome-deepseek-harness (agentsmd.io)
