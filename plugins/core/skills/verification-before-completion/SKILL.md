---
name: verification-before-completion
description: "When completing any task, before claiming success, requiring terminal proof."
---

# Verification Before Completion

Evidence before claims, always.

```
NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE
```

If you have not executed the verification command in the current turn trajectory, you cannot declare a task passed or complete.

---

## The Gate Function

BEFORE claiming status, closing a task, or reporting completion:

1. **IDENTIFY:** What exact command or test proves this claim?
2. **RUN:** Execute the complete verification command freshly.
3. **READ:** Inspect output, verify exit code 0, confirm zero failures.
4. **VERIFY:** Does the output unambiguously satisfy the acceptance criteria?
   - If NO: Report actual state with terminal evidence.
   - If YES: State completion WITH the fresh terminal proof.
5. **ONLY THEN:** Transition task to completed.

---

## Pause Points & Mechanics (Atul Gawande)

- **READ-DO (Procedural Recipe):** Enforce during destructive or irreversible operations (schema migrations, file deletions, git pushes). Read each step, execute it, and confirm before proceeding.
- **DO-CONFIRM (Verification Pause Point):** For standard execution, work fluently through implementation, then freeze forward motion at the completion boundary to mechanically verify each contract against terminal output.
- **The Pause Point Mandate:** Every task has a non-bypassable pause point before user presentation. Forward execution stops completely until fresh terminal verification evidence is captured.

---

## Verification Requirements

| Claim | Required Evidence | Insufficient |
|---|---|---|
| Tests pass | Test runner output: 0 failures, exit 0 | Previous run, "should pass" |
| Linter clean | Linter output: 0 errors, exit 0 | Partial check, extrapolation |
| Build succeeds | Build command: exit 0 | Linter passing, code compiles locally |
| Bug fixed | Reproduction test passes cleanly | Code changed without repro test |
| Regression test works | Red-green cycle verified (failed before fix) | Test passes once post-fix |
| Requirements met | Line-by-line acceptance checklist verified | Tests passing |

---

## Standard Patterns

- **Tests:** Run full suite $\to$ observe exit 0 and zero failures $\to$ report result.
- **Build:** Run build command $\to$ observe exit 0 $\to$ report clean build.
- **Agent Delegation:** Inspect VCS diff $\to$ run verification test $\to$ report actual state. Never trust an agent's self-reported "success" without diff and test proof.
