# Study engine command reference

`python3 .understory/scripts/study_cli.py <command> [--json] [--now T] [--seed N]` from the vault root. It re-launches itself under Python ≥ 3.10. Specs and decisions: vault `docs/specs/2026-11-02-study-engine-design.md`, `docs/specs/2026-11-03-study-radar.md`, ADR-0024 to 0028.

| Command | What it does |
|---|---|
| `sync` | Concept items from `20_Concepts/`, cards from `srs-begin` blocks, problems from `srs-problem-begin` blocks, concept links. The only sync command; idempotent. |
| `plan [--minutes N]` | Today's auto plan (not saved), sized and ordered as in "How a plan is built". |
| `compose --mode auto\|request\|exam\|sort` | Save a session; every mode is sized from evidence. `request`: `--anchor NOTE --slots gre-quant,gre-verbal,concept,pursuit:<id> [--per-slot N] [--rounds N]`. `exam`: `--pursuit ID --minutes N` (a timed exam keeps its clock; the one-block floor does not apply). |
| `review [--session S]` | Terminal card review of today's plan: Space shows the answer, 1–4 grades, s skips, q quits. Missed cards return before the session ends. Each answer is committed as it is graded; concept bundles stay open. |
| `sort [--deck PREFIX] [--limit N]` | Terminal sorting pass over new cards: k = know, j = don't. Sized like every plan; each answer is committed as given. |
| `session [--id S]` | Today's open session with per-item status; the agent runs the open non-card slots. |
| `grade --session S --item ID --verdict JSON --rationale TEXT [--rubric R] [--confidence C] [--bundle-latency-s T]` | Agent grade, committed to FSRS at once, stamped with the answer time; the engine derives the rating. `--rating N` is for the operator's self-grades only. |
| `override --grade G --rating N --note TEXT` | Change a grade's rating. If it was already committed, the review is corrected in place and the card's history replayed; no second review is added. |
| `commit --session S` | Close the session. Applies any grade still pending, at its answer time. |
| `day [--date D]` | Reviews, items by kind, capped minutes, and grades for one Waking Day, read from the databases. |
| `repair-review-times [--apply]` | Restamp reviews committed late with their answer time and replay FSRS; dry run unless `--apply` (backs up first). |
| `why --item ID` / `why --grade G` | Exact score breakdown per checkpoint / stored rationale. |
| `readiness --pursuit P [--from D --to D]` | Predicted recall per day. |
| `radar [--json]` | Feasibility per checkpoint and per container, weak points, prerequisite suspects; logs statuses for the kill test. |
| `ledger [--date D]` | Capacity per container for a day, with every contribution itemised. |
| `actuals [--date D]` | Retrieval minutes from the review log with sources, plus the planned capacity, for sourced evening actuals. |
| `weights [--confirm]` | Study weights per pursuit and interest; `--confirm` records a re-check. |
| `cockpit` | Two lines for the daily note: today's containers and the study plan. |

## How a plan is built

- **Daily budget & minutes:** daily budget resolves from `--minutes` -> daily note `study-budget:` (override only) -> the day's uncalibrated planned Retrieval capacity -> 45 min default, minus clock minutes already completed in the current Waking Day. Session minutes = `min(remaining_budget, median size of the last 5 sessions with a committed grade)`. A session's size is the planner's estimate minutes (`card` 0.25, `concept` 3, `problem` 10) of the items it graded; fewer than 3 such sessions defaults to 30 minutes. An unstated budget also gets a floor of one block (about 20 items) when that many are plannable; a stated budget (`--minutes`, `study-budget:`) is a ceiling, and exam mode keeps its clock. When `remaining == 0`, normal `compose` exits with `"daily budget exhausted"`; `--force` bypasses the exhausted-day cap and falls back to the evidence median (or `--minutes N` if passed).
- **Order**, strictly value-first, using the agenda's checkpoints and the value model's recall: (1) due items already seen under a checkpoint, nearest checkpoint then lowest recall; (2) concepts and problems under a checkpoint within 21 days; (3) the other due items already seen, lowest recall; (4) new items by score (`ship` and `ember` profile days plan 0 new items). Seen items that are not yet due are not planned.
- **Still in force:** the daily cap on new items per kind, and the love sector's 15% reserve (ADR 0026), whose new items sit ahead of other new items.
- **Blocks:** the plan is cut into ordered blocks of about 20 items, recorded with each item's reason and the sizing in `plan_json`. A session that stops at a block boundary has done a prefix of the order.
- **Commit:** every graded answer is committed to FSRS when it is recorded, stamped with the answer time.

Markup the engine reads:

- Cards: `<!-- srs-begin: Deck -->` … `**Q:** … **A:** …` … `<!-- srs-end -->`
- Problems: `<!-- srs-problem-begin: Deck -->` … `**Q:** <problem> **A:** <worked solution>` … `<!-- srs-problem-end -->`
- Pursuits: `target-date`, `milestones` (`covers:`, `block:` for maintenance), `covers:`, `syllabus:`, `study-weight:`, `draws:`
- Daily note: `day-profile:`, `day-load:`, `day-kind:` (legacy), `capacity:`, `skip:`, `events:`, `study-budget:`, `study-output:`, `study-tilt:`, `actuals:` (`deep-modes:`)
- Life Atlas: `commitments:`, `day-profiles:`, `day-loads:`, `weekday-profiles:`, `weekday-loads:`, `weekday-kinds:`, `day-kinds:`
