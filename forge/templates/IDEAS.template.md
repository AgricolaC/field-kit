# Idea Ledger

Append-only. Logging an idea takes under 60 seconds. Logging is NOT starting.

**Status vocabulary (binding — `forge/scripts/gate.sh` parses these):**
`logged` → `grilled` → `tracer` → `go` | `killed` | `parked` → `building` → `shipped`

- `go` is the token `/prd` checks for. No `go` row, no PRD.
- `killed` REQUIRES a reason. The reason is the compounding asset — it is how you stop
  having the same bad idea twice.
- `parked` is the coward's `killed`. A ledger full of parks is a ledger that isn't working.

Column meanings:
- **Type** — `research` or `tool`. Selects which type-slot kill criterion applies (criterion 5).
- **Loop** — `closed` or `manual: <plan>`. If `manual`, the verification plan MUST be written
  here (criterion 6). `/prd` refuses without it.
- **Scope** — `solo` or `split`. Set at TRACER time, on GO. Decides whether the bulk stages go to
  the cheap harness. `/handoff` refuses a `go` row that never set it.
- **Project** — comma-separated kebab tags (no pipes, no spaces; commas only as separators).
  Empty = untagged/legacy; untagged rows surface in every `/forge:ls` view. Cross-cutting tags
  (`venture`) coexist with specific ones (`football`) — a row is findable by either.

> **Column order is a contract.** `gate.sh` reads Status and Loop by INDEX (fields 5 and 7),
> `handoff.sh` reads Scope (field 9), and `view.sh` reads Project (field 10). New columns get
> APPENDED. Inserting one mid-table silently shifts the indices and the gate starts reading the
> wrong cell — which fails closed, refuses everything, and still passes every refuse-test. See Law 1.
>
> **No `|` inside free-text cells** (Pitch, Verdict/Why, Loop plans). Pipes are the delimiter;
> a pipe in data shifts columns and can forge a false Status for the gates. Write `/` or `or`.
> Terminal (killed/parked/shipped) Verdict/Why is one dense structured line — not a transcript.

| ID | Date | Pitch (one line) | Status | Type | Loop | Verdict / Why | Scope | Project |
|----|------|------------------|--------|------|------|---------------|-------|---------|
| EX-1 | 2026-07-13 | Example row — Law 1 accept-case fixture | parked | tool | closed | [Assumption: Codex implicit-trigger rate and sandbox-survival holds.] [Verdict: Untested/Parked — blocked on interactive auth ('codex login'). Mechanical port completed, confirmed via TRACER-MARKER-1943c4fc.] [Revive: run 'codex login', then execute A1 (need 4/5), A2 (refuse-success-on-broken-script), and R1 (Law 2 bias check).] [Audience: Terminal users] | solo | claude-kit |
