# Cheatsheet: Sentence Mining & SRS Architecture
Operational checklists, card formatting templates, and immersion stage thresholds from Wyner (2014) and Refold.

---

## 1. The 1T Sentence Audit Checklist

Run every candidate sentence extracted from an Italian text or video through this 4-point gate:

| Gate | Check Question | Passing Condition | Disqualification Action |
|---|---|---|---|
| **1. Target Count (1T)** | How many unknown items exist in this sentence? | **Exactly 1 unknown** (word, idiom, or grammar form). | If 0 unknown $	o$ Discard (redundant). If $\ge 2$ unknown $	o$ Discard (too complex). |
| **2. Contextual Clarity** | Does the surrounding sentence make the meaning obvious? | Context restricts meaning; no ambiguous interpretations. | If meaning is vague without the preceding paragraph $	o$ Discard. |
| **3. Sentence Length** | How long is the sentence? | **6 to 18 words**. Short enough for rapid 3-second recall. | If $> 20$ words $	o$ Trim or discard (review fatigue). |
| **4. Native Authenticity** | Was it produced by an authentic native speaker/author? | Yes (authentic Italian novel, news, dialogue). | If machine-translated or textbook drill $	o$ Discard. |

---

## 2. The 3 Canonical Card Architectures

```
                    PROGRESSIVE CARD COMPLEXITY
┌──────────────────┐      ┌──────────────────┐      ┌──────────────────┐
│  TIER 1 (BEGIN)  │ ───► │  TIER 2 (INTER)  │ ───► │  TIER 3 (ADV)    │
│ Picture + Word   │      │ Sentence Cloze   │      │ Monolingual Def  │
│ (Zero English)   │      │ (1T Context)     │      │ (Treccani / Zing)│
└──────────────────┘      └──────────────────┘      └──────────────────┘
```

### Tier 1: Picture + Target Word (Early Vocabulary: 0–1,000 Words)
- **Front**: Picture of concrete object/concept + target gender hint (*il / la*).
- **Back**: Italian word + IPA / audio pronunciation + example phrase.
- **Rule**: Absolutely no English translation on either side.

### Tier 2: 1T Cloze Sentence Card (Intermediate: 1,000–3,000 Words)
- **Front**: Authentic Italian sentence with target word hidden in brackets:
  - *"Il treno è partito in perfetto [{{c1::orario}}]."*
- **Back**: Revealed word + brief Italian synonym or image + native audio clip.

### Tier 3: Monolingual Definition Card (Upper Intermediate: 3,000+ Words)
- **Front**: Authentic Italian sentence highlighting target word:
  - *"Quella decisione ha suscitato un grande **clamore**."*
- **Back**: Italian dictionary definition (Treccani):
  - *Clamore*: *Forte strepito di voci umane, grida di dissenso o approvazione.*

---

## 3. The 4 Refold Immersion Stages

| Stage | Name | Lexical Goal | Daily Ratio | Primary Focus & Milestones |
|---|---|---|---|---|
| **Stage 0** | **Orientation** | Setup only | 100% Config | Install Anki, PC e-reader, Yomichan/pop-up dictionary, native audio tools. |
| **Stage 1** | **Foundations** | Top 1,000 lemmas | 50% Immersion / 50% SRS | Minimal pair ear training; basic grammar guide; picture-based top 1,000 deck. |
| **Stage 2** | **Comprehension** | 1,000 – 3,000 lemmas | 70% Immersion / 30% SRS | 1T sentence mining from easy novels / YouTube; free-flow listening without lookups. |
| **Stage 3** | **Monolingual** | 3,000 – 6,000 lemmas | 80% Immersion / 20% SRS | Switch to Italian-only dictionary; extensive reading of unadapted literature. |
| **Stage 4** | **Activation** | 6,000+ lemmas | 85% Immersion / 15% Output | Output emergence; conversational shadowing; writing and spontaneous speech. |

---

## 4. SRS Deck Hygiene & Numerical Benchmarks

Maintain strict operational limits to avoid SRS review hell and cognitive burnout:

| Metric | Target Optimal | Danger Threshold | Emergency Remedy |
|---|---|---|---|
| **New Cards / Day** | **10 to 15 cards** | $> 25$ cards/day | Cap new cards to 0 until backlog is cleared. |
| **Daily Review Time** | **15 to 25 minutes** | $> 45$ minutes | Suspend difficult cards; reduce daily new cards. |
| **Retention Rate** | **85% to 90%** | $< 80%$ | Card formatting is defective; sentences are $2T$ or lack context. |
| **Leech Threshold** | **4 to 6 lapses** | $\ge 8$ lapses | **Delete or suspend the card**. Do not fight stubborn cards. |
