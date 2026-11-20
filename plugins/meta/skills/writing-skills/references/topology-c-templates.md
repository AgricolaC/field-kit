# Topology C Scaffolding Templates

Authoritative templates for scaffolding progressive-disclosure deep modules under Topology C.

---

## 1. Root `SKILL.md` Template ($\le 150$ Lines)

````markdown
---
name: domain-slug
description: "High-level capability description AND specific trigger phrases."
disable-model-invocation: true  # Required if placed in plugins/shelf/
provenance:
  mode: grounded-extraction      # or research-synthesis
  grounded: true                 # or false
  source: path/to/source.pdf     # or bibliographic citation
---

# Domain Title

High-level domain summary and core operating philosophy.

**Author**: Author Name (Year)

---

## The Iron Law / Core Invariant

```
CORE INVARIANT IN ALL-CAPS
```

---

## Fast Decision Router

| Situation / Task | Action / Strategy | Reference Module |
|---|---|---|
| Situation A | Action A | [`cheatsheet.md`](cheatsheet.md) |
| Situation B | Action B | [`patterns.md`](patterns.md) |
| Ambiguous Terminology | Disambiguation | [`glossary.md`](glossary.md) |
| Deep Theory / Edge Cases | Theoretical derivation | [`references/theory.md`](references/theory.md) |

---

## Primary Execution Lifecycle

### 1. Step One
Instructions for step one.

### 2. Step Two
Instructions for step two.

---

## Key Invariants

1. **Invariant 1:** Non-negotiable constraint.
2. **Invariant 2:** Non-negotiable constraint.
````

---

## 2. `cheatsheet.md` Template (Judgment Heuristics)

```markdown
# Domain Cheatsheet & Decision Matrix

One-page fast reference for rapid heuristics, tabular lookups, and judgment rules.

---

## Decision Matrix

| Context / State | Rule | Priority |
|---|---|---|
| Condition 1 | Action 1 | High |
| Condition 2 | Action 2 | Medium |

---

## Flag & Parameter Reference

| Flag / Option | Type | Default | Operational Effect |
|---|---|---|---|
| `--mode` | string | `text` | Extraction pipeline selector |

---

## Quick Diagnostic Checklist

- [ ] Checkpoint 1: Verified state before mutation.
- [ ] Checkpoint 2: Validated boundaries and exit codes.
```

---

## 3. `patterns.md` Template (Implementation Recipes)

````markdown
# Domain Implementation Patterns

Concrete, copy-pasteable recipes and code patterns for executing domain workflows.

---

## Pattern 1: Standard Implementation

```typescript
// Concrete code example
export function executeStandardFlow(): void {
  // Implementation
}
```

---

## Pattern 2: Edge-Case Handling

```typescript
// Concrete edge-case handler
export function handleBoundaryCondition(): void {
  // Implementation
}
```
````

---

## 4. `glossary.md` Template (Terms & Anti-Synonyms)

```markdown
# Domain Glossary & Anti-Synonyms

Canonical definitions, mathematical formulas, and terminology boundaries.

---

## Canonical Terms

- **Canonical Term 1**: Exact operational definition.
- **Canonical Term 2**: Exact operational definition.

---

## Anti-Synonyms (Terms to Avoid)

| Confused Term | Preferred Canonical Term | Reason for Distinction |
|---|---|---|
| *Loose Term* | **Exact Term** | Avoids semantic drift |
```
