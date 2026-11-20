---
name: research
description: "Settle factual, API, standard, or empirical questions against primary sources with a graded evidence ledger."
---

# Primary-Source Research Protocol

Research ends in a **decision that survives an adversary holding the same sources**. Find the ground truth, quote it, grade it, and name where it ran out.

The failure this exists to prevent is not ignorance. It is a confident answer assembled from summaries of summaries, wearing citations nobody re-opened.

---

## 1. Name the decision before searching

Write these first, into the artifact:

- **The decision.** "Do we build X on Y?" rather than "research Y."
- **The load-bearing claims.** The two to five where flipping the answer flips the decision. Everything else is background and gets no budget.
- **The settling evidence.** Per claim, the source that would end the argument. Naming it before you look is what stops you accepting the first plausible page.

If no finding could change the decision, say so and stop. That is a complete result.

---

## 2. Ground truth is domain-specific

**Tier 1** is the artifact that *is* the fact. **Tier 2** is an accountable party describing Tier 1. **Tier 3** is everyone else, and exists for vocabulary: it hands you the term of art to search with, never the answer to report.

| Domain | Tier 1 (the fact itself) | Tier 2 (accountable) | Tier 3 trap |
|---|---|---|---|
| Software behavior | Installed source, the test suite, a probe you ran | Maintainer docs, changelog, the merged PR | Tutorial written against an old major |
| Protocols and web | RFC, W3C/WHATWG text, reference implementation | MDN, working-group minutes | "Supported everywhere" |
| Empirical science | Methods and results, preregistration, released data | Systematic review, meta-analysis, replication | Press release, abstract-only reading |
| Medicine and health | Trial report, Cochrane review, regulator label | Guideline body (NICE, USPSTF, WHO) | Observational study reported as cause |
| Law and regulation | Statute, regulation, filed opinion, the docket | Regulator guidance, agency FAQ | Law-firm summary standing in for the rule |
| Standards and exams | The issuing body's own specification | Official material from that body | Third-party prep guessing the format |
| Markets and vendors | Filing, price list, contract, a benchmark you ran | Vendor docs, a dated quote | Vendor's comparison against its rivals |
| History and provenance | The primary record: commit, archive, minutes, original text | Scholarly edition, annotated archive | Aggregated retelling |

- **Interest discounts tier.** A party is Tier 2 about its own thing and Tier 3 about its rivals.
- **When no document holds the fact, make one.** Run the probe, the query, the minimal experiment; record command, environment, and raw output. A reproducible result you generated is Tier 1. Reach for `craft:prototype` when it needs building.

Entry points per domain (registries, dockets, preprint servers, archives) are in [`references/source-map.md`](references/source-map.md).

---

## 3. Search until saturation

**Decompose, then fan out (with human approval).** When investigating multiple load-bearing claims, formulate a **Sub-Agent Research Plan** (one subagent per load-bearing claim, subjects disjoint, each returning evidence rather than prose: quote, locator, version, date; mechanics live in `core:delegate`, with `researcher` workers). Its first spawn puts the plan to the user for approval. If unapproved, or for narrow single claims, conduct research directly and sequentially within the main agent session without fan-out.

**Search in the source's own vocabulary.** Harvest the term of art from Tier 3, then drop Tier 3. Chase citations in both directions: what the source cites, and what has cited it since: that is where the correction, the retraction, and the newer edition live.

**Saturation is the stopping rule.** Stop when fresh sources return only what you already hold *and* every load-bearing claim carries a grade. Earlier is a guess. Later spends the budget on background.

---

## 4. Grade every load-bearing claim

One letter, written beside the claim:

- **A (Direct).** You opened the Tier 1 artifact at a pinned version and quoted it.
- **B (Accountable).** Tier 2, from the party answerable for the thing.
- **C (Corroborated).** Independent Tier 3 sources agreeing, nothing better reachable. Independent means not sharing an upstream.
- **D (Inferred).** Your reasoning over A, B, or C. Legitimate, and it never wears a citation.
- **U (Unresolved).** You looked, and nothing you reached settles it.

**A load-bearing claim rides on A or B, or the recommendation says out loud that it does not.**

**U is a finding.** Paywalled, undocumented, genuinely contested: write it, name what would resolve it, and let the decision route around it. A confident C standing where an honest U belongs is the most expensive thing this protocol prevents.

**Contradiction is reported, never averaged.** Both sources, both grades, and the test that would discriminate between them.

**Every citation carries its clock.** Version, edition, amendment date, or quote date of the thing, plus the date you read it. A claim about software with no version attached is not yet a claim.

---

## 5. Verify the citations before writing the recommendation

Re-open every one. Confirm the locator resolves, the quote is byte-identical, and the surrounding context still supports the reading.

Every quote is pasted from a source open in front of you. A quote reconstructed from memory is fabricated evidence, including on the occasions it turns out correct. A locator you did not resolve is not a citation: resolve it or delete it.

---

## 6. The artifact

Author research findings using the schema in [`references/template.md`](references/template.md).
Persistent architectural research goes to `docs/research/<YYYY-MM-DD>_<slug>.md`; transient investigation goes to `.scratch/research_<slug>.md`. A section with nothing in it is deleted, not filled.

---

## 7. Hand off

- The claim rests on a paper, proof, or benchmark → `research:peer-review` for soundness and baselines.
- The blocker is theory, bias, or inference validity rather than fact → `research:peer-review` (`references/validity-and-bias.md`).
- The decision is ready to record → cross-reference the artifact from the ADR (`docs/adr/`), PRD, or idea record that consumes it.
