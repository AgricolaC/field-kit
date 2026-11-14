# Chapter II: The 1T Sentence-Mining Protocol & SRS Mechanics
Designing flashcards that train contextual recall without triggering translation latency or cognitive burnout.

---

## 1. The Failure of Bilingual Word-Pair Cards

Traditional flashcards pair a foreign word on the front with a native translation on the back:
- **Front**: *scomparire*
- **Back**: *to disappear / vanish*

### The 4 Fatal Flaws of Isolated Word Pairs
1. **The Translation Bottleneck**: Binds the foreign word to an English intermediary. In conversation, the learner must pause to translate, creating speech latency.
2. **Context Blindness**: Fails to encode collocation, register, and syntactic prepositions (e.g., does it take *di*, *a*, or direct object? Does it use *essere* or *avere*?).
3. **High Leech Rate**: Abstract definitions without emotional or narrative anchors suffer frequent memory lapses.
4. **Boredom & Friction**: Reviewing lists of disconnected words elevates cognitive fatigue and induces abandonment.

---

## 2. The 1T (One-Target) Sentence Invariant

A **1T Sentence Card** presents a complete, authentic native sentence where **exactly one element** is tested:

```
┌─────────────────────────────────────────────────────────────┐
│ FRONT:                                                      │
│ "La nebbia è calata all'improvviso e la nave è [scomparsa]."│
│                                                             │
│ (Audio clip of native speaker reading the sentence)         │
├─────────────────────────────────────────────────────────────┤
│ BACK:                                                       │
│ scomparsa (scomparire)                                      │
│                                                             │
│ [Picture of ship vanishing into thick white fog]            │
│ Treccani: Cessare di essere visibile; sparire alla vista.    │
└─────────────────────────────────────────────────────────────┘
```

### Why 1T Cards Work
- **Context Priming**: The surrounding words (*la nebbia, all'improvviso, la nave*) provide semantic and syntactic scaffolding that prompts the target word naturally.
- **Incidental Grammar Reinforcement**: Every review subconsciously reinforces auxiliary selection (*è scomparsa*, using *essere* with agreement `-a` for feminine *nave*), without explicit grammar drills.
- **Direct Conceptual Wiring**: The target word wires directly to the mental image of a vanishing ship rather than the English verb "to disappear."

---

## 3. Cloze Deletion Mechanics

In Anki and modern SRS software, Cloze Deletion is the premier format for 1T cards:
- **Format**: Wrap the target word or phrase in `{{c1::target}}`.
- **Target Selection**:
  - *New Vocabulary*: `{{c1::scomparsa}}`.
  - *Preposition / Collocation*: `partito {{c1::in}} perfetto orario`.
  - *Inflected Form*: `se io {{c1::avessi}} tempo, verrei`.

### Cloze Design Rules
1. **Never Cloze More Than One Item per Card**: Do not create `{{c1::word1}}` and `{{c2::word2}}` in the same sentence unless they are generated as separate card variations.
2. **Never Cloze the Entire Sentence**: Clozing more than 2–3 words destroys context priming and turns the card into rote recitation.
3. **Keep Sentences Under 18 Words**: Long compound paragraphs take too long to read during daily review, causing review sessions to drag.

---

## 4. Spaced Repetition Scheduling & Deck Hygiene

The goal of SRS is **not** to spend hours reviewing cards; the goal is to spend **under 20 minutes a day** to maintain long-term memory.

### Standard Review Intervals (SuperMemo SM-2 / FSRS)
- Successful review 1: 1 day
- Successful review 2: 3–4 days
- Successful review 3: 9–12 days
- Successful review 4: 25–35 days
- Successful review 5+: 2–6 months

### Strict Deck Hygiene Rules
1. **Hard Cap on New Cards**: Set daily new cards to **10–15 maximum**. Reviewing 10 new cards generates ~70 daily reviews once in steady state. Reviewing 30 new cards generates ~250 daily reviews, leading to fatal deck abandonment.
2. **Ruthless Leech Deletion**: If a card lapses 5 times, **delete it immediately**. A leech indicates bad card design (unclear context, abstract ambiguity, or $2T$). Do not waste cognitive willpower fighting defective cards; the word will naturally reappear in future reading when you are developmentally ready for it.
