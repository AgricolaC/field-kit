# Playbook: Formulate cards

Transform dense mathematical proofs, complex algorithmic derivations, empirical science concepts (e.g., neuroscience pathways), foreign language grammar, or life heuristics into atomic, single-variable flashcards adhering strictly to Piotr Wozniak's Minimum Information Principle (MIP), Leslie Lamport's hierarchical proof trees, and Paul Raymond-Robichaud's 5 card topologies.

**Reads:** Target notes in `20_Concepts/`, `10_Literature/`, `30_Academic Operations/`, or `50_Personal/`.  
**Produces:** An embedded `<!-- srs-begin: Deck -->` block in the target note, picked up by `python3 .understory/scripts/study_cli.py sync`.

---

## The Iron Invariants

1. **Strict Minimum Information Principle (MIP):** Every flashcard must test exactly **one** atomic cognitive leap. The answer must be a single variable, equation, or short clause ($<15$ words). Never test a full derivation or multi-step proof on a single card.
2. **Sub-5-Second Response Latency:** The card must be retrievable and answerable in $\le 5$ seconds during review. If reading the question or recalling the answer takes longer, the card is too complex and must be decomposed.
3. **Binary Grading Determinism:** Card answers must be unambiguous. The reviewer must be able to grade `Pass` or `Fail` instantly without subjective partial-credit deliberation.
4. **Context Clues (Rule 16):** Every prompt MUST start with an explicit bracketed context tag (e.g., `[SVM Margin Width]`, `[Neuro: Trisynaptic Loop]`, `[FR: Subjunctive]`, `[Sleep Protocol]`) to eliminate retrieval interference across courses or domains.
5. **No Enumerations or Sets (Rules 9 & 10):** Never ask "What are the 4 assumptions of X?" or "List the steps of Y." Test each step, assumption, or anatomical projection independently.

---

## The Four Epistemic Modalities & Card Topologies

The skill detects the note's modality via YAML frontmatter (`modality:` or `type:`):

```
modality: deductive   | type: proof             --> Modality 1: Formal & Deductive
modality: empirical   | type: empirical-concept --> Modality 2: Empirical & Mechanistic
modality: linguistic  | type: language-concept  --> Modality 3: Linguistic & Structural
modality: operational | type: heuristic         --> Modality 4: Operational & Actionable
```

---

### Modality 1: Formal & Deductive (Mathematics, ML Theory, CS)
*Target Deck:* `Theory::Math-ML` or `Knowledge::Systems-Code`

| Topology | Target Cognitive Function | Question Structure | Answer Target |
| :--- | :--- | :--- | :--- |
| **Type A: Architecture (Strategy)** | Macro-roadmap & opening pivot | `[Topic] What is the opening structural move in the proof of X?` | Single geometric or algebraic construction step. |
| **Type B: Step Deduction** | Forward deductive inference | `[Topic] Given <Preceding Step ⟨k⟩n>, what intermediate equation is deduced?` | Exact resulting formula or inequality. |
| **Type C: Justification Probe** | Mechanism identification | `[Topic] In the transition to <Step ⟨k⟩n>, why does <Term> evaluate to <Value>?` | Cites specific definition, boundary hypothesis, or lemma. |
| **Type D: Boundary Condition** | Invariant & failure mode | `[Topic] Why is assumption <H_k> strictly required? (What fails if dropped?)` | Minimal counterexample or structural breakdown. |
| **Type E: Differential Contrast** | Combating interference (Rule 11) | `[Topic] What distinguishes <Concept A> from <Concept B> regarding <Dimension>?` | Sharp, symmetric single-sentence contrast. |

---

### Modality 2: Empirical & Mechanistic (Neuroscience, Biology, Medicine)
*Target Deck:* `Theory::Neuro-Bio`

Codifies causal signaling cascades, circuit diagrams, and empirical validations using the **Triple Probe**:

| Topology | Target Cognitive Function | Question Structure | Answer Target |
| :--- | :--- | :--- | :--- |
| **Type F: Pathway Cascade** | Forward/backward projection | `[Topic] What is the primary synaptic target of <Structure A> projecting along <Tract/Fibers>?` | Exact target nucleus or cell population. |
| **Type G: Double Dissociation** | Causal empirical proof | `[Topic] What clinical lesion or optogenetic dissociation proves <Structure> is required for X but not Y?` | Landmark case/paradigm (e.g., Patient H.M., split-brain). |
| **Type H: Receptor Pharmacology** | Molecular & cellular boundary | `[Topic] Why does <Antagonist/Drug> block <Process A> while leaving <Process B> intact?` | Specific receptor subtype binding (e.g., NMDA vs AMPA). |

---

### Modality 3: Linguistic & Structural (Foreign Languages)
*Target Deck:* `Languages::<Language>`

Focuses on structural grammar, morphological invariants, and idiomatic syntax (raw vocabulary/audio mining is handled externally):

| Topology | Target Cognitive Function | Question Structure | Answer Target |
| :--- | :--- | :--- | :--- |
| **Type I: 1-Target Sentence Cloze** | Natural syntactic generation | `[Lang: Grammar Rule] <Authentic Sentence with [...] for target morpheme>` | Exact inflected morpheme or preposition. |
| **Type J: Morphological Contrast** | Disambiguating lookalike forms | `[Lang: Verb Aspect] What semantic shift occurs when <Verb A> is used in <Tense 1> vs <Tense 2>?` | Precise aspectual difference (e.g., completed vs habitual). |
| **Type K: Structural Collocation** | Prepositional & case governance | `[Lang: Syntax] Which preposition and case does <Verb/Adjective> strictly govern?` | Exact governing preposition and grammatical case. |

---

### Modality 4: Operational & Actionable (Life Operations, Health, Systems)
*Target Deck:* `Operations::Life`

- **Type L (Implementation Intention):** `When [Trigger Condition] occurs, what is the default operational protocol?`
- **Type M (Underlying Mechanism):** `What biological or systemic mechanism explains why [Protocol] is enforced?`
- **Type N (Inversion & Failure Mode):** `Under what condition does [Heuristic] fail or become counter-productive?`

---

## Workflow

### 1. Substrate Check & Modality Routing
- Open the target note and read frontmatter `modality:` or `type:`.
- Map to corresponding target deck:
  - `deductive` $\to$ `Theory::Math-ML`
  - `empirical` $\to$ `Theory::Neuro-Bio`
  - `linguistic` $\to$ `Languages::<Language>`
  - `operational` $\to$ `Operations::Life`

### 2. Structural Decomposition
- For **Deductive notes**: Reconstruct the Lamport tree (`ASSUME`/`PROVE`, numbered steps $\langle 1 \rangle 1$).
- For **Empirical notes**: Extract the circuit/pathway ($A \xrightarrow{\text{tract}} B \to C$) and key experimental dissociation.
- For **Linguistic notes**: Extract the grammatical invariant and formulate a minimal 1-Target sentence.
- For **Operational notes**: Extract the trigger conditional and biological/systemic rationale.

### 3. Atomic Card Synthesis
- Generate 4 to 8 high-yield cards covering the modality's topologies.
- Ensure every card begins with `[Context Tag]`.
- Enforce the **Minimum Information Principle** ($<15$ words answer, sub-5-second recall).

### 4. Emission & Integration
- Wrap cards inside an SRS block:
  ```markdown
  <!-- srs-begin: <Target::Deck> -->
  <!-- Target: <5s response latency, binary grading, single-variable probe -->

  ### Card 1 (Type <Topology>)
  **Q:** [Context Tag] <Question>
  **A:** <Atomic Answer>
  <!-- srs-end -->
  ```
- Append the block to the note under `## Compiled Spaced Retrieval Probes (MIP Formulation)`.

---

## Invariant Constraints

Every card must satisfy these checks before `study_cli.py sync`:
- Target 4–8 high-yield cards per concept note.
- Exactly one atomic cognitive leap per card ($<15$ words answer, sub-5-second recall).
- Never ask "Explain...", "Describe...", or "Summarize...".
- Mandatory bracketed `[Context Tag]` prefix.
- Emitted strictly inside `<!-- srs-begin: <Deck> -->` ... `<!-- srs-end -->` wrappers.
