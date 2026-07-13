# Idea Ledger

Append-only. Logging an idea takes under 60 seconds. Logging is NOT starting.

**Status vocabulary (binding — `scripts/gate.sh` parses these):**
`logged` → `grilled` → `tracer` → `go` | `killed` | `parked` → `building` → `shipped`

- `go` is the token `/prd` checks for. No `go` row, no PRD.
- `killed` REQUIRES a reason. The reason is the compounding asset — it is how you stop
  having the same bad idea twice.
- `parked` is the coward's `killed`. A ledger full of parks is a ledger that isn't working.

Column meanings:
- **Type** — `research` or `tool`. Selects which type-slot kill criterion applies (criterion 5).
- **Loop** — `closed` or `manual: <plan>`. If `manual`, the verification plan MUST be written
  here (criterion 6). `/prd` refuses without it.

| ID | Date | Pitch (one line) | Status | Type | Loop | Verdict / Why |
|----|------|------------------|--------|------|------|---------------|
| EX-1 | 2026-07-13 | Example row — delete me | killed | tool | closed | Riskiest assumption failed: API had no such hook |
