# Book-to-Skill Pipeline & Reading List

This registry tracks candidate books, research monographs, and foundational treatises slated for transformation into structured agent skills via the [writing-skills](../meta/skills/writing-skills/SKILL.md) pipeline.

---

## Status Key
- `[ ] Queued` — Identified and validated against operational criteria; waiting for source text ingestion or research synthesis. Must be tied to an active pursuit or a concrete failure trigger.
- `[*] Promoted` — Reached for and active in an enabled plugin under `plugins/<plugin>/skills/<slug>/`.
- `[x] Incorporated (Cannibalized)` — Core mechanisms extracted directly into active tools; standalone skill slug eliminated.
- `[x] Demoted (Course Notes / SRS)` — Academic literature redirected to Obsidian Vault curriculum notes and FSRS-5 retrieval practice.

---

## 1. AI-Driven Optimization & Human-AI Collaboration

### [*] Promoted: plugins/vault/skills/newport-slow-productivity/ — Slow Productivity: The Lost Art of Accomplishment Without Burnout — Cal Newport (2024)
- **Target Slug**: `plugins/vault/skills/newport-slow-productivity/`
- **Source Format**: Monograph Synthesis
- **Provenance**: Research Synthesis (`grounded: false`)
- **Fast Trigger**: When auditing project backlogs, evaluating developer velocity, or filtering AI-generated noise.
- **Key Frameworks**: The Three Principles (Do fewer things, Work at a natural pace, Obsess over quality); Anti-pseudo-productivity pull queues.
- **Operational Value**: Audit heuristic against hyperactive backlog bloating and synthetic busywork.

---

## 2. Meta-Learning, Deliberate Practice & Compounding Knowledge

### [*] Promoted: plugins/vault/skills/young-ultralearning/ — Ultralearning: Master Hard Skills, Outsmart the Competition — Scott H. Young (2019)
- **Target Slug**: `plugins/vault/skills/young-ultralearning/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Fast Trigger**: When designing self-directed syllabi, entering a new technical domain, or scoping an intense learning sprint.
- **Key Frameworks**: Metalearning Map (Concepts, Facts, Procedures); Principle of Directness; Drill & Overlearning.
- **Operational Value**: Generates structured, directness-first learning roadmaps.

### [*] Promoted: plugins/vault/skills/brown-make-it-stick/ — Make It Stick: The Science of Successful Learning — Peter C. Brown, Henry Roediger, Mark McDaniel (2014)
- **Target Slug**: `plugins/vault/skills/brown-make-it-stick/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Fast Trigger**: When designing retention systems, spaced repetition cards, or technical study routines.
- **Key Frameworks**: Desirable Difficulties; Interleaving vs. Blocking; Generation Effect.
- **Operational Value**: Powers interleaved retrieval schedules and active recall prompts in the vault.

### [*] Promoted: plugins/vault/skills/ahrens-smart-notes/ — How to Take Smart Notes — Sönke Ahrens (2017)
- **Target Slug**: `plugins/vault/skills/ahrens-smart-notes/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Fast Trigger**: When distilling papers, books, or technical documentation into compounding permanent notes.
- **Key Frameworks**: Note Taxonomy (Fleeting $\to$ Literature $\to$ Permanent $\to$ Structure); Bottom-Up Network Emergence.
- **Operational Value**: Rules for transforming raw research highlights into atomic evergreen claims.

### [*] Promoted: plugins/vault/skills/matuschak-tools-for-thought/ — Transformative Tools for Thought & Quantum Country — Andy Matuschak, Michael Nielsen (2019–2023)
- **Target Slug**: `plugins/vault/skills/matuschak-tools-for-thought/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Fast Trigger**: When designing interactive cognitive tools, authoring technical explanations, or building personal retention loops.
- **Key Frameworks**: The Mnemonic Medium; Working Memory as Substrate; Spatial & Narrative Intuition.
- **Operational Value**: Transforms research notes into embedded, auto-scheduled mnemonic cards for SRS vaults.

---

## 3. Systems Thinking, Motivation Architecture & Project Science

### [*] Promoted: plugins/vault/skills/meadows-systems-dynamics/ — Thinking in Systems: A Primer — Donella H. Meadows (2008)
- **Target Slug**: `plugins/vault/skills/meadows-systems-dynamics/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Fast Trigger**: When designing personal operating systems, debugging bottlenecks, or modeling multi-variable feedback loops.
- **Key Frameworks**: Stocks, Flows, and Delays; 12 Leverage Points; System Traps (Policy Resistance, Drift to Low Performance).
- **Operational Value**: Governs stock-and-flow capacity constraints in `00_Life_Atlas.md`.

### [*] Promoted: plugins/vault/skills/deci-ryan-self-determination/ — Self-Determination Theory: Basic Psychological Needs in Motivation, Development, and Wellness — Richard M. Ryan & Edward L. Deci (2017)
- **Target Slug**: `plugins/vault/skills/deci-ryan-self-determination/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Fast Trigger**: When designing productivity tracking systems, habit architectures, or evaluating motivation drops.
- **Key Frameworks**: Basic Psychological Needs (Autonomy, Competence, Relatedness); Organismic Integration Theory (OIT).
- **Operational Value**: Empirical guardrails against toxic gamification, surveillance metrics, and Goodhart-induced burnout.

### [*] Promoted: plugins/vault/skills/little-personal-projects/ — Personal Project Pursuit: Goals, Action, and Human Flourishing — Brian R. Little (2007) / Me, Myself, and Us (2014)
- **Target Slug**: `plugins/vault/skills/little-personal-projects/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Fast Trigger**: When structuring projects, resolving goal conflict in personal task backlogs, or auditing well-being vs. task commitments.
- **Key Frameworks**: Personal Projects Analysis (PPA); Cross-Impact Matrix; Action Hierarchy Calibration.
- **Operational Value**: Enforces the hard cap of $\le 5$ active focal projects in `00_Life_Atlas.md`.

---

## 4. Text-Based Language Acquisition & Romance Intercomprehension (Italian Focus)

*Context*: Associated with the Italian Reading Fluency pursuit in `00_Life_Atlas.md` (Holding Tank).

### [*] Promoted: plugins/polyglow/skills/eurocom-seven-sieves/ — EuroComRom — The Seven Sieves: How to Read All Romance Languages Right Away — Horst G. Klein, Tilbert D. Stegmann, William J. McCann (2002)
- **Target Slug**: `plugins/polyglow/skills/eurocom-seven-sieves/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Operational Value**: Algorithmic rules for instantly decoding Romance vocabulary via sound-shift correspondences.

### [*] Promoted: plugins/polyglow/skills/jensen-italiano-natura/ — L'Italiano Secondo il Metodo Natura — Arthur M. Jensen (1953)
- **Target Slug**: `plugins/polyglow/skills/jensen-italiano-natura/`
- **Provenance**: Grounded Extraction (`.scratch/ingest/sources/litaliano-metodo-natura.txt`)
- **Operational Value**: Structured 50-chapter reading ladder for inductive, zero-English Italian acquisition.

### [*] Promoted: plugins/polyglow/skills/nation-vocabulary-acquisition/ — Learning Vocabulary in Another Language — I.S.P. Nation (3rd ed. 2022)
- **Target Slug**: `plugins/polyglow/skills/nation-vocabulary-acquisition/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Operational Value**: Text profiling heuristics (98% lexical coverage threshold) and four-strand syllabus design.

### [*] Promoted: plugins/polyglow/skills/wyner-sentence-mining/ — Fluent Forever — Gabriel Wyner (2014) / Refold
- **Target Slug**: `plugins/polyglow/skills/wyner-sentence-mining/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Operational Value**: Digital sentence-mining pipeline (1T invariant) connecting e-readers and SRS cards.

### [*] Promoted: plugins/polyglow/skills/lomb-polyglot-reading/ — Polyglot: How I Learn Languages — KatÃ³ Lomb (1970)
- **Target Slug**: `plugins/polyglow/skills/lomb-polyglot-reading/`
- **Provenance**: Grounded Extraction (`.scratch/ingest/sources/kato-lomb-polyglot.pdf`)
- **Operational Value**: Active reading protocol balancing forward narrative momentum with linguistic pattern extraction.

### [*] Promoted: plugins/polyglow/skills/krashen-comprehensible-input/ — Principles and Practice in Second Language Acquisition — Stephen Krashen (1982)
- **Target Slug**: `plugins/polyglow/skills/krashen-comprehensible-input/`
- **Provenance**: Grounded Extraction (`.scratch/ingest/sources/krashen-principles-and-practice.pdf`)
- **Operational Value**: Guardrails against over-reliance on rote grammar drill in favor of high-volume comprehensible text ($i+1$).

---

## 5. Standardized Testing & Mathematical Axiomatics (GRE General Campaign)

*Context*: Directly backs the active GRE General Campaign in `00_Life_Atlas.md`.

### [*] Promoted: plugins/vault/skills/ets-math-invariants/ — GRE Math Review & Math Conventions — Educational Testing Service (2024)
- **Target Slug**: `plugins/vault/skills/ets-math-invariants/`
- **Provenance**: Grounded Extraction (`gre-math-conventions.pdf`, `gre-math-review.pdf`)
- **Fast Trigger**: When solving or verifying GRE Quantitative Reasoning problems to eliminate synthetic prep drift.
- **Key Frameworks**: Real domain invariant; negative integer factors; asymmetric negative rounding; topological geometric invariance; Pólya-Mahajan Zero-Defect Execution Protocol.

### [*] Promoted: plugins/vault/skills/ets-verbal-invariants/ — GRE Verbal Reasoning Measure & 2026–2027 Information Bulletin — Educational Testing Service (2024–2026)
- **Target Slug**: `plugins/vault/skills/ets-verbal-invariants/`
- **Provenance**: Grounded Extraction (`ets-official-gre-verbal-practice-questions-2014.pdf`, `gre-info-bulletin.pdf`)
- **Fast Trigger**: When solving Text Completion, Sentence Equivalence, or Reading Comprehension questions.
- **Key Frameworks**: Zero partial credit invariant; contextual fit over synonym matching; structural marker primacy.

### [*] Promoted: plugins/vault/skills/powerscore-verbal-logic/ — The GRE Verbal Reasoning Bible — David M. Killoran & Victoria Wood (PowerScore)
- **Target Slug**: `plugins/vault/skills/powerscore-verbal-logic/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Fast Trigger**: When analyzing complex Reading Comprehension arguments or identifying distractor traps.
- **Key Frameworks**: VIEWSTAMP reading grid; Assumption Negation Technique; Shell Game distractor detection.

### [*] Promoted: plugins/vault/skills/lewis-etymology-engine/ — Word Power Made Easy — Norman Lewis (1949)
- **Target Slug**: `plugins/vault/skills/lewis-etymology-engine/`
- **Provenance**: Grounded Extraction (`word-power-made-easy.pdf`, `word-power-made-easy.txt` — 47 Sessions)
- **Fast Trigger**: When decoding unfamiliar Greek and Latin roots in GRE Text Completion.
- **Key Frameworks**: Morphological compounding; semantic polarity decoupling; thematic clustering.

---

## 6. Cognitive Pedagogy & Frontier Research

### [*] Promoted: plugins/vault/skills/vygotsky-scaffolding/ — Mind in Society: The Development of Higher Psychological Processes — Lev Vygotsky (1978)
- **Target Slug**: `plugins/vault/skills/vygotsky-scaffolding/`
- **Provenance**: Research Synthesis (`grounded: false`)
- **Fast Trigger**: When coaching or learning new mathematical, linguistic, or engineering concepts in the vault.
- **Key Frameworks**: Zone of Proximal Development (ZPD); Dynamic Assistance Titration; Anti-Atrophy Invariant (never solve problems for the operator that fall within their active frontier).

### [ ] Queued: The Book of Why & Causality — Judea Pearl (2000 / 2018)
- **Target Slug**: `plugins/shelf/skills/pearl-causal-inference/`
- **Source Format**: [ ] Monograph Synthesis
- **Provenance**: [ ] Research Synthesis
- **Category**: Technical / Rigor
- **Conditional Trigger**: **DEFERRED per ADR 0015.** Triggers strictly upon an active flaky test deadlock, non-deterministic distributed bug, or causal attribution failure in this repository.
- **Operational Value**: Upgrades systematic debugging with causal DAGs, do-calculus interventions, and explicit confounder control.

---

## 7. Reassessed Academic Course Literature (Vault Course Notes & SRS)

The following texts were reassessed as reference academic literature rather than operational agent skills. In accordance with ADR 0013 and ADR 0015, they are redirected to the Obsidian Vault under `30_Academic Operations/PoliTO/` and `20_Concepts/` for course note synthesis and FSRS-5 retrieval cards:

1. **Apache Spark & Distributed Systems (Course: Distributed Architectures)**:
   - Matei Zaharia & Bill Chambers — *Spark: The Definitive Guide* (Dominates Karau & Karim)
   - Md. Rezaul Karim — *Advanced Analytics and Real-Time Data Processing in Apache Spark*
   - Tom White — *Hadoop: The Definitive Guide*
   - Holden Karau et al. — *Learning Spark*
   - Martin Kleppmann — *Designing Data-Intensive Applications (DDIA)*
2. **Mathematical & Statistical Methods for AI (Course: MSM4AI)**:
   - Dirk P. Kroese et al. — *Data Science and Machine Learning: Mathematical and Statistical Methods*
   - Shai Shalev-Shwartz & Shai Ben-David — *Understanding Machine Learning: From Theory to Algorithms*
   - Kevin P. Murphy — *Machine Learning: A Probabilistic Perspective*

---

## 8. Cannibalized Mechanisms Cross-Reference

Rather than creating speculative standalone skills, high-leverage invariants were cannibalized directly into existing active skills:

| Source Text / Author | Cannibalized Invariant / Mechanism | Target Active Skill |
|---|---|---|
| **Eugene Yan** (*LLM Systems*) | **The Eval Invariant**: Automated benchmarks before shipping prompt/skill changes | [`meta:writing-skills`](../meta/skills/writing-skills/SKILL.md) |
| **Michael Feathers** (*Legacy Code*) | **Untested Legacy Seams**: Characterization Tests (Pinning) and Sprout/Wrap recipes | [`craft:codebase-design`](../craft/skills/codebase-design/SKILL.md) |
| **John Ousterhout** (*Software Design*) | **Deep Modules**: Large implementation behind narrow interfaces | [`craft:codebase-design`](../craft/skills/codebase-design/SKILL.md) |
| **George Pólya** (*How to Solve It*) | **4-Stage Heuristic Execution**: Understand, Bound, Execute, Look Back | [`vault:ets-math-invariants`](../vault/skills/ets-math-invariants/SKILL.md) |
| **Sanjoy Mahajan** (*Street-Fighting Math*) | **Dimensional Sanity & Extreme Case Probing**: Order-of-magnitude and asymptotic checks | [`vault:ets-math-invariants`](../vault/skills/ets-math-invariants/SKILL.md) & [`science-math:uncertainty-and-units`](../science-math/skills/uncertainty-and-units/SKILL.md) |
| **Annie Duke & Philip Tetlock** | **Resulting Detector & Premortem**: Disentangle outcome luck from decision quality; explicit kill criteria | [`core:grilling`](../core/skills/grilling/SKILL.md) |
| **James C. Scott** (*Seeing Like a State*) | **The Mētis Guard**: Never refactor away local anomalies without discovering why they exist | [`core:grilling`](../core/skills/grilling/SKILL.md) |
| **Atul Gawande** (*Checklist Manifesto*) | **Pause Points & READ-DO vs. DO-CONFIRM**: Enforced pause points before completion | [`core:verification-before-completion`](../core/skills/verification-before-completion/SKILL.md) |
| **Richard W. Hamming** (*Art of Science*) | **The Hamming Question**: "What are the most important problems in your field, and why aren't you working on them?" | [`vault:pursuit-grill`](../vault/skills/pursuit-grill/SKILL.md) |
| **Kevin Houston** (*Think Like a Mathematician*) | **Proof & Verification Ladder**: Definition unpacking and proof strategy ordering | [`science-math:sympy`](../science-math/skills/sympy/SKILL.md) |
