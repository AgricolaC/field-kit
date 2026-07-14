# Handoff — Ledger Project Tagging (idea #11)

Paste everything below this line into a fresh Claude Code session opened at `~/dev/claude-kit`.

---

Implement the ledger project-tagging feature (idea #11, status `go` in the ledger). Everything you need is in two documents — read them in this order, fully, before touching anything:

1. **Spec:** `docs/superpowers/specs/2026-07-15-ledger-project-tagging-design.md` — what and why. The grill/tracer already settled the design; do not re-litigate it (single physical ledger + view layer WON over physical splitting; the tracer's 10/10 fixture run is in ledger row 11).
2. **Plan:** `docs/superpowers/plans/2026-07-15-ledger-project-tagging.md` — 8 tasks with complete code, exact paths, TDD steps, and expected outputs. Execute it with `superpowers:executing-plans` (or subagent-driven-development if you prefer fresh eyes per task). Set ledger row 11's Status to `building` (one cell) before Task 1.

Non-negotiables the plan already encodes — listed here because each one was paid for:

- **Column order is a contract.** Project is APPENDED at field 10, after Scope. `gate.sh` reads $5/$7, `handoff.sh` reads $9, by index. Never insert a column mid-table.
- **`~/.claude/forge/IDEAS.md` is a SYMLINK to the repo `IDEAS.md`.** The Task 6 migration resolves the real path before `mv`-ing — keep that dance, or you fork the ledger silently. Verify the symlink survives (the plan has the check).
- **Command preambles use `$ARGUMENTS`, never `$1`** — positional substitution yields `""` under programmatic Skill-tool invocation. Bit us on `prd.md` on 2026-07-15; Task 4 fixes it.
- **After repo edits, `bash scripts/sync.sh`, then smoke-test the CACHE copy** (Task 8). A stale cache is indistinguishable from a broken feature, and the file you wrote is not necessarily the file being served.
- **Untagged rows must surface in every filtered view.** Silent row-dropping is the named failure mode; test_view.sh case 3 guards it.

Definition of done — all of it, terminal-verified, no claims without output:

- `bash forge/scripts/test_view.sh` → `passed=20 failed=0`
- `bash forge/scripts/test_gate.sh` → 8, `test_prd_gate.sh` → 6, `test_portable.sh` → 9, all green
- `bash forge/scripts/view.sh` discovery output matches Task 6 Step 2 exactly (claude-kit 4 … `(untagged) 0`)
- `prd-gate.sh 11` PASSes; `handoff.sh 11` exits 2 (SOLO)
- `ls -la ~/.claude/forge/IDEAS.md` still shows a symlink
- Served-copy smoke test (Task 8 Step 2) produces the same discovery output from the plugin cache
- Ledger row 11 set to `shipped` with the trial-start note (Task 8 Step 3)

Commit per task as the plan specifies (repo convention: directly on `master`). Do NOT start idea #10 (row condensation) — it is sequenced after this ships and is the operator's call. The 1-week behavioral trial in row 11's Loop column belongs to the operator, not you; your job ends at `shipped`.

If a test fails in a way the plan says "STOP" about, stop and report with the terminal output — per `axiom-falsify`, only the terminal declares success here.
