# Research Artifact Template

Use this schema when writing research reports. Persistent architectural research goes to `docs/research/<YYYY-MM-DD>_<slug>.md`. Transient task investigation goes to `.scratch/research_<slug>.md`. A section with nothing in it is deleted, not filled.

```markdown
---
question: <the decision this settles>
date: <YYYY-MM-DD>
verdict: <one line, or "unresolved">
evidence-floor: <weakest grade carried by any load-bearing claim>
---

# Investigation: <title>

## Verdict
Two or three sentences answering the decision, naming the weakest link.

## Load-bearing claims
| Claim | Grade | Source |
|---|---|---|
| <claim> | A | <locator> |

## Evidence

### 1. <claim>
- **Source**: <name>, <URL or path#L10-L30>, version <x.y.z>, read <YYYY-MM-DD>
- **Verbatim**:
  ```
  exact text or code from the source
  ```
- **Analysis**: what it implies for the decision. Inference past the quote is marked D.

## Unresolved
What stayed U, and what would resolve it.

## Contradictions
Source, counter-source, and the discriminating test.

## Recommendation
The concrete next action, and what to revisit if the weakest claim flips.
```
