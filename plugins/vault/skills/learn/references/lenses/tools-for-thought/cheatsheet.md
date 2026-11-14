# Cheatsheet: Cognitive Tools and Mnemonic Mediums

Fast judgment aids, prompt invariants, design heuristics, and anti-pattern diagnostics from Andy Matuschak and Michael Nielsen.

---

## Fast judgment rules

1. **Memory as a prerequisite for thinking**: You cannot think creatively with ideas you have to look up. Fluency in low-level notation and facts frees working memory for synthesis.
2. **Never leave retention to chance**: Traditional books assume reading equals learning. If an idea matters, write spaced repetition prompts for it directly into the text.
3. **One prompt, one retrieval event**: If a prompt asks two things, split it into two prompts. Compound prompts lead to partial recall and inaccurate scheduling.
4. **Prefer retrieval over recognition**: Multiple choice questions test whether an answer looks familiar. Open-ended recall tests whether you can generate the answer from internal memory.
5. **Context anchors prompt meaning**: Do not write stripped-down dictionary cards. Ground each question in the narrative, diagram, or problem where the reader first saw it.
6. **Cap review burden**: An effective mnemonic system demands less than 10 minutes per day. If reviews take 30 minutes, you wrote too many low-value cards.

---

## The 5 prompt invariants

Every memory prompt embedded into an essay or personal vault must satisfy five core invariants:

| Invariant | Definition | Violation test | Correction mechanism |
|---|---|---|---|
| **1. Atomic** | Tests exactly one concept, relation, or operational step. | The answer contains conjunctions ("and", "as well as") or multiple independent facts. | Split into two or more independent, single-fact prompts. |
| **2. Unambiguous** | Only one correct response satisfies the question prompt. | You find yourself thinking "that depends on what you mean" or answering with valid synonyms marked incorrect. | Constrain the question with specific constraints, units, or functional roles. |
| **3. Retrieval-Not-Recognition** | Demands effortful generation from internal memory, not passive identification. | The card provides multiple choices or trivial fill-in-the-blanks with obvious grammatical hints. | Rewrite into a direct question requiring mental reconstruction or equation derivation. |
| **4. Context-Rich** | Anchors the prompt in the narrative, mechanism, or visual context where it was learned. | The question reads like an isolated dictionary entry devoid of application or purpose. | Include the operational setting, governing equation, or architectural consequence in the prompt stem. |
| **5. Symmetrical** | Pairs inverse retrieval paths (concept to definition, and definition to concept; symbol to meaning, and meaning to symbol). | You can define a term when prompted by its name, but cannot recall the term when given its definition or use case. | Author paired prompts testing both directions of the relation. |

---

## Comparison matrix: Reading modalities

| Dimension | Passive reading | Traditional flashcards (Anki) | Mnemonic medium (Quantum Country) |
|---|---|---|---|
| **Acquisition context** | Rich, continuous narrative exposition. | Zero context. Isolated facts learned out of narrative order. | Deep contextual exposition immediately married to active recall. |
| **Long-term retention** | Rapid exponential decay. Less than 15 percent retained at 30 days. | High retention of discrete facts, but prone to abstraction decay and context blindness. | High retention of both atomic facts and structural narrative relations. |
| **Author burden** | Low. Author writes prose once and ignores retention mechanics. | Zero for author. Reader bears full burden of decomposing text into cards. | High. Author must co-design prose, diagrams, and atomic prompts simultaneously. |
| **Reader friction** | Low initial effort. High downstream cost when rereading or looking up forgotten concepts. | High card creation friction. Most readers abandon deck authoring after two weeks. | Frictionless onboarding. Reviews occur inline during reading and via automatic email reminders. |
| **Working memory offload** | Zero. Working memory remains saturated by repeated lookups. | Moderate. Isolated terms memorized without conceptual cohesion. | Maximum. Foundational mechanisms enter long-term storage, freeing working memory for deep proofs. |

---

## Prompt density and spacing ratios

- **Narrative paragraph to prompt ratio**: Place 2 to 5 prompts every 3 to 5 paragraphs of technical exposition. Never exceed 8 prompts in a single review cluster.
- **Card reading time**: A well-crafted atomic prompt takes 3 to 5 seconds to answer and verify.
- **Review cluster interval**: Stop the reader every 500 to 800 words to test newly introduced concepts before introducing dependent ideas.
- **Initial review scheduling**: First review occurs immediately inline while reading. Second review occurs 24 to 48 hours later. Third review occurs 7 days later. Fourth review occurs 21 days later.
- **Retirement threshold**: If a prompt lapses 3 consecutive times, flag it as defective. Do not keep reviewing broken cards; refactor or delete them.

---

## Design heuristics for interactive cognitive tools

1. **Representational leverage**: An interface should make invisible structures visible. Do not use graphics as decorative illustrations. Use graphics as computational objects the user can alter to observe invariants.
2. **Immediate feedback loop**: Every input action should produce visible state changes in under 16 milliseconds. Lag destroys the cognitive link between cause and effect.
3. **Scaffolded exploration**: Present working defaults first. Let users adjust parameters before asking them to construct models from blank canvasses.
4. **Spatial reasoning integration**: Map abstract relationships to two-dimensional space. Users remember locations, geometries, and topological neighbors better than raw algebraic formulas.
5. **No dead ends**: Interactive elements must allow effortless undo and non-destructive experimentation.

---

## Anti-patterns and prompt smells

| Smell / Anti-pattern | Observable symptom | Root cause | Refactoring rule |
|---|---|---|---|
| **Orphan prompt** | The reader encounters a question whose terms were never introduced in the surrounding prose. | Prompts authored separately from text or prose edited without updating cards. | Anchor every prompt to an explicit paragraph. If prose changes, update all downstream prompts. |
| **Pattern matching** | The reader answers correctly by matching wording shape or length without recalling meaning. | Prompt uses unique stylistic cues or idiosyncratic phrases from the text. | Strip giveaway adjectives. Frame the question using standard technical terminology. |
| **Binary trivia** | Prompt asks a yes or no question or true or false statement. | Author tests superficial familiarity rather than mechanistic understanding. | Convert binary questions to "Why", "How", or "What happens when" questions. |
| **Kitchen sink card** | Prompt asks for a 5-step proof or multi-part list on a single card. | Author mistakes summary notes for atomic retrieval units. | Break the sequence into step-by-step chain cards: prompt step N given step N-1. |
| **Premature abstraction** | Card asks about high-level design tradeoffs before testing basic terminology and notation. | Author attempts to teach wisdom before grounding foundational vocabulary. | Test definitions and concrete behaviors first. Layer synthesis questions only after terms are stable. |
| **Lapsed leeches** | Prompts that fail repeatedly despite 10 or more review attempts. | Card violates atomicity, contains ambiguous wording, or lacks emotional grounding. | Delete the card immediately or rewrite from scratch using a concrete visual scenario. |
