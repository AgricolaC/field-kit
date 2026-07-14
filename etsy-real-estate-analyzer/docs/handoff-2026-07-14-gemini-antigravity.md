# Handoff: Bilingual Rental Property Analyzer — resume in Gemini Antigravity

Paste this whole document into a fresh Gemini Antigravity session, working in this same repo
checkout, to resume this project cold. Written because the prior session (Claude Code) hit usage
limits partway through Task 3 of 7. **No code from Task 3 onward has been written yet** — Tasks 1
and 2 are done, tested, and committed. This is a clean resume point, not a broken one.

This handoff assumes you do NOT have access to the "superpowers" skill/plugin system the prior
session used (subagent-driven-development, TDD skill, etc.). Everything below is spelled out
explicitly instead of referencing skill names.

## What this is

An Etsy digital-download product: a rental property investment analyzer (Excel + Google Sheets),
differentiated by genuine English/Spanish bilingual support — an actual language-toggle built
into the workbook, not a machine-translated storefront. Full decision history (why this product,
why localization is a real differentiator) is in `/Users/berkcalisir/dev/claude-kit/IDEAS.md`, row
6 — read it if you want the "why," but it is not required to keep coding; the PRD and plan below
are self-contained for implementation purposes.

## Read these two files in full before writing any code

1. `etsy-real-estate-analyzer/docs/superpowers/specs/2026-07-14-rental-analyzer-prd-design.md` —
   the PRD: problem, audience, user stories, the six deep modules, what's explicitly out of scope.
2. `etsy-real-estate-analyzer/docs/superpowers/plans/2026-07-14-rental-analyzer-implementation.md`
   — **the plan is the single source of truth for exact code.** It has 7 tasks, each with the
   complete file contents/formulas to write, in TDD order (failing test → implementation →
   passing test → commit). Follow it task-by-task, verbatim. Do not redesign anything in Tasks 1-6
   — it has already been written, verified, and (for Tasks 5-6's IRR/NPV section) independently
   smoke-tested against a Python oracle. See "Important: the plan was amended today" below.

Despite the plan file's own directory name (`docs/superpowers/plans/`) and its header line
referencing a "superpowers" sub-skill requirement, you do not need that plugin — just read the
plan as a plain markdown spec and execute each task's steps directly.

## Current state (exact)

- **Branch:** `feature/rental-analyzer-pipeline` — already checked out. Stay on it. Do NOT switch
  to or commit on `master`.
- **HEAD commit:** `416da15` — "feat(rental-analyzer): add core calculation reference
  implementation (NOI, cap rate, DSCR, CoC)"
- **Commits so far, in order:**
  1. `839d44c` — docs: amended the plan to wire IRR/NPV into the actual Excel workbook (see below)
  2. `4bdd375` — Task 1 complete: project scaffolding + `data/labels.csv` bilingual label table
  3. `416da15` — Task 2 complete: pure-Python `noi`, `cap_rate`, `mortgage_payment`, `dscr`,
     `cash_on_cash` in `src/rental_analyzer/calculations.py`
- **Tasks 1 and 2 were each independently code-reviewed** (spec compliance + code quality) and
  approved with no Critical/Important issues before being marked done. You don't need to redo
  that; trust the two commits above as verified.
- **Next up: Task 3** ("Multi-year cash flow projection, IRR, and NPV" — pure Python, adds to the
  same `calculations.py` file). Not started. Read Task 3 in the plan file and execute it.
- Untracked files present from an unrelated parallel process (NOT part of this coding plan, do not
  touch or worry about them): `etsy-real-estate-analyzer/docs/content-briefs/` and
  `etsy-real-estate-analyzer/etsy-listing-draft.md` — draft marketing/PDF-guide content briefs.
  Leave them as-is; they're a separate content-authoring workstream.

## Important: the plan was amended today, before any code past Task 2 was written

Original review caught a real gap: the plan's Task 3 built `project_cash_flows()` and `irr_npv()`
in Python, but the original Task 5/6 code only ever used those as a test oracle — it never wrote
actual IRR/NPV Excel formulas into the workbook, even though the PRD explicitly promises "a
multi-year IRR/NPV projection" as a user-facing feature. This was fixed in the plan file itself
(commit `839d44c`) **before Task 3 was dispatched**, so:

- **The plan file you're reading already has the fix baked in.** Task 5 now includes a 31-row
  (year 0 through year 30) cash flow projection table with `IRR()`/`NPV()` Excel formulas, and
  Task 6 now includes matching Dashboard rows. You do not need to design anything here — just
  transcribe the plan's code exactly, the way Tasks 1-2 did.
- This exact formula design (the 31-row table, the `IRR`/`NPV` Excel functions, the "zero-padding
  years beyond the holding period doesn't perturb the IRR/NPV root" argument) was independently
  smoke-tested standalone in the prior session against the `formulas` Python library (which is
  what this project uses for headless Excel formula verification — no LibreOffice is available in
  this environment) and cross-checked against `numpy_financial`'s IRR/NPV as the oracle. Both
  matched to float precision. You can trust this design; it is not speculative.
- See the plan's "## Self-Review Notes" section, specifically the "**Addendum 2026-07-14
  (pre-execution)**" bullet, for the full written record of this change.

## Toolchain — already set up, don't recreate it

- A Python venv exists at `etsy-real-estate-analyzer/.venv` with `openpyxl`, `formulas`,
  `numpy-financial`, and `pytest` all installed and confirmed working. Run tests with:
  `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/<file> -v`
- No LibreOffice is available in this environment — formula verification uses the pure-Python
  `formulas` library instead (already a dependency), evaluating a built `.xlsx` headlessly. This
  is how Tasks 5-6's tests check Excel formula correctness against the Python oracle.
- `PMT`, `VLOOKUP`, `IF` (including cross-sheet `VLOOKUP`), `IRR`, and `NPV` have ALL been
  confirmed to work correctly in the `formulas` library (the last two were verified today,
  specifically for this amendment). If a future task needs a different Excel function not yet
  used in this plan, smoke-test it the same way (small standalone `.xlsx` via `openpyxl`,
  evaluate with `formulas.ExcelModel().loads(path).finish().calculate()`, compare to a known-good
  Python value) before writing a test that assumes it works.

## How to execute each remaining task (Tasks 3 through 7), without the skill tooling

For each task in the plan file, in order:

1. Open the plan file and find the `### Task N: ...` heading. Read through to the next `### Task`
   heading (or `## Self-Review Notes` for the last task) — that's the task's full scope.
2. **Write the failing test(s) exactly as given.** Run the specified pytest command. Confirm it
   fails for the reason the plan states (e.g. `ModuleNotFoundError`, missing sheet, etc.) — this
   confirms the test is actually exercising new code, not a typo that trivially passes.
3. **Write the implementation exactly as given** in the task's "Step 3" (or wherever the
   implementation code block is).
4. Re-run the same pytest command. Confirm the output matches the task's stated "Expected: N
   passed" line exactly (not "close enough" — an unexpected count means something's wrong).
5. **Commit** using the exact `git add` file list and commit message given in the task's final
   "Commit" step. Keep commits scoped to that task's files only — don't bundle multiple tasks.
6. Before moving to the next task, do a quick self-review pass: re-read your diff against the
   task's own text once more (Missing/Extra/Misunderstood), and check the plan's "Global
   Constraints" section (near the top of the plan file) isn't violated — especially: every
   user-facing label must come from `data/labels.csv` via the Labels sheet lookup, never
   hardcoded; monetary values stay numeric-only in calculation cells (currency symbol is
   display-only, Dashboard-tab-only); don't add analytical features beyond the PRD's
   competitive-parity list (Cap Rate, CoC, NOI, DSCR, multi-year projection, IRR, NPV).

Remaining tasks at a glance (see the plan file for full text and code):

| Task | What it builds | File(s) | Expected test count |
|---|---|---|---|
| 3 | `project_cash_flows()`, `irr_npv()` — pure Python | `calculations.py` (extends Task 2's file) | 4 passed |
| 4 | Workbook builder: Labels sheet + Inputs sheet (language/rental-type toggles) | `workbook.py` (new) | 4 passed |
| 5 | Calculations sheet: NOI/Cap Rate/DSCR/CoC + the amended 31-row projection table + IRR/NPV formulas | `workbook.py` (extends Task 4's) | 7 passed |
| 6 | Dashboard sheet (language-toggling labels, incl. IRR/NPV rows) + Sample Data sheet | `workbook.py` (extends Task 5's) | 4 passed |
| 7 | Full-suite regression run + `scripts/build_workbook.py` export script + manual inspection of the built `.xlsx` | `scripts/build_workbook.py` (new) | all prior tests still passing together |

## Known gaps — deliberate, documented in the plan's Self-Review Notes, not oversights

Do not treat "all 7 tasks checked off" as "ready to publish." Two things remain after Task 7:

- **STR (Airbnb) income model is not implemented.** Task 4 builds the `Inputs!B2` rental-type
  toggle and the nightly-rate/occupancy/cleaning-fee input cells, but neither Task 5's
  `Calculations!B1` NOI formula nor the new projection table's rent/opex columns (B/C) branch on
  it — they only implement the long-term-rental (LTR) path. A follow-up task, not in this plan,
  must add an `IF(Inputs!B2="Long-term", ..., ...)` branch to every relevant Calculations formula,
  including each projection-table row, before the STR toggle is actually functional.
- **Google Sheets parity is untested.** This plan builds and verifies the `.xlsx` only. Per the
  PRD, after Task 7, manually import `dist/rental-property-analyzer.xlsx` into Google Sheets and
  confirm every formula computes correctly there too (especially `PMT`, `VLOOKUP`, `IRR`, `NPV`,
  and the cross-sheet `IF` language toggle) — Sheets' formula engine has real, if usually small,
  compatibility differences from Excel's.

## Do not skip before publishing (not a coding task)

Per the idea ledger's declared manual verification loop (row 6, Criterion 6): before this product
is actually published on Etsy, a fluent Spanish speaker must review every translated label,
formula-adjacent text, and the (not-yet-written) Spanish PDF guide — specifically checking
Spain-vs-Latin-America regional terminology variation (e.g. "alquiler" vs "renta," "inmueble" vs
"propiedad"), not just generic correctness. The two PDF guides (English + Spanish) are a separate
content-writing pass, not part of this coding plan — note the untracked `docs/content-briefs/`
files mentioned above may already be a first draft of this from a parallel process; check before
redoing that work.

## When all 7 tasks are done

1. Run the full suite once more: `cd etsy-real-estate-analyzer && .venv/bin/pytest -v` — confirm
   everything passes together (no cross-task interference).
2. Run `scripts/build_workbook.py`, then manually open `dist/rental-property-analyzer.xlsx` and
   confirm: Dashboard numbers look sane for the sample scenario, switching `Inputs!B1` between
   "English"/"Español" changes every Dashboard label (including the new IRR/NPV rows), and no
   cell shows `#NAME?`/`#REF!`.
3. Do not merge to `master` or open a PR without checking with the operator first — the precedent
   in this repo (see `IDEAS.md` row 1) is to leave the branch/PR open for the operator's own
   decision, not to merge autonomously.
