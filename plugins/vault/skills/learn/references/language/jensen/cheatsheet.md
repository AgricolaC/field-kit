# Cheatsheet: L'Italiano Secondo il Metodo Natura

Fast judgment rules, numerical thresholds, decision trees, and diagnostic heuristics for text-based Italian acquisition.

---

## 1. Fast Decision Rules

1. **The 1:25–30 Rule**: Expect exactly 1 unknown word per 25–30 running words. If a text has 3+ unknown words in a single sentence, it is beyond your current lexical tier.
2. **The 3-Strike Lookup Threshold**: Never stop to look up an unknown word on its first occurrence. Guess its meaning, keep reading, and only look it up if it recurs 3 times and actively blocks comprehension.
3. **The 1T Sentence Invariant**: When sentence mining for SRS/Anki, save a sentence **only if** you understand $100\%$ of the context, grammar, and vocabulary except for **exactly one** target word or grammatical marker.
4. **The Monolingual Gate (Chapter 15+)**: After Chapter 15, eliminate bilingual translations entirely. Use Italian marginal glosses, Italian synonyms (*adesso = ora*, *chiudere <-> aprire*), or Italian monolingual dictionaries (*Treccani*, *Zingarelli*).
5. **Grammar as Confirmation**: Never study grammar rules prior to reading. Read the chapter, observe how the pattern functions in the story, form an intuitive hypothesis, and consult a reference grammar solely to confirm or refute your hunch.

---

## 2. Decision Tree: Encountering an Unknown Word

```markdown
Encounter Unknown Word in Text
  │
  ├── 1. Is it a transparent Latin/English cognate? (EuroComRom Sieve 1 & 2)
  │     ├── YES ──> Map sound shift (e.g. -tion -> -zione, pl- -> pi-) -> Continue reading
  │     └── NO  ──> Proceed to step 2
  │
  ├── 2. Does the marginal gloss or contextual contrast clarify it?
  │     ├── Synonyms: "ora = adesso"
  │     ├── Antonyms: "nuovo <-> vecchio", "ombra <-> sole"
  │     ├── Definition: "fulmineo = rapido come un fulmine"
  │     ├── YES ──> Internalize meaning -> Continue reading
  │     └── NO  ──> Proceed to step 3
  │
  ├── 3. Does it block comprehension of the core scene?
  │     ├── NO  ──> Tolerate ambiguity. Keep reading forward.
  │     └── YES ──> Has it appeared 3+ times?
  │                   ├── NO  ──> Underline/highlight; maintain momentum.
  │                   └── YES ──> Look up in Italian dictionary; mine as 1T card.
```

---

## 3. Decision Tree: Discriminating Past Tenses

When reading or choosing between Italian past forms:

```markdown
Analyzing an Action in the Past
  │
  ├── Is it a completed event with a defined beginning and end?
  │     ├── YES ──> Event aspect.
  │     │             ├── Is it relevant to the present conversational timeline?
  │     │             │     └── Passato Prossimo (ho visto, è arrivato)
  │     │             └── Is it a detached historical/literary narrative?
  │     │                   └── Passato Remoto (vide, arrivò, scesero)
  │     │
  │     └── NO  ──> Continuous, ongoing, habitual, or background state.
  │                   └── Imperfetto (vedeva, arrivava, faceva freddo)
```

---

## 4. Numerical Thresholds & Defaults

| Metric | Target / Constraint | Rationale |
|---|---|---|
| **Lexical Input Ratio** | 1 : 25 to 1 : 30 | Preserves Krashen's $i+1$; ensures 97–98% comprehension for smooth reading. |
| **Lookup Tolerance** | $\le 1$ lookup per 200 words | Prevents breaking cognitive immersion and flow state. |
| **Target Sentence Length** | 6 to 18 words | Short enough to review in $<3$ seconds; long enough to provide disambiguating context. |
| **New SRS Cards per Day** | 10 to 15 cards maximum | Bounded review queue; prevents card accumulation burnout. |
| **Chapter Reading Pace** | 2 passes per chapter | Pass 1: narrative momentum (no stopping). Pass 2: phrase harvesting. |
| **Lexical Target** | 5,000 lemmas | Covers 92–95% of standard Italian novels, newspapers, and technical texts. |

---

## 5. Anti-Patterns & Diagnostic Smells

| Smell | Reality / Trap | Remedy |
|---|---|---|
| **Dictionary Obsession** | Looking up 8–10 words per page; reading feels like decoding cipher. | Stop looking up single words. Read 3 full pages with zero lookups to restore narrative momentum. |
| **Subvocal Translation** | Translating Italian words into English in your head while reading. | Force faster reading pacing; focus on the visual scene rather than English glosses. |
| **2T+ Card Mining** | Creating an Anki card with two unknown words or a complex clause. | Delete the card. Split into two separate 1T sentences or find a cleaner sentence. |
| **Bilingual Crutch** | Putting English translations on the back of flashcards after Chapter 10. | Use Italian cloze deletions or simple Italian synonym pairs (*chiuso <-> aperto*). |
| **Table Memorization** | Spending hours chanting verb conjugation paradigms (*-o, -i, -a, -iamo, -ate, -ano*). | Read 3 chapters of *Metodo Natura*. Notice the subject-verb agreements in authentic dialogue. |
