# Edge mechanisms and peripheral trials

**Status:** Offline implementation checkpoint completed 2026-10-21: routing evidence and replay, quote integrity, and six synthetic comparison cases. CLI UX remains reference material after a successful incumbent diagnostic. The memory-to-story comparison is prepared but not run. No skill promotion or external service setup was performed.

**Outcome:** Improve the reliability of skill evaluation and try a few useful capabilities without expanding the global instruction set prematurely.

**Evidence:** [Source review](</Users/berkcalisir/.codex/visualizations/2026/10/20/01a15942-3704-7190-baeb-ebfc5d94c585/edge-review/Review.md>). Edge skills are pinned to `1a3380eaffadc97d6cda117533379e28d9343caf`; plugins to `1e92b92d327912dda051faf4dbf5c819d7b757db`. The outside-Edge Defuddle skill was read at `kepano/obsidian-skills` commit `3ccff5338ea700537839b21900aa5358a0402c98`. A skill source pin does not pin a CLI it recommends installing.

## Design

Use two independent plans. [Routing evidence](../plans/2026-10-20-edge-routing-evidence.md) repairs one known measurement weakness in `bin/check-evals`. [Peripheral trials](../plans/2026-10-20-edge-peripheral-pilots.md) tests three small contributions: CLI usability review, source quote matching, and memory-to-story guidance. A trial can proceed without building a new evaluation platform.

The current field-kit setup is the incumbent. Compare a candidate against that setup, with the same task and evidence. Explicitly supplied guidance measures content effect; a naturally selected skill measures routing and content together. Record those modes separately. Missing telemetry means unobserved, not absent.

No Edge discovery service is required by either plan. An Edge service trial becomes relevant only if the initial work exposes a discovery gap. No blanket rejection of the service is implied.

## Global constraints

- Preserve field-kit's existing dirty and staged work. Capture hashes of each touched existing file before execution; stop integration on intervening edits. Do not reset, clean, stage unrelated files, or commit the pre-existing index.
- Preserve the root invariants: “The agent writes. A human approves.” “State is allowed. Drag is not.” “Deterministic enforcement over prompt persuasion.” Keep existing guards active.
- New skill candidates stay in the disabled shelf with `disable-model-invocation: true`. Promotion or deletion requires the owner’s approval. No marketplace enablement, global skill installation, hooks, MCP configuration, telemetry setup, or background automation is part of these plans.
- Keep upstream commit, package licence, source files and modifications in provenance. Apache-derived bundles retain their Apache licence even though the shelf manifest is MIT. Do not import the three Edge packages that explicitly declare no licence.
- Use existing Python standard-library helpers for new mechanisms. A new external runtime requires an identified task and a separate review of its pinned release. Source-size estimates are not token counts.
- Private fixtures remain in a private experiment directory. Under this vault, machine logs and evaluation state belong under `.understory/` after reading its contract. Researching a workflow is not authorization to scan all conversation logs. Generic field-kit documentation contains no personal correspondence or diary samples.
- Preserve the vault pipeline: extraction is source material, not a permanent concept or a flashcard. Propose human-prose changes for review. Keep FSRS state and scheduling counters out of markdown.
- No model calls are needed for the first offline implementation steps. Before any efficacy trial, freeze the model/version, permitted tools, task hashes, repetitions, time/cost ceiling and stopping rule. Do not launch an unbounded autonomous improvement loop.

## Priorities and acceptance

| Order | Deliverable | Acceptance |
|---|---|---|
| 1 | Structured routing evidence and honest legacy runner results | A skill-name mention cannot pass; complete supported evidence distinguishes observed, absent and unobserved |
| 2 | Three bounded peripheral trials | One concrete task per candidate; incumbent output retained; all factual regressions recorded |
| 3 | Extend a useful existing research mechanism | Exact/normalized quote tests prove the proposed missing contract; no scientific-validity claim is generated |
| 4 | Decide what earns a permanent home | One small review per candidate; retain, adapt, reject or inconclusive; owner decides promotion |
| Later | Defuddle, writing, negotiation, monitoring or scouting | Execute only against a relevant real task and the shortlist's adaptation requirements |

The first implementation slice is Tasks A1–A2. The first peripheral trial is B1 (CLI UX). Research and personal-vault trials are independent subsequent slices. This ordering avoids a dependency on the full Edge evaluation framework.

## Comparison contract

Each trial record contains `id`, `question`, `incumbent`, `candidate_source`, `candidate_hash`, `delivery_mode`, `task_fixture_hash`, `input_access`, `model`, `tools`, `limits`, `criteria`, `attempts`, `failures`, `user_preference`, `decision`, and `limitations`. Use `not_run`, `directional`, `inconclusive`, `negative`, or `supported_for_this_task`; never infer general efficacy from a single task. Missing metrics are null with a reason.

For a behavior comparison, freeze the task and acceptance criteria before generating either output. Use three planned paired attempts for a directional screen, retain all valid losses/ties, and publish invalid-run counts separately. Three pairs are not a statistically powered efficacy claim. Do not silently replace failed attempts to improve the result. If exposure/isolation cannot be established, report the experiment as diagnostic.

For deterministic utilities, use known-good and known-bad fixtures and direct output assertions. A no-skill model arm is unnecessary when verifying a pure quote-matching function; utility correctness and agent efficacy are different questions.

## Deferred decisions

The user has not selected a private diary sample, live endpoint, job search, or negotiation to process. That does not block planning or synthetic fixtures. Ask for the narrow input only when its real trial begins. No new pursuit or calendar commitment is implied by this plan.

## Source and implementation map

The live repository is `/Users/berkcalisir/dev/field-kit`. Target documents are `docs/specs/2026-10-20-edge-adoption.md`, `docs/plans/2026-10-20-edge-routing-evidence.md`, `docs/plans/2026-10-20-edge-peripheral-pilots.md`, and `docs/research/2026-10-20_edge-peripheral-shortlist.md`. This artifact directory preserves the source review, test logs and a copy of the proposed documents.

Implementation outcomes, verification and remaining trial inputs are recorded in [the execution checkpoint](../research/2026-10-21_edge-execution.md). Execution scopes and verification commands remain in the two plans.
