# Patterns & Workflows: Sentence Mining & Immersion
Operational routines for harvesting sentences from digital media, building SRS decks, and managing immersion.

---

## Pattern 1: The 1T Sentence Mining Pipeline

A streamlined workflow for capturing new words directly while reading on a PC screen without interrupting narrative momentum.

```
       ┌────────────────────────┐
       │ Read Native Text on PC │ (Calibre / Browser / PDF Reader)
       └───────────┬────────────┘
                   │
                   ▼
       ┌────────────────────────┐
       │ Encounter Unknown Word │
       └───────────┬────────────┘
                   │
                   ▼
       ┌────────────────────────┐
       │ 1T Gate Check:         │ ──► Are ALL other words in the sentence understood?
       └───────────┬────────────┘
                   │
       ┌───────────┴───────────┐
      NO                      YES
       │                       │
       ▼                       ▼
┌──────────────┐      ┌────────────────────────┐
│ Skip / Ignore│      │ Quick Pop-Up Lookup    │ (Hover / 1-second definition check)
└──────────────┘      └───────────┬────────────┘
                                  │
                                  ▼
                      ┌────────────────────────┐
                      │ Export 1T Sentence     │ (Send to Anki: Sentence + Target Cloze)
                      └───────────┬────────────┘
                                  │
                                  ▼
                      ┌────────────────────────┐
                      │ Resume Reading Flow    │ (Total interruption time < 5 seconds)
                      └────────────────────────┘
```

### Execution Rules
1. **Never Mine on the First Chapter**: Read the first 10–15 pages of a new book or article purely for flow without mining any cards. Allow the author's recurring core vocabulary to establish itself.
2. **Daily Mining Quota**: Stop mining after saving **10 to 15 sentences** in a session, even if you continue reading for another 2 hours. Excess cards produce review debt.
3. **Context Verification**: If removing the preceding sentence causes the target word to become incomprehensible, embed the two sentences together as a mini-dialogue.

---

## Pattern 2: The Monolingual Dictionary Transition

How to switch safely from bilingual English-Italian dictionaries to Italian monolingual dictionaries without comprehension collapse.

### Prerequisites (The Monolingual Gate)
- Receptive vocabulary $\ge 2,500$ words.
- Ability to read elementary Italian explanations without English translation.

### Step-by-Step Transition Workflow
1. **Select Learner Monolingual Dictionaries**:
   - Begin with an Italian learner's dictionary (*Dizionario di Base della Lingua Italiana* by Tullio De Mauro or *Garzanti per la Scuola*), which restrict definitions to the top 2,500 high-frequency words.
2. **The Definition Legibility Test**:
   - Look up the unknown word.
   - If the definition itself contains an unknown word $\to$ **Fallback immediately to an Italian synonym or bilingual hint**. Never create a card where the definition requires a second lookup.
3. **Full Monolingual Upgrade**:
   - Once past 4,000 words, use standard native dictionaries (Treccani, Zingarelli, Sabatini Coletti).
   - On the back of the Anki card, paste only the primary relevant definition sense, omitting obsolete or historical entries.

---

## Pattern 3: The 70/30 Dual Immersion Routine

Structuring daily study time between effortless comprehension flow and deliberate lexical harvesting.

```
       TOTAL DAILY IMMERSION TIME (e.g., 60–90 Minutes)
┌───────────────────────────────────────┬──────────────────────┐
│        70% FREE-FLOW IMMERSION        │    30% INTENSIVE     │
│ - Reading novels, watching TV         │ - Deep text parsing  │
│ - Zero pausing, zero dictionary       │ - 1T sentence mining │
│ - Absorbing narrative & prosody       │ - Max 10–15 cards    │
└───────────────────────────────────────┴──────────────────────┘
```

### Protocol
1. **Free-Flow Block (70% of time)**:
   - Read Italian books, news, or listen to audiobooks/podcasts at normal speed.
   - Ignore words you cannot guess. Maintain forward momentum.
   - **Goal**: Subconscious pattern consolidation and reading stamina (Krashen's Forgetting Principle).
2. **Intensive Block (30% of time)**:
   - Select 2–3 pages of dense Italian text.
   - Read with a cursor or mouse hover enabled.
   - Analyze complex syntax, reverse sound shifts, and mine up to 10 1T sentences into Anki.

---

## Pattern 4: Minimal Pair Ear Training Protocol

Eliminating phonemic deafness and establishing authentic inner voice pronunciation before heavy textual reading.

### Italian Critical Phonetic Contrasts
1. **Single vs. Geminate (Double) Consonants**:
   - *pala* (shovel) vs. *palla* (ball).
   - *casa* (house) vs. *cassa* (cashier / crate).
   - *sete* (thirst) vs. *sette* (seven).
   - *copia* (copy) vs. *coppia* (couple).
2. **Open vs. Closed Vowels**:
   - *pesca* [/ˈpɛska/] (peach - open `e`) vs. *pesca* [/ˈpeska/] (fishing - closed `e`).
   - *botte* [/ˈbɔtte/] (blows/fights - open `o`) vs. *botte* [/ˈbotte/] (cask/barrel - closed `o`).

### Workflow
1. Download a pre-made Italian Minimal Pairs audio deck (or extract pairs from Forvo).
2. Review 10–20 pairs daily for 2 weeks at the start of study.
3. Test yourself by listening blindly to audio and clicking which word was spoken.
4. Graduate from minimal pairs when discrimination accuracy exceeds 95%.
