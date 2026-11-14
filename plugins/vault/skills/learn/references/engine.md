# Study engine command reference

`python3 .understory/scripts/study_cli.py <command> [--json] [--now T] [--seed N]` from the vault root. It re-launches itself under Python ≥ 3.10. Specs and decisions: vault `docs/specs/2026-11-02-study-engine-design.md`, `docs/specs/2026-11-03-study-radar.md`, ADR-0024 to 0028.

| Command | What it does |
|---|---|
| `sync` | Concept items from `20_Concepts/`, cards from `srs-begin` blocks, problems from `srs-problem-begin` blocks, concept links. The only sync command; idempotent. |
| `plan [--minutes N]` | Today's auto plan (not saved). Minutes default to today's Retrieval capacity. |
| `compose --mode auto\|request\|exam\|sort` | Save a session. `request`: `--anchor NOTE --slots gre-quant,gre-verbal,concept,pursuit:<id> [--per-slot N] [--rounds N]`. `exam`: `--pursuit ID --minutes N`. |
| `review [--session S]` | Terminal card review of today's plan: Space shows the answer, 1–4 grades, s skips, q quits. Missed cards return before the session ends. Commits cards; leaves concept bundles open. |
| `sort [--deck PREFIX] [--limit N]` | Terminal sorting pass over new cards: k = know, j = don't. |
| `session [--id S]` | Today's open session with per-item status; the agent runs the open non-card slots. |
| `grade --session S --item ID --verdict JSON --rationale TEXT [--rubric R] [--confidence C] [--bundle-latency-s T]` | Pending agent grade; the engine derives the rating. `--rating N` is for the operator's self-grades only. |
| `override --grade G --rating N --note TEXT` | Supersede a pending grade before commit. |
| `commit --session S` | Apply pending grades to FSRS. |
| `why --item ID` / `why --grade G` | Exact score breakdown per checkpoint / stored rationale. |
| `readiness --pursuit P [--from D --to D]` | Predicted recall per day. |
| `radar [--json]` | Feasibility per checkpoint and per container, weak points, prerequisite suspects; logs statuses for the kill test. |
| `ledger [--date D]` | Capacity per container for a day, with every contribution itemised. |
| `actuals [--date D]` | Retrieval minutes from the review log with sources, plus the planned capacity, for sourced evening actuals. |
| `weights [--confirm]` | Study weights per pursuit and interest; `--confirm` records a re-check. |
| `cockpit` | Two lines for the daily note: today's containers and the study plan. |

Markup the engine reads:

- Cards: `<!-- srs-begin: Deck -->` … `**Q:** … **A:** …` … `<!-- srs-end -->`
- Problems: `<!-- srs-problem-begin: Deck -->` … `**Q:** <problem> **A:** <worked solution>` … `<!-- srs-problem-end -->`
- Pursuits: `target-date`, `milestones` (`covers:`, `block:` for maintenance), `covers:`, `syllabus:`, `study-weight:`, `draws:`
- Daily note: `day-kind:`, `capacity:`, `skip:`, `events:`, `study-output:`, `study-tilt:`, `actuals:`
- Life Atlas: `commitments:`, `weekday-kinds:`, `day-kinds:`
