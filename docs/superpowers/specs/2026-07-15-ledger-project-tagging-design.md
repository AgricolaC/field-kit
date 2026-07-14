# Ledger Project Tagging — Design

**Idea:** #11 in the ledger of record (`${FORGE_LEDGER:-~/.claude/forge/IDEAS.md}`, currently symlinked to this repo's `IDEAS.md`).
**Status:** row 11 is `go` (tracer GO 2026-07-15, 10/10 terminal-verified fixture tests against the real `gate.sh` and `handoff.sh`). Scope `solo`, Loop `manual` (1-week behavioral trial, plan in the row).
**Problem:** one global ledger means working in any project surfaces every other project's rows — attention tax at every `/idea`, `/grill`, `/tracer`, `/prd` invocation.
**Resolution shape (settled at grill, verified at tracer):** storage and view are separable — `gate.sh` takes the ledger path as `$1` and reads Status/Loop at fields 5/7; `handoff.sh` reads Scope at field 9; nothing mechanical reads field 8. So: **one physical ledger, project-scoped views.** Physical splitting was rejected: it costs silent env-var misrouting, non-unique IDs, and criterion 4's single comparison set, for a payoff the view layer delivers alone.

## 1. Data model

- New column **`Project`**, **appended at field 10** (after `Scope`). Appending is the only index-safe position — the header's column-order contract is binding, and the tracer proved 10-field rows parse cleanly through both gates.
- Cell content: **comma-separated tag list** — one or more tags, or empty (= untagged/legacy).
- Tag constraints: lowercase-kebab; **no pipes** (breaks the markdown table), **no commas inside a tag** (list delimiter), **no spaces** (kebab). Constraint lives in the header contract text, enforced at the write path (the `idea-ledger` skill), not in the read-only view.
- Cross-cutting tags coexist with specific ones: `football,venture` is findable by either tag.

## 2. Contract updates

- `IDEAS.md` header: one added line to the column-order note — Project at field 10, comma-separated tags, new columns continue to APPEND; `gate.sh` ($5/$7) and `handoff.sh` ($9) indices unchanged.
- `forge/templates/IDEAS.template.md`: same column added, so freshly seeded ledgers are born with it.
- `forge/scripts/handoff.sh:46`: comment "Scope is the LAST column (field 9)" becomes false once Project appends — reword to "Scope is field 9 (appended before Project; both trail the gate-read fields so $5/$7/$9 stay valid)".

## 3. The view — `forge/scripts/view.sh [tag]`

- Resolves the ledger via `init-ledger.sh` (the `handoff.sh` pattern — never a hardcoded path, per Law 3 and the portability learnings).
- **No argument — discovery mode:** distinct tags with row counts, plus an untagged count.
- **With a tag — filter mode:** rows whose comma-list contains the tag (exact token match after trimming), printed compactly: `ID`, `Status`, `Type`, first ~80 chars of `Pitch`, tags. Then an explicit **`UNTAGGED`** section listing legacy rows — never silently dropped. Silent row-dropping is this filter's nearest failure mode (tracer accept-case A3).
- Read-only. Zero writes, zero side effects.
- Awk field mechanics (tracer-verified): leading `|` makes `$1` empty, so ID=`$2` … Scope=`$9`, Project=`$10`; legacy 9-column rows yield an empty `$10`, tagged rows a non-empty one. Header and separator rows are skipped by ID cell content (`ID` or dashes).

## 4. The command — `/forge:ls [tag]`

- `forge/commands/ls.md`, thin wrapper: preamble runs `view.sh` and relays output.
- **Must use `$ARGUMENTS`, not `$1`, in the preamble.** Discovered 2026-07-15: positional substitution silently produces `""` when a command is invoked programmatically via the Skill tool (bit us on `prd.md`).
- **In-scope cleanup:** `forge/commands/prd.md:8` carries the same latent defect — `"$1"` in its gate preamble. Same one-line fix (`"$ARGUMENTS"`; the command takes only the idea ID, so the strings coincide for direct typing and the programmatic path stops breaking).

## 5. Tagging flow (write path)

- `forge/skills/idea-ledger/SKILL.md` procedure gains one step: derive the default tag from the session's git repo name (`git -C . rev-parse --show-toplevel` basename; fallback: cwd basename), **state it in the one-sentence confirmation** ("logged #12, tagged `claude-kit`"), operator corrects or appends tags by replying. Ask only when cwd gives no signal.
- The under-60-seconds capture rule survives: inference costs zero questions; a wrong inference is visible in the confirmation and is a one-cell edit.

## 6. Migration — tag all existing rows now

Append a Project cell to every existing row so the untagged section starts empty and the 1-week behavioral trial measures the real feature, not a handicapped one. Assignments (operator-reviewed):

| Row | Pitch (short) | Tags |
|-----|---------------|------|
| EX-1 | example row | `claude-kit` |
| 1 | Turkish football analytics channel | `football,venture` |
| 2 | Veriyle Tercih (YKS channel) | `yks,venture` |
| 3 | Ankara STEM gizli-cevher video | `yks,venture` |
| 4 | Boğaç & Bozkır POV history channel | `history-pov,venture` |
| 5 | Etsy quant finance spreadsheets | `etsy-sheets,venture` |
| 6 | Rental-property analyzer (Etsy) | `etsy-sheets,venture` |
| 7 | GitHub calendar widget, portfolio homepage | `portfolio` |
| 8 | Atomic Command (Pip-Boy mini-game) | `portfolio` |
| 9 | Port claude-kit to Codex skills | `claude-kit` |
| 10 | Prune/condense ledger + learnings scope | `claude-kit` |
| 11 | This feature | `claude-kit` |

`venture` is the cross-cutting money-making tag; `claude-kit` (full name, per operator) marks meta/kit work.

## 7. Error handling

- Unknown tag → `0 matched` + untagged section still printed (permanent Law 2 control, promoted from tracer test R1).
- Ledger missing → REFUSE message in the kit's voice (mirror `gate.sh`'s style), exit 1.
- No validation of tag input in `view.sh` — it reads only; the constraint is documented at the write path.

## 8. Testing — `forge/scripts/test_view.sh`

Modeled on `test_gate.sh` (tmp fixture, `check` helper, exit-nonzero-on-fail). Cases promoted from the tracer plus multi-tag additions:

1. Single-tag filter returns exactly the matching rows (known non-zero: 2 rows).
2. Multi-tag row (`football,venture`) matches under EITHER tag.
3. Untagged/legacy 9-column row surfaces in the UNTAGGED section of every filtered view — never dropped.
4. Nonexistent tag → 0 matched (vacuous-match control) AND untagged section still present.
5. Discovery mode lists distinct tags with correct counts (comma-lists split before counting).
6. Regression: `gate.sh` PASSes a `go` row and REFUSEs a `grilled` row on an 11-field fixture (indices unshifted).
7. Regression: `handoff.sh` reads Scope, not the tag, on an 11-field row (exit 2 SOLO on `solo`).
8. Foreign-root run per `test_portable.sh` pattern (`env HOME=$(mktemp -d)`, `FORGE_LEDGER` override) — Law 3.

## 9. Verification loop

Mechanical correctness closes via the suite above. The riskiest assumption ("friction was visual clutter, not a need for separate files") is checked by the manual plan already priced into row 11's Loop column: 1-week two-project trial; tell = keeping a side file or copying rows out; tell fires → physical separation gets re-grilled with ID-prefix and misrouting costs priced in.

## Out of scope

- Idea #10 (condensing verbose Verdict cells) — sequenced after this change, verified non-colliding (edits only field-8 content, which nothing mechanical reads).
- Any change to `gate.sh`/`handoff.sh` parsing (the design's whole point is that they don't change). The 2026-07-15 `xargs`→`sed` trim fix in `gate.sh` already shipped separately with its regression test.
- Sync/deploy: after implementation, `scripts/sync.sh` must run for the plugin cache to serve the updated skill/command — a stale cache is indistinguishable from a broken skill (learnings.md, 2026-07-13).
