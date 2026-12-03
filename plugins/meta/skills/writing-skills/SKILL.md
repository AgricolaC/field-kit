---
name: writing-skills
description: "Author, ingest, edit, review or merge agent skills, from an observed failure, a book, a codebase or a spec."
---

# Writing Skills

A skill earns its place when it changes what an agent does. Every change answers named evidence: a session that went wrong, a repeated user correction, a batch-review verdict, or a spec. Ad-hoc live baseline sub-agent spawns remain banned ([ADR-0032](../../../../docs/adr/0032-global-rules-and-delegation-protocol.md), decision 7); empirical A/B validation uses frozen Harbor tasks via `fk-run bin fk-eval ablation` ([ADR-0036](../../../../docs/adr/0036-cannibalized-holistic-eval-engine-and-eval-gated-trim.md)).

Folder anatomy and frontmatter: [`references/skill-anatomy.md`](references/skill-anatomy.md). Context budgets and progressive disclosure: [`references/context-economics.md`](references/context-economics.md). Scaffolding templates: [`references/topology-c-templates.md`](references/topology-c-templates.md).

## The review rubric

Ask these of every new or existing skill (the same questions as the batch reviews in AGENTS.md):

1. Does it tell the model something it does not already know?
2. Is any part mechanically checkable, and so belongs in a script?
3. Does it overlap or conflict with another skill?
4. Who reads it, the coordinator or a worker on a cheaper model, and is it written for that reader?

Verdict: keep, trim, merge, script or delete. `meta:plugin-review --layers usage` shows how often each skill was actually invoked.

## Rules

1. **Scripts over prose.** A rule a script can check becomes a script (`bin/`, `scripts/`) with a test, and the skill calls it in one line.
2. **No excuse tables.** No `| Excuse | Reality |` lecturing. A failure is answered by a script, a one-to-three-line rule, or a schema.
3. **Root `SKILL.md` stays at or under 150 lines.** Details go to sibling references. `bin/check-provenance` checks the limit and links.
4. **New skills start in the shelf** (`plugins/shelf/skills/<slug>/`, `disable-model-invocation: true`) until the user promotes them.
5. **A routing change carries a routing case** in `evals/routing/` (`bin/check-evals`).
6. **Text for agents follows `craft:unslop`'s agent rules:** one instruction per line, the condition before the action, no hedging. Run `bin/check-prose`.

## Where the material comes from

| Source | Playbook |
|---|---|
| An observed failure, a repeated correction, a review verdict, or a spec or RFC | [`references/pipeline-evidence.md`](references/pipeline-evidence.md) |
| A book, paper or long PDF | [`references/pipeline-literature.md`](references/pipeline-literature.md) |
| An external codebase | [`references/pipeline-codebase.md`](references/pipeline-codebase.md), with `meta:cannibalize` for the extraction |
| Several skills that overlap | [`references/pipeline-merge.md`](references/pipeline-merge.md) |

Untrusted input (books, repos, web pages) is sanitized first: [`references/source-hygiene.md`](references/source-hygiene.md).

## Editing an existing skill

1. Name the evidence for the change. No evidence, no edit.
2. For behavioral skills, stress-test against realistic pressure scenarios (using frozen Harbor fixtures via `fk-run bin fk-eval ablation` when measuring ROI per ADR-0036), record observed failure modes, and add concise rules targeting only observed gaps.
3. Change only what the evidence calls for. Compression and deepening techniques: [`references/editing-and-refactoring.md`](references/editing-and-refactoring.md).
4. Verify:
   ```bash
   fk-run bin check-manifests && fk-run bin check-provenance && fk-run bin check-agent-rules && fk-run bin check-prose
   ```
   Add `bin/check-evals` when the description changed.

<!-- VENDORED: Adapted from `obra/superpowers` @ 22f0b463e7a5 (2026-11-03, MIT): pressure-testing workflow. -->
