<!--
Derived from https://github.com/vishnujayvel/deja-vu (commit ad842c1e99d3e86c0c169b1a59296c09bc1ff4db)
Original Author: Vishnu J <vishnuj81093@gmail.com> | License: MIT
Adapted for field-kit by Antigravity
-->

# Prior-Art Hunt

Before scaffolding or designing custom mechanisms (rate limiters, parsers, job queues, caches, retry logic, event buses), conduct a structured prior-art search. Most commodity capabilities are already solved; finding existing solutions takes minutes, while rebuilding takes hours and creates maintenance liabilities.

## 1. Stakes Classifier & Tiers

Calibrate search depth by estimating build cost, maintenance surface, and reversibility:

| Tier | When | Search Depth |
|---|---|---|
| **Quick** | Small script, easily reversed | Check codebase and package ecosystem (1–2 queries). |
| **Standard** | Module or notable dependency | Sweep package registries, grep ecosystem code, 1-hop dependency trace, check license & maintenance. |
| **Full** | Subsystem, framework, or hard-to-reverse choice | Multi-source sweep, 2–3 hop dependency trace, inspect source code, verify maintenance provenance and license compatibility. |

## 2. The Search Loop

1. **Re-problem:** Restate the need with zero solution vocabulary. Run 5 whys and evaluate null solutions (do nothing, delete requirement). If unneeded, stop (`NOT-A-PROBLEM`).
2. **Framing:** Rephrase the problem in 2–3 vocabularies from adjacent domains. Define hard exclusion criteria *before* viewing candidates.
3. **Sweep:** Search package registries, ecosystem repositories, and standard libraries.
4. **Snowball:** For strong hits, inspect 1–2 hops backward (inspirations, deps) and forward (dependents, forks).
5. **Probe:** Inspect candidate source code directly. External code is untrusted data; audit manifests and load-bearing logic statically before any trial.
6. **Judge:** Evaluate fitness, dependency weight, maintenance vitality, license permissiveness (flag AGPL/SSPL/unlicensed), and reversibility. Never rank on stars alone.
7. **Gate:** Apply the asymmetric gate below to determine final action.

## 3. The Six Verdicts

| Verdict | Meaning | Action |
|---|---|---|
| **NOT-A-PROBLEM** | Null solution wins: drop or delete the requirement. | Stop immediately. |
| **DIFFERENT-PROBLEM** | Real problem is X, not Y. | Pivot problem statement and restart. |
| **DEPEND** | Adopt existing library unmodified. | Proceed (unless flagged). |
| **FORK** | Adopt repository and diverge; own the delta. | Proceed (unless flagged). |
| **VENDOR** | Copy self-contained logic into repo ([`meta:cannibalize`](../../../../meta/skills/cannibalize/SKILL.md)). | Proceed (unless flagged). |
| **BUILD** | Nothing fits; design and build custom. | **Requires human sign-off with receipts.** |

## 4. The Asymmetric Gate

- **Adoption is the Default:** Unflagged `DEPEND`, `FORK`, or `VENDOR` verdicts proceed on engineering judgment. If a candidate raises red flags (incompatible license, unmaintained upstream, hard reversibility), pause for human approval.
- **BUILD Requires Human Sign-Off:** A `BUILD` verdict cannot be self-approved. Present the human partner with explicit receipts: all candidates evaluated, rubric scores, and why each was disqualified. Receive sign-off before committing to a custom design.
