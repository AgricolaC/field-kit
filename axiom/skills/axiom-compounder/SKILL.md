---
name: axiom-compounder
description: Use at the conclusion of any successful debugging session, validated proof, resolved architectural decision, or resolved ambiguity. Trigger when the user says "that worked", "perfect", "commit that", "save this", or any phrase signaling a hard-won insight has been reached. This skill archives the precise rule, reasoning, and artifact behind every breakthrough into a persistent learnings.md file. Insights not written down are lost forever.
---

# axiom-compounder — Knowledge Preservation Archivist

Core principle: A breakthrough that isn't archived is debt, not progress.

## Trigger Conditions

Run when any of the following occur:
- A bug is identified and fixed (especially silent/non-obvious ones)
- A mathematical formalization is approved
- An architectural decision is made and justified
- A data pipeline assumption is validated or corrected
- A hyperparameter, split strategy, or preprocessing rule is finalized
- The user says anything resembling: "that's it", "finally", "this is the right way", "save this"

## Extraction Protocol

Before writing anything, extract from the conversation:

1. **The Mistake or Question**: What was wrong, unclear, or unknown before this session?
2. **The Resolution**: What is the precise answer, fix, or decision?
3. **The Reasoning**: Why is this the correct approach? What makes alternatives wrong?
4. **The Generalized Rule**: State the takeaway as a rule that applies beyond this specific case
5. **The Artifact**: Code snippet, formula, or configuration that embodies the resolution
6. **Active Constraints**: Any constraints this resolution imposes on future work

If any of these six fields cannot be filled in, ask the user before writing. A partial entry is worse than no entry — it creates false confidence.

## Entry Format

Append entries to `learnings.md` in the project root using this exact structure:

```markdown
---

## [YYYY-MM-DD] | [Domain Tag] | [One-Line Title]

**Domain**: `[graph-ml | tda | pipeline | math | architecture | debugging | data]`
**Confidence**: `[validated | provisional | hypothesis]`
**Related Skills**: `[axiom-formalize | axiom-defend | axiom-falsify | none]`

### The Problem
[1-3 sentences: what was wrong, ambiguous, or unknown]

### The Resolution
[Precise answer or decision — no hedging]

### The Reasoning
[Why this is correct. What alternatives were considered and why they fail]

### The Generalized Rule
> [A single, portable rule stated in bold.]

### The Artifact
```python
# [Annotated code snippet, formula, or config]
```

### Constraints Imposed
- [Any future decisions this forecloses or constrains]

### Open Questions
- [Related questions this resolution surfaces but does not answer]
```

## File Management

**Default path**: `learnings.md` in the project root.

**On first write**: Check if the file exists. If not, create it with this header:
```markdown
# Research Learnings — Compounding Knowledge Base

> This file is append-only. Entries are never deleted, only superseded.
> To supersede an entry, add a new entry referencing the old date and marking it revised.

---
```

**Superseding old entries**: Never delete. Write a new entry with `**Supersedes**: [date]` and explain what changed and why.

## Quality Gate

Before finalizing:
- [ ] The Generalized Rule is portable — useful to a reader who never saw this session
- [ ] The Artifact compiles / is syntactically valid
- [ ] Confidence level is honest — "validated" only if empirically confirmed
- [ ] Open Questions are listed

## Output to User

After writing:
1. Confirmation: "Entry appended to `learnings.md`"
2. The Generalized Rule in isolation (repeat it so it's visible in chat)
3. Any Open Questions surfaced, flagged for follow-up
