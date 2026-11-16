# Worker brief

Fill every line. A worker reads only this brief and the files it names, so a gap here is a guess there. Keep it under a page.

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

For a researcher, replace Write scope and Done with the question, its bounds and the inclusion criteria. For an ingester, name the sources, the output folder and the output schema.
