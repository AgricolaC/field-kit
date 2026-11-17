# Tech Spec: Trace store

**Status:** Slice 1 implemented (PR #5), 2026-11-17; Slice 2 pending.
**Decision record:** ADR-0034 (open in pull request 4, not yet on this branch).
**Spike:** GO on 2026-11-16. The plan and its result are in the main clone's `docs/plans/2026-11-16-trace-store-spike.md`, which git ignores.

## 1. Problem Statement

Nobody can answer "what did this plan do, and what did it cost, per role". ADR-0033 says the gate cannot see tokens, so spawn counts are its only cost limit. ADR-0034 puts the trace store ahead of the replay suite, so the cost of a replay run is known before the suite grows.

The same store is the home of ADR-0034's passive ledger: one row per plan role with model, effort and outcome.

## 2. Proposed Architecture & Seams

The store is built in two slices. Slice 1 needs no new process. Slice 2 adds one.

### Slice 1: the spawn ledger

The gate's `post` half already runs after every matched spawn and already knows the plan and the role. The spike showed that the `PostToolUse` payload for Claude Code's Agent tool carries everything a ledger row needs:

| Field in `tool_response` | Used for |
|---|---|
| `agentId` | The join key to telemetry and to the sub-agent's transcript |
| `agentType`, `resolvedModel` | What actually ran, which can differ from the plan: `inherit` resolved to two different models in two sessions |
| `usage`, `totalTokens` | The sub-agent's last API request only, so its context size at the end. Not the spawn's total token use |
| `totalDurationMs`, `totalToolUseCount`, `status` | Duration, tool calls and how the spawn ended |

The payload's top level adds `session_id`, `tool_use_id` and `effort`.

**The payload does not carry total token use.** An earlier draft of this spec read `usage` as the spawn's spend. Measured on 2026-11-16 on the spike's probe agent: the payload said 9008 tokens, and the sub-agent's own transcript showed two requests of 7746 and 9008, 16754 together. The ledger stores the payload's numbers under names that say what they are, and reports total spend as null with a reason in slice 1; total spend will come from slice 2's telemetry.

**Seam.** The gate's `post` path calls one function, `record_spawn(plan, role, payload)`. Everything about the store sits behind it.

**Store.** One SQLite file in the gate's state directory, beside `plans/`, `approvals/` and `counts/`. It is machine state and never enters the repository.

**The spawn row** holds: plan id, plan digest, role, harness, session id, tool-use id, agent id, agent type, planned model, resolved model, planned effort, the last request's four token counts, the final context size, duration, tool-call count, status and a timestamp. Its key is session id plus tool-use id, so a hook delivered twice writes one row. A payload without those ids is keyed by plan digest, role and the role's spawn count, so its rows match the gate's own counts.

**Invariants.**

- A value the payload does not carry is stored as null with a reason beside it. It is never estimated.
- The prompt, the sub-agent's answer and any file content are never stored. The row keeps the tag, ids and counts.
- A failed write never blocks or fails the hook: the spawn has already run. The failure goes to an error log in the state directory, and the report command counts those errors.

**Reading.** One command, `bin/fk-trace`, reports a plan: per role, the spawns, models, tool calls, duration and the largest final context, and a total. It takes `--json`. It exits 0 when every spawn of the plan has the fields its payload should carry, 2 when some rows carry nulls, and 1 on an unknown plan or an unreadable store.

**Token limit.** Once slice 2's telemetry sink records total spend, the gate's pre-spawn check can read telemetry to add up a plan's tokens before each spawn and ask once a plan's limit would be passed. It cannot do that from the payload's numbers, and because telemetry is best-effort, the slice 2 design must specify whether a down sink fails closed (asks) or open. The limit is a field of the plan's `budget`. Its value is a free parameter until several real plans show what a plan spends. The check happens between spawns; it cannot stop a spawn that is already running.

### Slice 2: the telemetry sink

Claude Code's telemetry adds what a spawn row cannot hold: cost in USD, the coordinator's own requests, a per-call timeline, tool results and skill activations. In the spike, telemetry priced the sub-agent at 0.0547 USD of the session's 0.1948 USD, so the coordinator's own requests were the larger share and no spawn row covers them.

The events carry `session.id`, and a sub-agent's events carry the same `agent_id` the spawn row holds. The join needs no timing inference.

**The sink is an open decision that needs sign-off.** Claude Code sends events over OTLP to an endpoint. Something local has to receive them and write them down:

| Option | Verdict | For | Against |
|---|---|---|---|
| OpenTelemetry Collector with a file exporter, then an ingest script | DEPEND | Maintained upstream; no receiver code to own | Not installed; a second daemon and its config; I have not read its docs for this use |
| A small receiver of our own for OTLP over HTTP with JSON | BUILD | No dependency; one file; the same shape as the pulse daemon | Ours to maintain; a BUILD verdict needs the owner's sign-off |

No package registry was searched for a ready-made "OTLP to SQLite" tool. That search is the first task of slice 2.

**Gaps must be visible.** Telemetry is best-effort: when the sink is down, events are lost without an error. The spawn ledger is the spine and telemetry enriches it. `bin/fk-trace` marks a spawn row that has no telemetry events as "telemetry missing" and does not report a cost for it.

## 3. Implementation Decisions

- The store module is a pure library with two entry points: record a spawn, and read a plan. The gate and `bin/fk-trace` are its only callers.
- The schema is created on first write and carries a version number. A store with a newer version than the code makes the reader exit 1 with a message; it is not migrated silently.
- Slice 1 changes the gate's `post` path by one call (integrated with the Antigravity T3 MCP gate changes in PR #5).
- Slice 2 turns telemetry on through environment variables in `~/.claude/settings.json`. Claude Code ignores those variables in a repository's own settings. That edit changes every session on the machine and is made only with the owner's approval.

## 4. Testing Strategy

- **Contract tests at the gate's seam.** `test-subagent-gate.sh` already feeds payloads to `ask-subagent.sh post`. New cases feed the payload shape the spike captured, with invented ids, and assert on what `bin/fk-trace --json` reports.
- Cases: one spawn gives one row; the same payload twice gives one row; a payload without `usage` gives nulls with a reason and exit 2 from the report; an unwritable store leaves the hook's exit code and output unchanged and adds one line to the error log; a spawn that matched no plan writes nothing.
- A pinning test holds the gate's current behavior for approvals and counts, so the new call cannot change it.
- No test reads the store's tables directly.

## 5. Out of Scope

- **T3 `delegate_task`, `t3_thread_launch`, and `create_threads` children.** PR #5 gates them in both harnesses (including Antigravity `call_mcp_tool` wrappers), but what their `PostToolUse` payload carries is not yet observed. Slice 1 writes their rows with null tokens and a reason (recording Antigravity `call_mcp_tool` spawns under `call_mcp_tool:<tool>` and count-based keys because `_extract` reads only top-level `session_id`/`tool_use_id`). They need their own probe.
- **Antigravity sub-agents.** They emit no Claude Code telemetry. They get a row with null tokens.
- **Resumed agents.** A message to a running agent is not a spawn, so the gate never sees it. Slice 2's events cover them through `agent_id`.
- **Background agents.** Their payload may arrive before the totals exist. Not observed.
- **Reviewer verdicts and remediation rounds.** ADR-0034's ledger needs them at plan close. They are a separate change on top of this store.
- Dashboards, alerts and the Telegram report.

## 6. Operational & Rollout Notes

- Slice 1 has no install step: the first matched spawn after merge creates the store.
- Proof that slice 1 is live: run one planned spawn, then `bin/fk-trace <plan>` shows that spawn with non-null tokens and exits 0.
- Existing plans keep working. A plan without a token limit is never asked about tokens.
- The spike closed pending live check 1: in a T3 session in `bypassPermissions`, the gate's "ask" produced a prompt and the transcript recorded the user's acceptance. Live checks 2 and 3, both for Antigravity, are still open.
