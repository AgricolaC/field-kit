---
name: wait-what
description: "When an explanation or plan did not land clearly and needs plain-language git truth."
---

# Reality-Check & Re-Pitch Protocol

## Overview

Activate this protocol when intent is ambiguous, communication diverges, or the working mental model needs recalibration against current codebase reality.

---

## 1. Ground Truth Triangulation

Pause active file edits and measure filesystem state with read-only inspection commands:

1. **Inspect Working Tree**:
   ```bash
   git status --short
   git diff --stat HEAD
   ```
2. **Inspect Compiler & Test Diagnostics**: Examine exact terminal diagnostics, exit codes, and test assertions.

---

## 2. The 3-Part Triangulation Report

Present a concise comparison table to re-anchor alignment:

```markdown
### Reality Check

| Dimension | Observation |
|---|---|
| **Mental Model (Intent)** | What was assumed to be the goal or current state. |
| **Ground Truth (Filesystem/Git)** | What `git diff`, AST, and test execution actually report. |
| **The Discrepancy** | The specific ambiguity or technical divergence to resolve. |
```

---

## 3. Simplified Technical English (ASD-STE100) Re-Pitch

1. **Concise Language**:
   - Keep sentences short ($\le 20$ words) and active.
   - Use standard domain terms from `CONTEXT.md`.
   - **If a term is not in `CONTEXT.md`, do not use it.** Show the thing instead.
     Write `tdd-builder` and `tdd_builder`, not "kebab-case" and "snake_case".
     Jargon is what this protocol exists to remove, so it may not appear here.
   - Name the tool that broke, not the category it belongs to.
   - Keep the entire explanation under 150 words.
2. **Actionable Decision Frontier**:
   - Present exactly **one** targeted question with explicit choices and a recommended default to advance progress.
