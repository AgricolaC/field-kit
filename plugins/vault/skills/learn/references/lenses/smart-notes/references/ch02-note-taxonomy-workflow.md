# Chapter 2: Note Taxonomy and Daily Workflow

## Core idea
Confusing the distinct types of notes destroys a slip-box. Maintaining a strict separation between fleeting notes, literature notes, permanent notes, and structure notes prevents cognitive clutter, keeps the archive evergreen, and ensures smooth daily execution.

---

## Frameworks introduced

### The 4-tier note taxonomy
Sönke Ahrens clarifies that not all notes are created equal. Trying to treat every note with the same formality, or conversely treating all notes as quick jottings, ruins note-taking systems. The Zettelkasten relies on four specialized tiers:

1. **Fleeting Notes (Flüchtige Notizen)**:
   - *Nature*: Ephemeral thoughts, reminders, voice transcripts, or margin scribbles captured on the fly.
   - *Lifespan*: 24 to 48 hours.
   - *Storage*: Scratchpads, pocket notebooks, or a temporary digital inbox.
   - *Rule*: Never treat fleeting notes as permanent assets. Review them daily. Extract the underlying insights into permanent notes, then discard the original scraps.

2. **Literature Notes (Literaturzettel)**:
   - *Nature*: Records of reading material. Short summaries of specific claims or arguments from a text.
   - *Lifespan*: Permanent.
   - *Storage*: The bibliographic archive (reference manager or dedicated literature box).
   - *Rule*: Written entirely in your own words, accompanied by precise bibliographic data (author, year, page number). Keep them concise (one or two sentences per key point).

3. **Permanent Notes (Dauernotizen)**:
   - *Nature*: Self-contained, atomic conceptual cards filed in the main slip-box.
   - *Lifespan*: Indefinite (evergreen).
   - *Storage*: The main slip-box.
   - *Rule*: Formulated with care in full prose. Understandable by an external reader. Connects to existing permanent notes. Contains exactly one proposition.

4. **Structure and Hub Notes (Strukturnotizen)**:
   - *Nature*: Meta-notes that index, curate, and sequence clusters of permanent notes.
   - *Lifespan*: Indefinite (evolves as the network grows).
   - *Storage*: The main slip-box as entry points.
   - *Rule*: Created only after a cluster of permanent notes reaches critical mass (15 to 25 notes). Does not contain text or summaries; maps links and logical sequences.

### The two-box architecture
Luhmann maintained two distinct physical boxes:
- **Box 1: The Bibliographic Box (Literaturkartei)**:
  Contains literature cards arranged alphabetically by author. Each card contains bibliographic information on one side, and brief notes with page numbers on the other side.
- **Box 2: The Main Conceptual Box (Sachkartei)**:
  Contains permanent notes and structure notes arranged by interconnected alphanumeric numbers (Folgezettel). Cards in Box 2 never refer to books directly; they refer to ideas, arguments, and other cards in Box 2, with bibliographic references pointing back to Box 1.

Digital implementations should mirror this architecture: bibliographic tools (Zotero, BibTeX) manage source data, while the personal knowledge vault manages concept cards.

### The 24-hour fleeting flush rule
Fleeting notes rely heavily on transient mental context. When you write a quick fragment like "inertia and cost curve", you understand what it means in that moment. Within 48 hours, that mental context evaporates. If the note is left unprocessed, it becomes an indecipherable artifact that clutters your workspace.

The rule: Review the temporary inbox every morning or evening. For each fleeting note:
- If it contains an actionable insight: Draft a permanent note, wire links into the slip-box, and delete the fleeting note.
- If it contains an administrative task: Move it to your task manager and delete the note.
- If it lacks value upon review: Discard it immediately without regret.

---

## Key concepts

- **Separation of concerns**: Reading, capturing, filing, and outlining are distinct cognitive modes that must not be performed simultaneously.
- **Context independence**: A permanent note must stand on its own feet. If understanding a note requires reading the chapter from which it was extracted, the note has failed the quality bar.
- **Garbage collection**: A clean desk and an empty temporary inbox prevent decision fatigue. The main slip-box grows only through vetted, permanent notes.
- **The compounding effect**: Every permanent note added increases the value of the existing notes by creating new potential link combinations.

---

## Anti-patterns

- **The permanent fleeting note**: Leaving voice memos, web bookmarks, and raw fragments inside the permanent vault, turning the second brain into a digital junkyard.
- **The blended book note**: Writing a single 15-page document summarizing an entire book. Because the ideas are trapped in a long sequential summary, they cannot link laterally to other concepts or emerge in future projects.
- **The unvetted copy-paste**: Copying paragraphs from online articles directly into the slip-box without semantic translation into your own words.
- **Premature structure**: Building a detailed folder hierarchy before accumulating the individual notes that warrant those categories.

---

## Worked example and scenario

### Scenario: Processing a passage from behavioral economics
You are reading Daniel Kahneman's *Thinking, Fast and Slow* (2011), specifically page 249 on the planning fallacy.

```
Source text (Kahneman 2011, p. 249):
"The planning fallacy is that plans and forecasts are unrealistically close to
best-case scenarios and could be improved by consulting the statistics of
similar cases... We focus on our goal, anchor on our plan, and ignore relevant
base rates."
```

### Step 1: The fleeting note (captured during reading)
You scribble on a pocket scratchpad:
```
Planning fallacy: we anchor on best-case internal narratives and ignore external base rates.
Look up how this connects to software estimation.
```

### Step 2: The literature note (recorded in bibliographic manager)
You record in your bibliographic card for Kahneman (2011):
```
Kahneman, Daniel. 2011. Thinking, Fast and Slow. New York: Farrar, Straus and Giroux.
- p. 249: Planning fallacy occurs when forecasters construct an internal story
  of the specific project instead of consulting external distributional data
  from comparable past cases (reference class forecasting).
```

### Step 3: The permanent note (synthesized for the main slip-box)
You open your main vault and draft a new atomic card:

```markdown
# Reference Class Forecasting Counters the Planning Fallacy

Humans systematically underestimate project completion time and costs because they
evaluate initiatives from an inside perspective: building an optimistic narrative
of how future steps will succeed while ignoring historical failure distributions.

To correct this bias, forecasters must take an outside perspective: identify a
reference class of similar past projects, establish a statistical distribution
of outcomes, and adjust baseline estimates according to objective historical base rates.

Source: [[Kahneman-2011]], p. 249.

Connections:
- Extends [[Cognitive-Biases-In-Engineering]]: Explains why software sprint estimates fail.
- Contrasts [[Optimism-Bias-In-Entrepreneurship]]: Shows when optimism aids initiation but destroys execution.
- Relies on [[Availability-Heuristic]]: Personal narrative is mentally available, while statistical base rates require deliberate cognitive retrieval.
```

### Step 4: Disposal
You recycle the fleeting scratchpad note. The literature note stays in your bibliographic archive. The permanent note is wired into three existing notes in your slip-box.

---

## Key takeaways
1. Distinguish ruthlessly between fleeting notes, literature notes, permanent notes, and structure notes.
2. Flush fleeting notes within 24 to 48 hours. Turn valuable ideas into permanent notes and discard the rest.
3. Keep bibliographic sources separated from conceptual permanent notes.
4. Write permanent notes as self-contained atomic arguments designed to be understood without the source material.

---

## Connects to
- [ch01-zettelkasten-principles.md](ch01-zettelkasten-principles.md): The underlying cognitive architecture and container analogy.
- [ch03-bottom-up-topic-emergence.md](ch03-bottom-up-topic-emergence.md): How permanent notes link into networks and form emergent structure notes.
- [ch04-reading-and-literature-distillation.md](ch04-reading-and-literature-distillation.md): Techniques for active reading and literature note capture.
