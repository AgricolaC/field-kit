---
name: code-archaeology
description: "Investigate historical intent behind legacy code via Git blame, commits, and PR discussions."
disable-model-invocation: true
---

# Code Archaeology

Investigate the historical intent and motivating forces behind existing code. Why was it written this way? What edge cases, PR debates, or regressions shaped the implementation?

Complementary to `craft:how` (which explains current runtime mechanics) and `craft:research` (which settles external factual and empirical questions). `code-archaeology` reconstructs the internal historical paper trail.

---

## Operating Posture

1. **Evidence before narrative**: Collect the primary records first (blame, diff, PR body, review comments). Never invent a plausible intent and recruit evidence to fit it.
2. **Precision over paraphrase**: Quote the PR author, commit message, or review thread verbatim with citations.
3. **No shortcut by code-reading**: The code shows what it does, rarely why it was built that way. Resist inferring motivation purely from code structure.
4. **Document the gaps**: If a commit message is cryptic or a PR discussion is absent, declare it as an explicit gap.

---

## Step 1: Establish the Code Anchor

Before making claims about intent, anchor the investigation in concrete version control records.

```bash
# 1. Blame target lines to find the last-touch commits
git blame -L <start>,<end> <file>

# 2. Trace full file history through renames with patches
git log --follow -p -L <start>,<end>:<file>

# 3. Inspect the last 15 commits touching the file
git log --oneline -15 -- <file>

# 4. View commit message and PR reference for a specific hash
git log -1 --format=%B <commit-hash>
```

If a commit links to a GitHub PR (e.g. `(#123)` or a merge commit), fetch the full PR context using `gh`:

```bash
gh pr view <number> --json title,body,author,createdAt,mergedAt,comments,reviews
```

---

## Step 2: Separate Evidence from Inference

Structure findings into three distinct epistemic categories:

1. **Direct Evidence (What We Found)**:
   - Claims supported by explicit written records (commit bodies, PR descriptions, inline comments, issue links).
   - Format: Quote the source verbatim, citing the commit hash or PR number.
2. **Reasonable Inferences (What We Deduce)**:
   - Deductions supported by timing, structural co-changes, or test assertions.
   - Format: State the inference chain explicitly using hedged language ("appears to", "likely", "suggests"). Never present deduction as primary fact.
3. **Unanswered Gaps (What We Do Not Know)**:
   - Explicitly list what the historical record fails to answer (e.g., why a specific magic number was chosen if no PR comment mentions it).

---

## Output Format

Present the findings in this structure:

### The Target
File path, line range, and symbol under investigation.

### Direct Historical Evidence
- `commit <hash>` ([date]): Verbatim excerpt explaining the change.
- `PR #<number>` ([author]): Problem statement, review discussion, or rejected alternative.

### Reasonable Inferences
- Inference supported by commit co-occurrences or test cases added alongside the change.

### Gaps & Null Results
- Questions the git history does not settle.

### Architectural Constraints
If this investigation precedes refactoring or replacement, summarize findings into:
- **Preserve**: Invariants or edge cases explicitly protected by the historical change.
- **Change**: Assumptions in the original PR that are now obsolete.
- **Avoid**: Traps or regressions discovered during the original implementation.
