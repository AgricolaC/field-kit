# ADR Template

Load this file when an architectural decision has settled and you are about to write the record.

## File naming

```
docs/adr/NNNN-<kebab-case-title>.md
```

`NNNN` is the next integer in the sequence (pad to four digits). Use `ls docs/adr/` to find the current highest.

---

## Record format

```markdown
# NNNN — <Title>

**Status:** Accepted | Superseded by ADR-MMMM | Deprecated

## Context

What forces are at play? What is the problem that made this decision necessary?
State facts only. No advocacy.

## Decision Drivers

- Driver 1
- Driver 2

## Considered Options

| Option | Pros | Cons |
|--------|------|------|
| A      |      |      |
| B      |      |      |

## Decision

**Chosen: Option A** — one-sentence rationale.

## Consequences

**Positive:** …
**Negative:** …
**Neutral:** …
```
