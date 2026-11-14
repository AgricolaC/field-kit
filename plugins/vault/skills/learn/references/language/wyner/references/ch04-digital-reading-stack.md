# Chapter IV: The PC Digital Reading & Mining Toolstack
Practical recipes and software configurations for frictionless e-reading and automated SRS card generation.

---

## 1. The Core Desktop Toolstack

To achieve high-volume textual immersion without lookup friction, assemble the following workstation stack:

| Layer | Recommended Tool | Purpose | Key Feature |
|---|---|---|---|
| **E-Reader (PC)** | **Calibre E-Book Reader** / **Thorium Reader** | Desktop EPUB/PDF reading | Clean typography, dark mode, keyboard navigation. |
| **Browser Pop-up Parser** | **Yomitan** (with Italian dictionaries) / **Migaku** | Instant hover definitions | 1-key definitions on hover; instant 1-click Anki export. |
| **Video Immersion** | **Language Reactor** (Chrome extension) | Subtitled Italian media | Dual subtitles, hover dictionary, keyboard repeat shortcuts. |
| **Spaced Repetition** | **Anki Desktop** (with AnkiConnect plugin) | Flashcard scheduling | Local SQLite database, REST API for 1-click browser exports. |
| **Audio Pronunciation** | **Forvo API** / **Amazon Polly / Azure TTS** | Native pronunciation clips | Direct audio attachment to Anki cards. |

---

## 2. Configuring AnkiConnect for Instant 1-Click Mining

The **AnkiConnect** add-on (`Add-on Code: 2055492159`) runs a local HTTP REST API on port `8765`, enabling browser parsers (Yomitan, Migaku, or custom Python scripts) to create flashcards in milliseconds without opening Anki windows.

### Card Model Architecture for Italian Sentence Cards
Configure an Anki Note Type with the following fields:
1. `Sentence`: Full Italian sentence with target cloze `{{c1::word}}`.
2. `TargetWord`: The bare lemma (*infinito* or singular noun).
3. `Definition`: Monolingual Italian definition (from Treccani or De Mauro).
4. `Audio`: Native audio recording (MP3).
5. `Image`: Relevant visual anchor (optional, for concrete nouns).
6. `Source`: Title of book, article URL, or timestamp.

---

## 3. Audio-Visual Immersion (Whisper & Synced Audio)

Simultaneous reading and listening ("Assisted Reading") is the most potent accelerator for intermediate Italian acquirers:
1. **Audiobook + EPUB Pairing**:
   - Obtain an Italian audiobook (e.g., Audible.it, Storytel, RaiPlay Sound) and the corresponding unadapted EPUB text (e.g., novels by Andrea Camilleri, Elena Ferrante, Dino Buzzati).
   - Read the text on screen while listening to the professional native narrator at 1.0x speed.
2. **Benefits**:
   - Audio forces continuous reading speed, preventing neurotic over-analysis or dictionary stopping.
   - Prevents the internal inner monologue from corrupting pronunciation and stress placement.
   - Accentuates phrase groupings and syntactic cadences.
