# Manual Dispatch — Without SDD

Load this when invoking `craft:code-review` directly (not via `core:swarm-orchestrator`). The orchestrator's `scripts/review-package` replaces all of this automatically.

## Pin the commit range

```bash
BASE_SHA=$(git merge-base main HEAD)   # or origin/main, or a prior task SHA
HEAD_SHA=$(git rev-parse HEAD)
git log ${BASE_SHA}..${HEAD_SHA} --oneline
```

## Build the reviewer's diff file

```bash
git diff --stat ${BASE_SHA}..${HEAD_SHA} > /tmp/review-stat.txt
git diff -U10 ${BASE_SHA}..${HEAD_SHA} >> /tmp/review-stat.txt
```

Pass the file path to the reviewer subagent. Never paste the diff inline — it enters your context and stays there.

## Isolate reviewer context

Hand the reviewer only:
- The diff file path above
- A brief description of what was implemented
- The originating specification path (`docs/prd/`, or plan task)
- Coding standards references (`learnings.md`, `CONTEXT.md`)
- The `REVIEW.md` rubric if present (see Phase 2 — read it and supply its overrides)

Never hand the reviewer your conversational session history.

## REVIEW.md

Inspect the repository root for `REVIEW.md`. If present, read it and supply its rubric:
- Specified evaluation passes.
- Severity thresholds overriding the BLOCK/ADVISE defaults.
- Exclusions (generated files, lockfiles, linter duplications).
- Nit cap.

Where no `REVIEW.md` exists, use the two-axis defaults in the main SKILL.md.
