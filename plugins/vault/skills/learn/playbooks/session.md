# Playbook: Session

Runs review sessions on the study engine (formerly `vault:study`). The engine decides what to study and turns your verdicts into FSRS reviews. You write the tasks, judge the answers, and explain the judgement. Spec: `docs/specs/2026-11-02-study-engine-design.md` in the vault.

**Reads:** `90_Meta/Study Policy.md` (the operator's grading strictness, persona, probe preferences), the notes named in the plan, and `references/technique.md` for the probing vectors, the 2-strike protocol, and the 5-class bug taxonomy.
**Writes:** only through `study_cli.py`. Never write ratings, timestamps, or counters into markdown. Concept links, checkpoints, and meaning groups change only as markdown diffs the operator approves.

All commands: `python3 .understory/scripts/study_cli.py <command> --json` from the vault root. The script switches to a Python ≥ 3.10 by itself.

## Session protocol

1. **Load policy.** Read `90_Meta/Study Policy.md`. If it is missing, use the defaults below and say so once.
2. **Sync** when notes changed since the last session: `sync`.
3. **Plan.** Pick the mode from the operator's words:

   | Operator says | Command |
   |---|---|
   | "what should I study", "daily", nothing specific | `session --json` for today's open plan; if none, ask them to run `review` first (below) or `compose --mode auto` |
   | "teach me X and nest a GRE Quant and Verbal question" | `compose --mode request --anchor "X" --slots gre-quant,gre-verbal [--per-slot 2] [--rounds 1]` |
   | "timed exam on MSM4AI", "mock paper" | `compose --mode exam --pursuit MSM4AI --minutes 60` |
   | "sort my GRE words" | tell them to run `python3 .understory/scripts/study_cli.py sort` in a terminal; it is keypress-driven and does not need you |

   **Daily plans have two surfaces (ADR-0024).** Cards are reviewed in the terminal with `python3 .understory/scripts/study_cli.py review`, which composes today's plan if none exists and self-grades by keypress; each answer is committed to FSRS the moment it is graded. You take the remaining concept, problem, and nested bundles of the same session: run only slots whose `status` is `open` and whose `kind` is not `card`. Never walk the operator through cards one chat turn at a time.

   **How a plan is built.** The daily budget derives from CLI `--minutes`, else daily note `study-budget:` (override only), else the day's uncalibrated planned Retrieval capacity (resolved from `day-profile:` × `day-load:` or weekday default), else 45 min, minus clock minutes already completed in the current Waking Day. Planned session minutes are the smaller of remaining daily budget and the median size of the last five sessions that committed a grade (30 min with fewer than three), measured in the planner's own estimate minutes of the items graded. An unstated (capacity or default) budget also guarantees a floor of one block (about 20 items) when that many are plannable; an operator-stated budget (`--minutes` or `study-budget:`) is respected as a ceiling. When remaining daily budget reaches `0`, normal `compose` stops with `"daily budget exhausted"`; `--force` bypasses that cap and falls back to the recent-session evidence median (or `--minutes N` if supplied). The order is value-first: due items already seen under a checkpoint (nearest checkpoint, then lowest recall); concepts and problems under a checkpoint within 21 days; the other due items; new items last (with `0` new items on `ship`/`ember` days). New items still obey the daily cap, and the love sector keeps its reserved share. The plan arrives as ordered blocks of about 20 items (`blocks` in the plan, `plan_json` in the store), so ending at a block boundary drops only the lowest-value tail. Never reorder the plan to put what the operator prefers first.

   Show the plan briefly: minutes, counts by kind, number of blocks, and the next checkpoint. If the plan has `warnings` (unresolved `covers:` entries, passed checkpoints), mention them in one line.
4. **Run each bundle in order, block by block** (below). Stopping after any block is a normal end of session. Every `grade` is committed on the spot, so there is nothing to submit at the end. Run `commit --session S` only to close the session. Report what moved, for example "12 reviews; 2 concepts lapsed: MLE vs MAP, Bellman contraction".

If the operator asks "why this item?", run `why --item ID` and read out the per-checkpoint terms. The numbers are exact, so do not paraphrase them into a story.

## Running a bundle

- **single, card:** ask the card's question. Grade against its answer.
- **single, concept:** read the note at `doc_path`. Write one fresh probe from it using a probing vector (boundary perturbation, structural isomorphism, coordinate-free geometry, pathological counterexample) or a derivation step. Vary the vector across sessions. Grade against the note.
- **single, problem:** pose the problem as written. Grade against the stored solution.
- **group (meaning group):** present the words together and ask the operator to tell them apart: a sentence where only one fits, or the shade of meaning that separates each pair. Grade each word.
- **nested:** build these only from items that are already stable (reviewed before, not new); mixing unrelated fields brings no interleaving benefit and overloads working memory when the parts are not automatic (see `../references/evidence.md`). Write one task with the anchor as the frame and each slot embedded in it:
  - **anchor concept:** a short passage or setup drawn from the note;
  - **gre-quant slot:** a GRE-style quantitative question built on the anchor's numbers (bit widths, FLOPs, probabilities, sample sizes), in GRE format (quantitative comparison, multiple choice, or numeric entry);
  - **gre-verbal / gre-vocab slot:** a text-completion or sentence-equivalence item whose sentence is about the anchor and whose answer is the due word;
  - **concept or `pursuit:<id>` slot:** a question about that item, tied to the anchor.
  The operator answers once. Grade every part separately.

Before revealing whether an answer is right, ask for confidence (1–5) and put it in the rationale. Before any verdict on a free-form answer, check in order: assumptions stated, key step present, execution sound; any failure makes the result `partial` or `wrong`. A concept answered wrong is re-asked once at the end of the session until the operator produces it unaided; its first verdict is the one recorded.

Do not dump answers before an attempt. When an answer fails, use the 2-strike protocol: strike 1 points at the broken invariant, strike 2 gives the minimal lemma or a three-way choice, strike 3 shows the full step and runs the autopsy. Record `hints_used` honestly: 0, 1, 2, or 3.

## Grading

For each item, decide the verdict, then record it:

```bash
python3 .understory/scripts/study_cli.py grade --json --session S --item ID \
  --verdict '{"result": "partial", "hints_used": 1, "latency_s": 140, "error_class": "method"}' \
  --rationale "Set up the likelihood correctly; maximised without the log, so the product rule step stalled." \
  --rubric "concept/derivation" --confidence 0.8
```

- `result`: `correct`, `partial`, or `wrong`, against the policy's strictness.
- `error_class` when not correct: `concept` (missing idea), `method` (knew the idea, wrong approach), `execution` (slip). For execution, add `bug_type` 1–5 from the taxonomy.
- `latency_s`: time to answer. For a nested bundle, pass `--bundle-latency-s TOTAL` on each part instead, and the engine splits it by cost.
- The engine derives the rating; you never choose 1–4. Show the operator the rating name and your rationale right after grading.
- If the operator disagrees: `override --grade G --rating N --note "..."`. An override on an already-committed grade changes that review's rating and replays the card's history; it never adds a second review, and it keeps the original answer time. A card whose history does not replay is refused, so tell the operator rather than retry.
- In exam mode: no hints, no feedback until the deadline (`deadline_ts`) or until the operator submits; then grade everything and run the review: for each lost point, concept, method, or execution, and the check that would have caught it.

## Defaults when no policy note exists

- Strictness: `correct` means the answer would earn full marks from the course's examiner; a right idea with a missing justification is `partial`.
- Persona: an adversarial examiner, brief and precise, never cheerleading.
- Budget: the plan's own sized minutes (see "How a plan is built"); the ledger's Retrieval capacity is context, not the plan.

## Never

- Write review state into notes, or edit `20_Concepts/` prose without a diff the operator approves.
- Grade with a bare rating as the agent (`--rating` is for the operator's self-grades only).
- Leave a finished session open. `grade` already committed every answer; `commit --session S` is what closes the session.
- Build study infrastructure during a study session. If the session produced no answered items, it was not a study session.
