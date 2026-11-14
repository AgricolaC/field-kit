# Patterns & Techniques: L'Italiano Secondo il Metodo Natura

Step-by-step procedures, inductive deciphering recipes, and digital sentence-mining workflows for text-based Italian study.

---

## Pattern 1: The Two-Pass Inductive Reading Loop

### Trigger
When opening any new chapter of *L'Italiano Secondo il Metodo Natura* or authentic Italian reading material on a PC screen.

### Mechanics & Procedure

1. **Pass 1: Pure Flow & Contextual Guesswork**
   - Read the entire chapter from start to finish without pausing to use an external dictionary.
   - Use the marginal notes, contextual cues, and phonetic guides to follow the narrative arc.
   - When encountering an unfamiliar word, pause for 2 seconds to form an intuitive hypothesis, then immediately resume reading.
   - *Success Metric*: You can recount the high-level plot or argument in simple Italian or thought imagery.

2. **Pass 2: Structural Dissection & Harvesting**
   - Re-read the chapter deliberately with highlighting/selection tools active.
   - Verify your intuitive hypotheses against the marginal glosses (`=` for synonyms, `<->` for antonyms).
   - Identify recurring grammatical structures (e.g. shifts from *ha fatto* to *fece*).
   - Highlight candidate sentences that meet the 1T Invariant for flashcard creation.

3. **Pass 3: Mental Echo & Synthesis**
   - Read through the key dialogue or prose passages once more at near-native reading speed.
   - Mentally verify that you comprehend the Italian syntax directly without translating into English.

---

## Pattern 2: 1T Sentence Mining on PC

### Trigger
During Pass 2 of reading, when you spot a sentence containing an unfamiliar word, expression, or grammatical inflection that you want to retain permanently.

### Mechanics & Procedure

1. **Test the 1T Invariant**:
   - Count the unknown elements in the sentence.
   - If there is $>1$ unknown word or grammatical structure, **discard the sentence** or look for an easier sentence earlier in the chapter.
   - If there is exactly $1$ unknown, proceed to step 2.

2. **Format the Cloze Sentence**:
   - Copy the authentic sentence verbatim. Do not truncate essential clause structure.
   - Apply a cloze deletion brackets around the target lemma:
     ```
     Il cameriere portò agli inglesi il caffè e lo {{c1::zucchero}} che avevano domandato.
     ```

3. **Populate Native Italian Hints**:
   - Never add an English translation.
   - Add a native Italian hint derived from Jensen's marginal glosses:
     - Synonym: `[Hint: dolce sostanza bianca che si mette nel caffè]`
     - Antonym: `[Hint: opposto di amaro]`
     - Grammatical marker: `[Hint: passato remoto di scendere]`

4. **Batch Import to SRS**:
   - Collect 5–10 sentences per chapter.
   - Import into your local Anki deck or Obsidian SRS vault (`plugins/vault/skills/learn/playbooks/formulate.md`).

---

## Pattern 3: Marginal Disambiguation Decoding

### Trigger
Encountering unfamiliar words accompanied by Jensen's interlinear or marginal glosses.

### Mechanics & Procedure

Use Jensen’s four canonical marginal formulas to deduce exact semantics:

1. **Synonym Equivalence (`=`)**:
   - Example: `ora = adesso`, `portò = ha portato`, `esitazione = indecisione`
   - *Rule*: Treat the new lemma as a drop-in replacement for the known lemma.
2. **Antonym Polarity (`<->`)**:
   - Example: `ombra <-> sole`, `chiudere <-> aprire`, `nuovo <-> vecchio`
   - *Rule*: The new word is the opposite state of a concept you already know.
3. **Functional Definition**:
   - Example: `un cameriere = chi serve nei ristoranti`, `cristiano = chi crede in Cristo`
   - *Rule*: Extract the agentive noun or categorical definition directly in Italian.
4. **Figurative & Derived Metaphor**:
   - Example: `fulmineo = rapido come un fulmine`
   - *Rule*: Trace the root noun (*fulmine*) to understand the derived adjective (*fulmineo*).

---

## Pattern 4: Clitic Pronoun Decomposition Protocol

### Trigger
Encountering complex or combined clitic pronoun clusters (*glielo, me ne, se ne andò, portarmela*) in advanced narrative chapters.

### Mechanics & Procedure

1. **Identify the Verb Position**:
   - *Proclitic* (precedes conjugated verb): *me lo dice*, *glielo diede*.
   - *Enclitic* (attached to infinitive, gerund, or imperative): *portar-me-la*, *dicen-do-glielo*, *dam-mi-lo*.

2. **Decompose the Clitic Cluster**:
   - Break the cluster into its components:
     - First pronoun = Indirect object (*a me $\to$ me*, *a lui/lei $\to$ glie-*).
     - Second pronoun = Direct object (*lo, la, li, le*) OR Partitive (*ne* = di questo/di quello).
   - Example: `io me ne ero completamente dimenticato`
     - *me* = a me (reflexive)
     - *ne* = di questa cosa (the lost briefcase)

3. **Verify the Sound Rule**:
   - Notice vowel mutations: *mi $\to$ me*, *ti $\to$ te*, *ci $\to$ ce*, *si $\to$ se* when preceding *lo/la/li/le/ne*.
