# EDGE execution checkpoint — 2026-10-21

The offline implementation is stitched into field-kit's working files. Routing measurement, a narrow research utility and six synthetic trial cases are ready. CLI UX guidance remains reference material; the personal narrative comparison is prepared and unrun.

## Delivered

| Slice | Outcome | Evidence boundary |
|---|---|---|
| A1: routing observations | Structured root `Skill` calls require a matching successful result and terminal success; prose cannot count as invocation. Metrics retain unknown cases. | Synthetic event contracts; no real host trace inspected. |
| A2: runner | Existing offline lint retained; hash-bound replay and opt-in structured capture replace substring scoring. Exit 0/1/2 separates pass, measured failure and incomplete evidence. | Trace and case stem are bound; prompt revisions require retaining the original corpus snapshot. |
| A3: corpus | Six synthetic cases cover CLI UX, quote integrity and factual story cues, each with an adjacent negative. | Acceptance criteria and fixture hashes are frozen; no efficacy result is prefilled. |
| B1: CLI UX | `retain_reference`; the incumbent found concrete extractor issues, so no review skill was added. | Diagnostic, not a controlled candidate comparison. |
| B2: quotes | Local source-bound text correspondence checker with redacted reports and Apache provenance. | Does not establish semantic support, study validity or human verification. |
| B3: memory to story | Synthetic inputs and criteria prepared; comparison `not_run`. | Candidate source exposure, model/version and owner-selected limits still need execution-time records. |

## Verification

Fresh checks in `/Users/berkcalisir/dev/field-kit` all exited 0:

- `bin/check-core`: **185 tests pass**.
- `bin/check-evals`: **15 cases lint clean**.
- `bin/check-manifests`: **17 plugins resolve**.
- `bin/check-agent-rules`: **3 instruction files clean**.
- `bin/check-provenance`: **20 text-derived skills and all universal link/parity gates verified**.

Actual command-line replay of synthetic traces returned:

| Scenario | Result | Exit |
|---|---|---|
| Complete matching traces | 15 pass | 0 |
| Expected name appears only in prose | 14 pass, 1 fail | 1 |
| Malformed event | 14 pass, 1 unobserved | 2 |
| Altered trace digest | 14 pass, 1 unobserved | 2 |
| Unexpected known deferred skill | 14 pass, 1 fail | 1 |

The quote utility accepted source typography and straight-quote normalization, and rejected changed words, changed percentages, removed negation, and combined changes. Its tests cover stale hashes, missing sources, traversal, intermediate/leaf symlinks, duplicate IDs, bounds, redaction and named pipes.

## Review and preservation

Initial implementation and independent review used the requested `gpt-6-luna` at `xhigh`. Reviews caught nested-terminal and event-order false passes, malformed nesting metadata, a FIFO hang, and corpus contract mismatches. Those changes were corrected and re-reviewed. The final runner remediation was interrupted by a usage limit; the owner then requested completion without subagents. The coordinator inspected the saved diff, reproduced both blockers against the earlier commit, and verified the corrected tests. No independent post-remediation agent approval is claimed.

The work started from a separate snapshot of the live dirty working files, not from a clean HEAD that would discard existing changes. Nineteen reviewed code/data/reference files were copied only after their starting hashes matched. Existing staged content was preserved; no live Git commit, push, skill promotion, global configuration change or provider CLI trial was performed. Vault prose and machine state were not modified.

## Sources and follow-through

Edge skills: `1a3380eaffadc97d6cda117533379e28d9343caf`; edge-plugins: `1e92b92d327912dda051faf4dbf5c819d7b757db`. The quote-normalization kernel comes from `autonomous-research/scripts/evidence.py`; its source hash, changes and Apache notice are recorded in `plugins/research/NOTICE`, with the full license beside `verify_quotes.py`. The quote checker is optional in the existing scientific-writing evidence workflow.

The extractor findings are recorded without changing its implementation: missing-file and controlled missing-dependency tracebacks, plus contaminated `--probe --json` output. A future patch should preserve documented exit codes; the synthetic exit-2 example did not establish an existing requirement.

Behavioral comparisons still need an explicit model/version, source-pinned candidate, permitted tools, repetitions and owner-selected cost/time ceiling. No private diary sample or owner preference was inferred. Defuddle and the other shortlisted peripherals remain later task-specific trials.

## Evidence and rollback

The [execution bundle](</Users/berkcalisir/.codex/visualizations/2026/10/20/01a15942-3704-7190-baeb-ebfc5d94c585/edge-review/execution>) contains the reviewed patch, before/after hashes, original reviews, final checks and synthetic demonstrations. The local integration snapshot is `21446bc8567a984b50cdf48421a6fd8db8973019`. Rollback must compare current hashes and reverse only this recorded patch; never reset the dirty repository or its index.
