# Verification — 2026-11-11

## Executed checks

- `bin/check-manifests`: exit 0, 16 plugins resolve.
- `bin/check-agent-rules`: exit 0, 3 instruction files verified clean.
- `bin/check-evals`: exit 0, 16 routing cases lint clean. Does not run tutoring cases.
- `bin/check-provenance`: exit 1; `plugins/studio/skills/openfilm/SKILL.md` declares a staged source at `plugins/studio/scripts/lib/openfilm/UPSTREAM.json` that does not exist. That skill and path were not changed by this task.
- Changed-file verification: snapshot SHA-256 hashes match; relative links in the changed learn root, tutor playbook, and evidence ledger resolve; root remains under 150 lines; eight tutoring case contracts have unique IDs and nonempty criteria; corpus hash matches README.
- An initial `bin/check-evals lint` invocation was rejected by argparse (exit 2). Corrected to the supported no-argument lint invocation above.

## Reviewed acceptance criteria

- Instruction, guided practice, retrieval, and assessment distinguished in root and tutor.
- Coherent explanation/worked examples allowed; preparatory exploration remains possible.
- Example transitions name changed assumptions, shared principle, purpose, and return.
- Generative independent questions may be batched without answer leakage.
- Feedback can leave a repair to the learner or teach a missing prerequisite; no universal tutoring strike count.
- Explicit no-quiz requests respected; no compulsory note/item at every short close.
- Independent explanation, application/transfer, and delayed retention have separate evidence and limits.
- Strict exam rules retained; no engine state, schema, grading records, or scheduler code edited.
- Evidence ledger no longer presents these papers as validation of the exact local playbook.
- Local Study Policy's existing grading and exam content preserved; teaching preferences added.

## Not established

No independent model runs, controlled baseline/candidate comparison, learner-outcome study, or measured improvement. No claim that this constitutes a comprehensive state-of-the-art literature review. The snapshot diff was reviewed; field-kit has no Git metadata, so no commit/PR was created. The full vault engine suite was not run for this documentation-only change.

## Candidate run — 2026-11-17

The 8 cases were run once under the current policy. Responses came from gemini-4-hydrogen (high); claude-opus-5.5 scored them. Result: 6 pass, 1 fail (novice-orientation: spatial prediction is not contrasted with forecasting), 1 with multi-turn follow-through unscored (productive-attempt). Details and limits are in `runs/2026-11-17-candidate/scores.md`. There was no baseline (the pre-edit snapshot is gone), so no improvement is established.
