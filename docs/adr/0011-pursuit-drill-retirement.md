# 0011 — Pursuit Drill Retirement

**Status:** Accepted (amended — see Amendments)

## Context

The Pursuit Drill is the offline retrieval practice loop that derives scheduling regimes, status progression, and ranking from an append-only attempt log. ADR-0005 completed its Deepening, collapsing four shallow modules into `plugins/vault/scripts/drill.py` behind the `PursuitDrill` Seam.

ADR-0005 decided the internal shape of the subsystem and nothing else. Its Context covers module fragmentation, orchestration glue in `vault_cli.py`, and test surface. Its Neutral consequence promises that `attempts.jsonl`, `PURSUIT.md`, and `Error Ledger.md` stay byte-compatible. Nowhere does it ask whether anything calls the module. The demand question is open, and this ADR is the first to put it.

Six findings, each verified against the working tree and the vault at `~/Documents/Obsidian Vault`.

**Nothing calls it.** No skill, hook, script, or CI job in this repository invokes `vault_cli.py drill`. The only matches for the four subcommands are the parser registration at `vault_cli.py:541`, the CLI's own help text at `vault_cli.py:435`, and the generated-file header string at `drill.py:35`.

**Nothing can call it.** `plugins/vault/scripts/projection.py` names the ten files the Understory Projection copies into `.understory/scripts/`. `drill.py` is absent. The module has no path to the vault where every `PURSUIT.md` lives, so the gap is structural rather than a matter of habit.

**The log has never been written.** `LOG_NAME` at `drill.py:18` is `attempts.jsonl`. Zero files of that name exist anywhere in the vault. Zero `.jsonl` files of any name exist. Every derived value in the subsystem reads from a store with no records.

**The rendered artifact is tombstoned and the skills forbid it.** `LEDGER_NAME` at `drill.py:19` is `Error Ledger.md`. The vault's single copy carries `type: meta/tombstone`, `status: deprecated`, and `superseded-by: ".understory/srs.sqlite"`. The three pursuit skills go further than declining to call the drill. `pursuit-onboard/SKILL.md:53` instructs the agent never to generate the file, and line 72 makes "Verified zero `Error Ledger.md` files were created" a completion checklist item. `pursuit-decompose/SKILL.md:70` repeats the prohibition. `pursuit-grill/SKILL.md:22` states that errors are never logged into markdown.

**The persistence design now breaks the Vault Contract.** Rule 4, Clean Machine Seam, requires that dynamic review logs live exclusively in `.understory/` and forbids writing review timestamps or scheduling counters into note markdown. `PursuitDrill.__init__` puts `attempts.jsonl` at the pursuit root, outside `.understory/`. The rendered ledger writes clean-rep counts and review gaps into markdown. Both halves of Rule 4 are violated by design, not by accident.

**The successor is real but idle, and it covers a different corpus.** `.understory/srs.sqlite` holds 26 cards, all in the single deck `Theory::Math-ML`, all sourced from `20_Concepts/Topics/`. Twenty-five sit in state 0, never reviewed. The `srs_reviews` table holds exactly one row, dated 2026-09-08, with zero lapses across the whole database. `leech_triage_queue.json`, which `pursuit-grill` reads and writes, does not exist. Not one of the 26 rows touches the drill's corpus.

That last finding is why the framing "the FSRS engine superseded the drill" needs qualifying. Supersession was declared, not earned. The drill does own one capability FSRS has no equivalent for. `compute_horizon_policy` at `drill.py:326` reads `target-date` from `PURSUIT.md` and returns one of four regimes, open, campaign, sprint, or expired, compressing review gaps to 15 percent of remaining days once a deadline falls inside 14 days. FSRS schedules toward a retention probability and knows nothing about exam dates. `agent_grill.py` is deck-scoped and contains no reference to pursuits at all.

The drill also has a corpus, which weakens a pure dead-code reading. Fifty cards carrying the `item:` frontmatter that `scan_cards` requires exist under `30_Academic Operations/`. All fifty belong to one pursuit, FAIMLDL, whose `PURSUIT.md` is `status: completed` with `target-date: 2026-09-09`. Run today, the drill would compute the expired regime for the only corpus it can see. Of the six `PURSUIT.md` files, only FAIMLDL's carries the "Atomic Operational Units" line that `resolve_card_root` parses. The five active pursuits have none, so the drill would fall back to the pursuit root and report every note as unindexed.

The honest summary is that both engines are unused. Only one of them is unreachable.

## Decision Drivers

- Demand precedes shape. A Deepening improves a module that callers exercise. The `PursuitDrill` Seam is well formed and has never been crossed outside its own tests.
- The Vault Contract is the binding constraint. Rule 4 forbids the drill's two on-disk formats. Any option that keeps `attempts.jsonl` at the pursuit root or renders `Error Ledger.md` needs a contract amendment, not just a caller.
- Carrying cost is measurable. `drill.py` is 596 lines, `test_drill.py` is 484 lines and 46 tests, and the drill occupies roughly 149 of the 591 lines in `vault_cli.py`. That is about 1,229 lines and 35 percent of the 132-test vault suite serving zero recorded attempts.
- Deadline-aware scheduling is worth keeping even if its host is not. The regime policy is 39 lines counting its `Policy` dataclass and three module constants, and it has no counterpart in the 1,806 lines of FSRS engine.
- `bin/check-vault` fails below 100 collected tests. Deleting 46 leaves 86 and turns the gate red on its own floor, so any retirement must move the floor in the same change.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Retire the drill, port the regime policy, supersede ADR-0005)** | Removes about 1,229 lines and two contract-violating on-disk formats. Ends the split between a declared successor and a live module. Keeps the one capability FSRS lacks by moving `compute_horizon_policy` into `agent_grill.py` as a due-date multiplier. | Supersedes an ADR accepted days ago. Requires lowering the `bin/check-vault` floor. Discards 46 green tests. |
| **Option B (Keep the drill, build the consumer it lacks)** | Preserves a well-formed Seam and a working scheduler. Honors ADR-0005 rather than reversing it. | Requires amending Vault Contract Rule 4 to permit `attempts.jsonl` outside `.understory/` and a markdown ledger. Requires adding `drill.py` to the Understory Projection, rewriting three pursuit skills that currently forbid its output, and backfilling the "Atomic Operational Units" line into five `PURSUIT.md` files. Builds demand rather than finding it. |
| **Option C (Merge both engines behind one interface)** | One scheduler, one attempt store, one Seam. Pursuit scoping and deadline regimes reach the whole corpus. | The corpora are disjoint by contract. Rule 5 compiles flashcards strictly from `20_Concepts/` via `vault:formulate-srs`, while drill cards live in `30_Academic Operations/`. Mapping `outcome` plus `assist` onto FSRS ratings 1 to 4 loses the partial and confidence signals the original spec was written to capture. Largest change, and it merges two components with one review row and zero attempts between them. |
| **Option D (Commit the drill as-is, defer the question)** | Zero work now. Preserves optionality. | Leaves 1,229 lines and 46 tests defending behavior nothing invokes. The contract conflict and the skills' explicit prohibition both persist, and the next reader re-derives this whole investigation. |

## Decision

**Chosen: Option A.** Retire the Pursuit Drill and supersede ADR-0005.

Delete `plugins/vault/scripts/drill.py`, `plugins/vault/scripts/tests/test_drill.py`, the four `cmd_drill_*` functions at `vault_cli.py:331-444`, and the `drill` parser block at `vault_cli.py:541-575`. Mark ADR-0005 superseded by this ADR rather than rewriting it, so the Deepening record stays readable as what it was, a correct answer to a question about module shape.

Port `compute_horizon_policy` and `compute_review_gap` into the FSRS engine as a deadline multiplier on `due_timestamp`, keyed off `target-date` in `PURSUIT.md`. That is the only part of the subsystem with no successor, and it is 39 lines.

Lower the `bin/check-vault` floor from 100 to a number the remaining 86 tests clear. The gate exists to catch silent zero-collection runs, and a floor above the real count would make it lie.

Retirement is the right call because the drill is unreachable rather than merely unused. Nothing calls it, the Understory Projection cannot deliver it, its log has never been written, its output artifact is tombstoned, the skills that were meant to consume it now forbid that artifact by name, and its persistence design violates Rule 4 on both clauses. Option B could be built, but building a consumer to justify a module inverts the order. The original spec at `docs/specs/2026-09-03-pursuit-drill-loop.md` named `pursuit-grill` as the consumer. That skill was rewritten against `.understory/srs.sqlite` and never came back.

The framing this investigation started from, that the drill is dead code superseded by FSRS, is half right. Dead is accurate. Superseded is a declaration the vault made in a tombstone, and the successor has 26 cards, one review, and no overlap with the drill's corpus. A human should decide this one knowing that retiring the drill removes the more complete of two scheduling engines, and that the one being kept has barely run.

## Consequences

**Positive:**
- About 1,229 lines leave the repository. `vault_cli.py` drops from 591 lines to roughly 442.
- The vault plugin stops shipping code that violates Vault Contract Rule 4 on both clauses.
- One scheduling engine remains, so `pursuit-grill` no longer sits between a declared successor and an uninvoked module.
- Deadline-aware regimes survive the retirement and reach the FSRS corpus for the first time.

**Negative:**
- ADR-0005 is superseded within days of acceptance. The Deepening work is discarded, though its reasoning about Seams and deep modules stands.
- 46 green tests are deleted and the `bin/check-vault` floor drops, weakening the gate until the suite grows back.
- The FSRS engine inherits a responsibility it has not carried. With one review row on record, it has not demonstrated it will be used either.

**Neutral:**
- The five active `PURSUIT.md` files are untouched. They never carried the "Atomic Operational Units" line the drill needed.
- `Error Ledger.md` stays where it is, as a tombstone in `90_Meta/`. Retiring its renderer does not change the file.
- The four `drill_*.py` modules ADR-0005 deleted stay deleted. This ADR removes their replacement, not their restoration.

## Amendments

Recorded at acceptance. The Decision above stands; these four points correct or redirect it.

1. **Cost was overstated.** `drill.py` and `tests/test_drill.py` were never committed — `git ls-files` returns nothing for either. Retirement is `rm`, not a revert, and removes nothing from history. "Discards 46 green tests" is accurate; "supersedes an ADR accepted days ago" understates that the superseded work was never in the tree.

2. **The salvage host is `horizon.py`, not `agent_grill.py`.** `horizon.py` already parses `target-date` from the same `PURSUIT.md` files, is already projected, is already tested, and already has a live consumer in `fk today`. ADR-0011 as written would have moved the salvaged policy into the second script home, deepening the seam ADR-0013 closes.

3. **Only `regime` is salvaged.** `compute_horizon_policy` returns a `Policy` whose four practice-modality fields (`blocked`/`interleaved`, `worked-example-first`/`attempt-first`) have no consumer outside the deleted module. The four-branch regime (`open`/`campaign`/`sprint`/`expired`) is ported as roughly 12 lines, attached per deadline in `horizon.py`, and surfaced as a label in the `fk today` cockpit. `compute_review_gap` and `Policy`'s remaining fields are deleted with the rest.

4. **The `bin/check-vault` floor is not lowered.** ADR-0011 required dropping it below 94 because retirement alone leaves 140 − 46 = 94. ADR-0013's script home consolidation lands 22 tests in the same change, giving 116, so the floor stays at 100 and the gate keeps its meaning.

**Citation correction.** "Vault Contract Rule 4, Clean Machine Seam" and "Rule 5" refer to invariants in `<vault>/.understory/AGENTS.md`, not to `<vault>/AGENTS.md`, which does not exist. ADR-0013 §4 numbers those invariants and fixes the dead link. The retirement does not depend on them: the five remaining findings — no caller, absent from the projection, no `attempts.jsonl` ever written, tombstoned output artifact, and prohibition by name in three skills — are each sufficient.
