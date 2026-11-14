# 0018 — The FSRS card advance stays in the stores

**Status:** Accepted
**Date:** 2026-09-21

## Context

An architecture review of `plugins/vault/scripts/` surfaced `SpacedRepetitionStore.record_review` (`srs/db.py`) and `GRETelemetryStore.record_attempt` (`gre/store.py`) as the same five bands twice: read a row, hydrate a `Card`, call `FSRS.repeat`, pick the rating's branch, write the row. The two also disagree on state. `srs_cards` persists a `state` column and reads it back; `items` has no such column, so `record_attempt` infers `NEW` when `reps == 0` and `REVIEW` otherwise. The proposed deepening was an `advance()` in `srs/fsrs.py` that both stores would call.

Grounding the proposal against the code changed the picture.

- The algorithm both stores share is `FSRS().repeat(card, now)[Rating(r)].card`. That is already a single call into the kernel.
- What surrounds it is column mapping, and the columns differ: `stability` versus `fsrs_stability`, NULL defaults of `0.0` and `5.0` on the GRE side, and GRE's exam-horizon clamp on the due date (ADR-0016). Each store's mapping has exactly one consumer.
- The state disagreement is a schema gap, not duplicated logic. Closing it means a migration on `gre_telemetry.sqlite`, which is a behaviour change.

The gap was then measured rather than assumed. A card reviewed Good, lapsed with Again, and reviewed Good again ten minutes later was scheduled twice under default FSRS-5 parameters: once from the persisted `RELEARNING` state (the `srs/db.py` path) and once from an inferred `REVIEW` state (the `gre/store.py` path). Both produced `S=1.072`, `D=6.780`, a one-day interval, and state `REVIEW`. The inference costs nothing observable in that scenario.

## Decision Drivers

- The deletion test. An `advance(card, rating, now)` that returns `repeat(card, now)[rating]` plus `elapsed_days` is a pass-through; deleting it makes no complexity reappear anywhere.
- A refactor may not change behaviour. Persisting `state` on `items` is a migration and belongs to a feature, not to this pass.
- One adapter is a hypothetical seam. The stores do not vary across an `advance()` interface; they vary in their schemas, which an `advance()` cannot absorb.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **A (Keep the advance in each store)** | No new layer. Each store's column mapping stays next to its schema. | The five-band shape remains visible to the next reviewer. |
| **B (`advance()` in `srs/fsrs.py`)** | One name for the transition. | Wraps one existing call; the mapping it cannot own is the part that differs. |
| **C (Add a `state` column to `items` and share hydration)** | Removes the inference. | Behaviour change with no measured payoff; a migration on live review history. |

## Decision

**Chosen: Option A.** The advance stays where it is. Future architecture reviews should read the shared band as one kernel call, not as duplicated logic. Option C stays open as a feature if a scenario is found where the inferred state changes a schedule.

## Consequences

**Positive:** No new module in the projection; no migration on `gre_telemetry.sqlite`.

**Negative:** The next reader of the two `record_*` methods sees similar shapes and has to find this record to learn why they were left alone.

**Neutral:** The measurement above is reproducible from `srs/fsrs.py` alone and should be rerun if FSRS parameters change.
