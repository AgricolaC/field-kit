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

Lead with the problem that motivated the change, not an implementation inventory of touched functions. For routine PRs, a concise problem statement, solution summary, and verification proof are enough. For larger or architectural PRs, structure the body around five sections:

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

### Pre-Submission & Rate-Limit Rules

- Check whether a PR for the branch already exists and review the diff against `origin/<base>` before opening.
- Scan the title, body, quotes, and attachments for secrets or private machine details before submission.
- If `gh pr create` fails due to GitHub GraphQL rate limits, fall back to REST (`gh api repos/<owner>/<repo>/pulls -f title=... -f head=... -f base=... -F body=@<file>`).

---

## 3. Agent-Authored GitHub Comments

Prefix every comment, inline reply, or review dismissal posted on the user's behalf with a GitHub note callout carrying the verified public model name (or harness name if model identity is unavailable; never guess):

```markdown
> [!NOTE]
> 🤖 **<model> responding on behalf of <user>**

Actual comment starts here.
```

- Apply this header to top-level PR comments, inline review replies, and written rationales before resolving threads. Do not add it to PR descriptions or commit messages.
- Lead with the conclusion, cite code or check output, and separate verified facts from judgment.
- Verify GitHub returned the comment URL before resolving a review thread.

<!--
# ---------------------------------------------------------------
# VENDORED: Adapted from `t3dotgg/tstack`; re-derive rather than patching blindly.
#   Source:    https://github.com/t3dotgg/tstack
#   Path:      skills/file-pr/SKILL.md, skills/leaving-pr-comments/SKILL.md
#   Commit:    11e37a74d0a6868c121cd0910ab2b3bd9873b92a  (2026-11-11)
#   Author:    Theo Browne
#   License:   MIT
#   Adapted:   plugins/craft/references/opening-a-pr.md: problem-first PR framing, secret scan, REST rate-limit fallback, and agent comment attribution
#   Deviation: 37 lines: merged into field-kit's existing PR reference without auto-merge or model footer mandate on descriptions
# ---------------------------------------------------------------
-->

---

## Branch Completion & Conflict Resolution

Run `bin/finish-branch` to verify, rebase, and conclude feature branches cleanly.
When merge or rebase conflicts occur, enforce the **Dual-Intent Audit** invariant:
Before resolving any conflict hunk, run `git log --merge -p <file>` to inspect both branches' commit messages and design intent.
Preserve the core invariants of both incoming and destination branches rather than blindly taking `--ours` or `--theirs`.
Always verify the integrated test suite passes before staging and concluding the branch.

