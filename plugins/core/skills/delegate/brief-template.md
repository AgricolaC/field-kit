# Delegation briefs

Pick the brief shape by role. Keep either under a page.

## Execution or extraction brief

Use for implementers, ingesters, and source-mapping researchers. A worker reads only this brief and the files it names, and writes only inside its write scope.

```
[plan:<slug>/<role>]

You are the <role> for plan <slug>. First read <absolute path to field-kit>/plugins/core/agents/<agent>.md and follow it.

Goal: <one or two sentences: what changes, and why>
Write scope: <paths you may change; "none" for read-only roles>
Read first: <files, ADRs, plan task, in reading order>
Skills to load: <skill names, or "none">
Done = `<one command whose output proves the task is done>`. Paste its full output in your report.
Report file: <repo>/.sdd/<slug>/<role>-report.md
Board: append findings and questions with `<field-kit>/plugins/core/skills/delegate/scripts/board docs/plans/<slug>.md <role> "<message>"`.
```

For a source-mapping researcher, replace Write scope and Done with the question, its bounds and the inclusion criteria. For an ingester, name the sources, the output folder and the output schema.

## Judgment or adversarial brief

Use for reviewers and reasoning-over-evidence researchers. Give raw inputs, not coordinator conclusions, hypotheses, or a checklist of what to look for. A stronger model must be free to question the plan, the brief, and the problem framing.

```
[plan:<slug>/<role>]

You are the <role> for plan <slug>. First read <absolute path to field-kit>/plugins/core/agents/<agent>.md and follow it.

Problem: <the user's original goal, request, or problem statement, unedited>
Artifacts: <diff file or BASE..HEAD, specs, ADRs, plan, implementer report>
Authority: read-only. Inspect any file, caller, test, or spec in the repo needed to judge the work and its framing.
Skills to load: <skill names, or "none">
Output: <report or review log path>
Board: append findings and questions with `<field-kit>/plugins/core/skills/delegate/scripts/board docs/plans/<slug>.md <role> "<message>"`.
```

For a reasoning-over-evidence researcher, replace Artifacts with the question, the checked evidence sources, and any inclusion bounds, without locking the conclusion or blocking framing critique.
