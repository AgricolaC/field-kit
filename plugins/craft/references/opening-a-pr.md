# Opening a PR Standards

Guidelines for authoring clear, reviewer-friendly Git commits and Pull Request descriptions.

---

## 1. Commit Hygiene (Conventional Commits)

Format commit messages using the standard conventional commit format:
```
<type>(<scope>): <subject in imperative present tense>
```

- **Allowed types**:
  - `feat`: A new user-facing or API capability.
  - `fix`: A defect correction backed by evidence or a test.
  - `refactor`: Structural rewrite preserving observable behavior.
  - `test`: Adding or correcting tests with no production code change.
  - `docs`: Documentation, ADRs, specs, or instruction changes.
  - `chore`: Dependency updates, build script adjustments, or tooling maintenance.
- **Rules**:
  - Keep the subject line under 72 characters.
  - Use the imperative mood ("add", "fix", "refactor", not "added" or "fixing").
  - Do not end the subject line with a period.

---

## 2. Pull Request Description Schema

Every PR must structure its body around five essential sections:

```markdown
## Why
Explain the context, problem statement, or bug symptom that motivated this change. Link to relevant issues or ADRs.

## Scope
Enumerate what was added, changed, or deleted. Keep this to bullet points covering observable effects.

## Tradeoffs & Decisions
Document design decisions, rejected alternatives, or constraints that shaped the implementation.

## Blast Radius
Identify any potential regressions, migration requirements, configuration impacts, or dependent subsystems affected by this change.

## Verification
Provide reproducible proof that the change works:
- Test commands executed and terminal output summary.
- Reproduction steps verifying the fix or feature.
- Edge cases verified.
```

---

## Branch Completion & Conflict Resolution

Run `bin/finish-branch` to verify, rebase, and conclude feature branches cleanly.
When merge or rebase conflicts occur, enforce the **Dual-Intent Audit** invariant:
Before resolving any conflict hunk, run `git log --merge -p <file>` to inspect both branches' commit messages and design intent.
Preserve the core invariants of both incoming and destination branches rather than blindly taking `--ours` or `--theirs`.
Always verify the integrated test suite passes before staging and concluding the branch.

