# Patterns & Workflows: The Seven Sieves Execution
Step-by-step operational workflows for decoding unfamiliar Romance texts at a computer screen.

---

## Pattern 1: The 7-Sieve Linear Filtering Loop

Use this loop when reading an unadapted Italian article, technical document, or book chapter.

```
       ┌────────────────────────┐
       │ Read Target Sentence   │
       └───────────┬────────────┘
                   │
                   ▼
       ┌────────────────────────┐
       │ Pass 1: Filter Sieve 1 │ ──► Identify Internationalisms (-tion, -ty, scientific terms)
       └───────────┬────────────┘
                   │
                   ▼
       ┌────────────────────────┐
       │ Pass 2: Filter Sieve 2 │ ──► Identify Pan-Romance Base (mano, tempo, terra, fare)
       └───────────┬────────────┘
                   │
                   ▼
       ┌────────────────────────┐
       │ Pass 3: Filter Sieve 7 │ ──► Strip Eurofixes (-mente, -zione, in-, dis-) to reveal roots
       └───────────┬────────────┘
                   │
                   ▼
       ┌────────────────────────┐
       │ Pass 4: Apply Sieve 3  │ ──► Reverse sound shifts (-tt- ➔ -ct-, pi- ➔ pl-, chi- ➔ cl-)
       └───────────┬────────────┘
                   │
                   ▼
       ┌────────────────────────┐
       │ Pass 5: Parse Sieve 5/6│ ──► Locate verb tense marker (-va-, -r-) & clitics
       └───────────┬────────────┘
                   │
                   ▼
       ┌────────────────────────┐
       │ Synthesis / Gist Grasp │ ──► 80%+ sentence meaning resolves without dictionary
       └────────────────────────┘
```

### Execution Example
Target Sentence: *"La situazione economica attuale richiede una rapida trasformazione della struttura produttiva."*
1. **Sieve 1 (Internationalisms)**: *situazione* (situation), *economica* (economic), *struttura* (structure), *produttiva* (productive).
2. **Sieve 7 (Eurofixes)**: *rapida* + *-mente* (or adjective *rapida* = rapid); *trasforma-* + *-zione* (transformation).
3. **Sieve 2 & 6 (Roots & Verbs)**: *richiede* = *ri-* + *chiedere* (ask/require); 3rd person singular present.
4. **Sieve 5 (Syntax)**: Standard SVO (The current economic situation requires a rapid transformation of the productive structure).
5. **Result**: 100% immediate comprehension achieved in under 3 seconds.

---

## Pattern 2: Sound Correspondence Reverse-Engineering

A targeted deductive routine for converting unfamiliar Italian words into known English/Latin cognates.

```
[Unfamiliar Italian Word]
       │
       ├── Contains double "-tt-"?  ──► Try replacing with "-ct-" (notte ➔ nocte ➔ nocturnal)
       │                                 or "-pt-" (scritto ➔ scripto ➔ script)
       │
       ├── Begins with "pi-"?       ──► Try replacing with "pl-" (pieno ➔ pleno ➔ plenty)
       │
       ├── Begins with "fi-"?       ──► Try replacing with "fl-" (fiamma ➔ flamma ➔ flame)
       │
       ├── Begins with "chi-"?      ──► Try replacing with "cl-" (chiave ➔ clave ➔ clef)
       │
       ├── Contains double "-ss-"?  ──► Try replacing with "-x-" (massimo ➔ maximo ➔ maximum)
       │
       └── Contains "uo" or "ie"?   ──► Try single vowel "o" or "e" (cuore ➔ cor ➔ core/cordial)
```

### Step-by-Step Procedure
1. Isolate the unfamiliar syllable in the word.
2. Check if the consonant cluster matches one of the standard Italian palatalization or assimilation rules.
3. Mentally substitute the ancestral cluster.
4. Cross-reference the resulting hypothetical stem with your English Latinate vocabulary (law, medicine, science, humanities) or French/Spanish knowledge.

---

## Pattern 3: Morphosyntactic Disentangling & Clitic Resolution

A protocol for untangling agglutinated clitic pronouns and complex verb phrases.

### The Clitic Placement Invariant
- **Proclisis (Before the Verb)**: When the verb is finite (conjugated in present, past, future), pronouns precede the verb as separate words:
  - *"Lo vedo"* = I see him/it.
  - *"Non me lo dice"* = He does not tell it to me.
- **Enclisis (Attached to the Verb End)**: When the verb is non-finite (infinitive, gerund) or an imperative, pronouns attach directly to the end:
  - *Infinitive*: *vederlo* (*vedere* + *lo*, final `-e` drops) = to see it.
  - *Gerund*: *parlandogli* (*parlando* + *gli*) = speaking to him.
  - *Combined Clitics*: *darmelo* (*dare* + *me* + *lo*) = to give it to me.

### Disentangling Workflow
1. If a word ends in `-lo`, `-la`, `-li`, `-le`, `-ne`, `-mi`, `-ti`, `-ci`, `-vi`, check if the stem is an infinitive (ends in `-r-`) or gerund (`-ndo`).
2. Detach the pronoun suffix to expose the underlying verb root.
3. If double clitics occur (*-glielo*, *-melo*, *-telo*):
   - First pronoun = indirect object (*a lui/a lei*, *a me*).
   - Second pronoun = direct object (*lo/la/li/le* = it/them).

---

## Pattern 4: Affix Stripping & Core Root Identification

Extracting base semantics from multi-morpheme words by systematically removing derivational affixes.

### Stripping Pipeline
1. **Identify and Strip Prefixes**:
   - Negation: *in-*, *im-*, *ir-*, *il-* (*im-possibile*, *il-logico*).
   - Reversal / Separation: *dis-*, *s-*, *de-* (*s-fortunato*, *dis-accordo*).
   - Repetition / Iteration: *ri-*, *re-* (*ri-fare*, *re-azione*).
2. **Identify and Strip Suffixes**:
   - Nominalizers: *-zione*, *-mento*, *-ità*, *-ismo*, *-tudine*.
   - Adjectivizers: *-bile*, *-oso*, *-ale*, *-ico*, *-ivo*.
   - Adverbializer: *-mente*.
3. **Examine the Isolated Kernel**:
   - Match the bare root against Sieve 2 (Pan-Romance roots) or Sieve 1 (Greco-Latin internationalisms).
4. **Reconstruct Meaning**:
   - Combine the root meaning with the directional/negating force of the prefix and the syntactic category of the suffix.
