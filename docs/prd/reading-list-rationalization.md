# PRD: Reading List Rationalization & Skill Deepening

**Status:** Accepted  
**Date:** 2026-09-15  
**Domain:** Ingestion & Skill Architecture  
**Companion ADRs:** [ADR 0012](../adr/0012-unified-life-operating-system.md), [ADR 0015](../adr/0015-cognitive-architecture-and-skill-pruning.md)

---

## 1. Context & Problem Statement

`plugins/ingest/skills/book-to-skill/reading-list.md` was created with 73 entries, of which 55 were marked `[ ] Queued` with pre-written invariants. This created significant architectural debt:
1. **Speculative Queue Bloat:** Most queued entries represented books without active focal pursuits in `00_Life_Atlas.md` (violating `AGENTS.md`: *"A skill leaves the shelf the first time you reach for it and find it missing. Never in advance"*).
2. **Category Errors & Canon Vanity:** Technical reference volumes (*DDIA*, *Systems Performance*, *Algorithm Design Manual*) and math/physics textbooks (*SICP*, Needham, Epstein) were queued as agent skills rather than reference literature or course notes.
3. **Unreachable Active Pursuit Skills:** Four skills written for the active GRE pursuit (`ets-math-invariants`, `ets-verbal-invariants`, `powerscore-verbal-logic`, `lewis-etymology-engine`) were placed in `plugins/shelf/`, which is switched off and therefore unreachable during active study.
4. **Missing Provenance Blocks:** Five promoted vault skills were missing mandatory `provenance:` YAML metadata blocks.

---

## 2. Invariants & Contract Specifications

- **INVARIANT 1 (Attention Budget):** No standalone skill slug shall be created for an isolated heuristic. High-leverage rules must be cannibalized directly into existing, active skills.
- **INVARIANT 2 (Active Pursuit Reachability):** Skills serving an active pursuit in `00_Life_Atlas.md` must live in an enabled plugin (`plugins/vault/`) with `disable-model-invocation: true` to avoid polluting the routed token budget.
- **INVARIANT 3 (Provenance Integrity):** Every skill derived from a text must explicitly state its `provenance.mode` (`grounded-extraction` or `research-synthesis`) and whether raw media was staged (`grounded: true|false`). Enforced by `bin/check-provenance`, which keys on the `**Author**` byline `ingest:book-to-skill` stamps into everything it generates, and fails a `grounded: true` whose staged path does not exist. Stated as prose alone this invariant had already decayed — see §1.4.
- **INVARIANT 4 (Zero-Speculation Reading List):** Only texts with a concrete, documented operational trigger tied to an active pursuit or verifiable defect mode may remain in `[ ] Queued` status.

---

## 3. Comprehensive 73-Entry Disposition

| Disposition | Count |
| :--- | :---: |
| Promoted Skills (Active in plugins/vault or polyglow) | 18 |
| Outright Cuts (Hacker canon, pop-AI, duplicates, ADR 0015) | 33 |
| Cannibalized & Incorporated into Existing Skills (No slug) | 9 |
| Reassessed to Obsidian Vault Course Notes & FSRS-5 Cards | 8 |
| Kept Queued (Judea Pearl — conditional on flaky test) | 1 |
| **Total** | **73** |

### 3.1 Promoted Skills (18)
- `vault:newport-slow-productivity`
- `vault:young-ultralearning`
- `vault:brown-make-it-stick`
- `vault:ahrens-smart-notes`
- `vault:matuschak-tools-for-thought`
- `polyglow:eurocom-seven-sieves`
- `polyglow:jensen-italiano-natura`
- `polyglow:nation-vocabulary-acquisition`
- `polyglow:wyner-sentence-mining`
- `polyglow:lomb-polyglot-reading`
- `polyglow:krashen-comprehensible-input`
- `vault:meadows-systems-dynamics`
- `vault:deci-ryan-self-determination`
- `vault:little-personal-projects`
- `vault:vygotsky-scaffolding`
- `vault:ets-math-invariants` *(Promoted from shelf)*
- `vault:ets-verbal-invariants` *(Promoted from shelf)*
- `vault:powerscore-verbal-logic` *(Promoted from shelf)*
- `vault:lewis-etymology-engine` *(Promoted from shelf)*

### 3.2 Cut Outright (33)
1. Ousterhout (*A Philosophy of Software Design*) — duplicate of `craft:improve-codebase-architecture`
2. Evans (*Domain-Driven Design*) — duplicate of `core:domain-modeling` + `craft:references/principles.md`
3. Shipper (*Thought Putty / Stylometry*) — duplicate of `craft:unslop`
4. Hoffman (*Superagency*) — duplicate of `core:swarm-orchestrator`
5. Woods (*The AI-Driven Leader*) — duplicate of `factory:interview` + `core:grilling`
6. Ericsson & Pool (*Peak*) — duplicate of `vault:young-ultralearning` + `vault:brown-make-it-stick`
7. Hermans (*The Programmer's Brain*) — duplicate of `core:action-first`
8. Aschenbrenner (*Situational Awareness*) — duplicate of `core:swarm-orchestrator` + worktrees
9. Krug (*Don't Make Me Think*) — duplicate of `design:design` (plugin off, no UI pursuit)
10. Norman (*The Design of Everyday Things*) — duplicate of `design:audit` (plugin off)
11. Amodei (*Machines of Loving Grace*) — zero decision rules
12. Braben (*Scientific Freedom*) — subsumed by Hamming
13. Karpathy (*The LLM OS & Vibe Coding*) — harness settled across ADRs 0012–0015
14. Forte (*Building a Second Brain*) — contradicts Vault's settled taxonomy (ADR 0012)
15. Stanley & Lehman (*Why Greatness Cannot Be Planned*) — contradicts `vault:little-personal-projects` cap
16. Mollick (*Co-Intelligence*) — pop-AI fluff; covered by `AGENTS.md` and `craft` playbooks (ADR 0021)
17. Fowler (*Refactoring*) — subsumed by `craft:improve-codebase-architecture` and AST tools
18. Nygard (*Release It!*) — enterprise cloud architecture mismatch for local CLI
19. Gregg (*Systems Performance*) — Linux eBPF kernel tracing mismatch for local Python/Bash
20. Skiena (*The Algorithm Design Manual*) — standard complexity classes in LLM base weights
21. Hoover & Oshineye (*Apprenticeship Patterns*) — 2009 junior dev career advice
22. Deutsch (*The Beginning of Infinity*) — epistemology; belongs in `20_Concepts/`
23. Needham (*Visual Differential Geometry*) — textbook; belongs in academic study notes
24. Tao (*There's More to Mathematics Than Rigour*) — 3-page blog post; belongs in `20_Concepts/`
25. Epstein (*Thinking Physics*) — conceptual physics riddles; zero operational relevance
26. SICP (*Structure and Interpretation of Computer Programs*) — hacker canon nostalgia
27. Hoffman & Klein (*Accelerated Expertise*) — duplicate of Section 15 CTA analysis
28. Klein (*Sources of Power*) — rejected in ADR 0015 (contradicts `exhaust-the-design-space`)
29. Sweller (*Cognitive Load Theory*) — rejected in ADR 0015 (covered by `core:action-first`)
30. Friston (*Active Inference*) — rejected in ADR 0015 (violates ban on hand-maintained numbers)
31. Argyris & Schön (*Organizational Learning*) — rejected in ADR 0015 (covered by `learnings.md`)
32. Bjork & Bjork (*Desirable Difficulties*) — 100% duplicate of `vault:brown-make-it-stick` and FSRS-5
33. Hofstadter (*Fluid Concepts*) — rejected in ADR 0015 (covered by `core:brainstorming`)
34. CoALA / ExpeL — rejected in ADR 0015 (covered by `shelf:task-observer` and `craft:code-review`)

### 3.3 Cannibalized & Incorporated into Active Skills (9)
1. **Eugene Yan (*LLM Patterns*)** $\to$ `meta:writing-skills`: Eval Invariant.
2. **Michael Feathers (*Legacy Code*)** $\to$ `craft:improve-codebase-architecture`: Characterization Tests & Sprout/Wrap.
3. **George Pólya (*How to Solve It*)** $\to$ `vault:ets-math-invariants`: 4-stage heuristic & extreme case checks.
4. **Sanjoy Mahajan (*Street-Fighting Math*)** $\to$ `vault:ets-math-invariants` & `rigor:defend`: Dimensional bounds & extreme cases.
5. **Annie Duke / Philip Tetlock (*Thinking in Bets / Superforecasting*)** $\to$ `core:grilling`: Resulting detector, premortem, kill criteria.
6. **Atul Gawande (*Checklist Manifesto*)** $\to$ `core:verification-before-completion`: Pause Points & READ-DO vs DO-CONFIRM.
7. **Kevin Houston (*Think Like a Mathematician*)** $\to$ `rigor:formalize`: Definition unpacking & proof ladder.
8. **Richard Hamming (*Art of Doing Science*)** $\to$ `vault:pursuit-grill`: The Hamming Question.
9. **James C. Scott (*Seeing Like a State*)** $\to$ `core:grilling` & `craft:improve-codebase-architecture`: Mētis Guard.

### 3.4 Reassessed to Vault Course Notes & SRS (8)
- Matei Zaharia — *Spark: The Definitive Guide*
- Md. Rezaul Karim — *Advanced Analytics in Apache Spark*
- Tom White — *Hadoop: The Definitive Guide*
- Holden Karau — *Learning Spark*
- Dirk P. Kroese — *Data Science and Machine Learning*
- Shai Shalev-Shwartz — *Understanding Machine Learning*
- Kevin P. Murphy — *Machine Learning: A Probabilistic Perspective*
- Martin Kleppmann — *Designing Data-Intensive Applications (DDIA)*

### 3.5 The Lone Survivor Kept Queued (1)
- Judea Pearl — *The Book of Why & Causality* (`pearl-causal-inference`): Deferred until an active flaky test deadlock occurs per ADR 0015.
