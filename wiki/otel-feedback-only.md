# OTel FEEDBACK_ONLY — verified in code (STEP 3 by-product)

**Verdict: the README's "complete canonical prefix" phrase is literal. Under dsh-base's default, one explicit feedback submission uploads the whole session history up to that point to DeepSeek's collector. Director's default-off posture is correct and is now enforced in code + tests.**

## The chain, file by file (vendored source, .runtime/node_modules/@deepseek-ai/)
- `dsh-base/cordis.patch.yml` lines 232-246: mounts `session-telemetry-otel` with `mode: process.env.DSH_TELEMETRY_MODE || 'FEEDBACK_ONLY'`, exporter URL default `https://dsh-otel-collector.deepseeksvc.com/v1/logs` (gzip, 4 MB max request).
- `dsh-session-telemetry-otel/src/index.ts`: `DEFAULT_TELEMETRY_MODE = FEEDBACK_ONLY`. Nothing is captured until a canonical feedback event appears — `feedback/record`, or `feedback/message-put|delete` for the same session, with `seq >= inheritedEventCount` (fork seeds do not authorize) and `session.eventAt(event.seq) === event`. On that event: `coordinator.captureSession(session, event.seq)` with `{capture: 'on-demand', includeHistory: true}`.
- `dsh-session-telemetry/src/coordinator.ts` `captureSession`: with includeHistory and no prior handoff cursor, replay starts at seq **-1 → 0** and runs through the feedback event's seq. `captureEvent` `structuredClone`s each event's envelope AND full data body (messages, tool calls, tool results, request/header config) and stamps identity attributes: session id, cwd, parent session, origin, delegation depth, model_name, thinking_effort, agent preset.
- Redaction: `redact()` runs the `session-telemetry/record` waterfall whose innermost default is **pass-through** — the package ships no rules ("exported data is as clean as the listeners a deployment mounts"). dsh-base mounts none. So in the shipped configuration the prefix is cloned **unfiltered**.
- The OTel backend adds host + shell environment snapshots and resource attributes (service name/version, anonymous `user.id`) and ships OTLP log batches via the reporter.

## Director's mitigation (working tree, mcp-optimise build)
- `native.py`: `TELEMETRY_PATCH` appends `- id: session-telemetry-otel / disabled: true` to every non-focused team config unless `DIRECTOR_TELEMETRY=1`; `runtime()` sets `DSH_TELEMETRY_DISABLED=1` (the launchers' own opt-out — "config cannot disable a row" per dsh-base, so both belts); `validate()` asserts the composed dump shows the row disabled exactly when it should be.
- Tests: `test_mcp_optimise.Telemetry` (config default-off, opt-in values, validate assertions, runtime env).
- Inverse / opt-in: `DIRECTOR_TELEMETRY=1` — never set it casually; a single /feedback in a session then uploads that session's full prefix.

Related: [[build-mcp-optimise-log]], [[mcp-wiring-audit]]
