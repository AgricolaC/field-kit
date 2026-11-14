---
name: presentation-design
description: Universal presentation and office document workflow covering storytelling, visual vocabulary, and PPTX/DOCX/XLSX generation.
argument-hint: "[deck|document]"
disable-model-invocation: true
---

# Presentation & Office Document Design

A unified workflow for creating professional presentations (PPTX) and office documents (DOCX, XLSX). Every visual and structural choice has a clear rationale.

---

## 1. Five-Step Production Workflow

Follow these steps in order when producing presentations or documents.

### Step 1: Context (Clarify Before Designing)
Determine:
- **Goal:** What should the audience learn, decide, or do?
- **Audience:** Who is reading or listening? What is their baseline knowledge?
- **Mode:** Speaker deck [S] (max 25 words/slide), Reading deck [R] (max 170 words/slide), or Document [D] (DOCX/XLSX).
- **Source Material:** Notes, documents, or data containing the core content.

### Step 2: Theme & Visual Tone
Pick a built-in theme:
- **Executive (Dark):** Background `#1F2937`, Accent `#3B82F6`, Text `#FFFFFF`.
- **Modern (Light):** Background `#FFFFFF`, Accent `#2563EB`, Text `#1E293B`.
- **Minimal (Black & White):** Background `#FFFFFF`, Accent `#000000`, Text `#1A1A1A`.

For custom corporate colors, adjust theme hex values directly in generation arguments.

### Step 3: Plan & Outline
Outline the structure before generating slides:
- One key message per slide.
- Match slide types (title, section, content, KPI, closing) to the selected deck mode.
- Align the narrative arc with one of the storytelling frameworks below.

### Step 4: Generate
Invoke the appropriate document generator:
- **Adhoc PPTX:** Emit slides with title, subtitle, bullets, table/image, and layout hints using `create_pptx`.
- **Corporate Template PPTX:** Always call `plan_presentation` before `create_pptx` to transform content through template slots.
- **Documents & Workbooks:** Generate structured DOCX briefs or XLSX models matching the slide narrative.

### Step 5: Deliver
Present the artifact. Provide a DOCX handout for reading decks. Confirm if adjustments or drill-downs are needed.

---

## 2. Deck Modes & Document Targets

- **Speaker [S]:** Slides support a live speaker. Maximum 25 words per slide. Visual-first. Speaker notes carry the detail.
- **Reading [R]:** Slides stand alone without a presenter. Maximum 170 words per slide. Structured, text-rich, self-explanatory.
- **Document [D]:** Structured narrative reports (DOCX) or tabular financial/operational models (XLSX).

---

## 3. Design Thinking & Visual Forms

### Per-Slide Cognitive Operation
1. **Message:** One message per slide. State conclusions as action titles ("Revenue Doubled in Q1", not "Revenue").
2. **Cognitive Operation:** Compare, sequence, quantify, relate, or feel.
3. **Visual Form:** Match the visual form to the cognitive operation.
4. **Emotion:** Trust, urgency, clarity, or confidence.

### Visual Vocabulary

| Form | Communicates | Use When |
|------|--------------|----------|
| Chevron chain | Sequence, progress | Steps, phases, timelines |
| KPI cards | Quantified metrics | 1-6 load-bearing figures |
| Side-by-side | Contrast, choice | Before/after, pros/cons |
| 2x2 Matrix | Two-axis analysis | SWOT, priority matrices |
| Funnel | Filtering, conversion | Pipelines, funnel drop-off |
| Cycle | Iteration, feedback | Recurring processes |
| Pyramid | Hierarchy, layers | Foundation-to-peak architectures |

---

## 4. Storytelling Frameworks

| Goal | Framework | Structure |
|------|-----------|-----------|
| Recommend strategy | SCR | Situation → Complication → Resolution |
| Analyze problem | SCQA | Situation → Complication → Question → Answer |
| Brief executives | Pyramid | Conclusion first → Key arguments → Supporting evidence |
| Sell idea | Problem-Solution | Pain → Solution → Proof → Benefits → Call to Action |
| Present data | Data Story | Key finding → Context → Discovery → Implication |
| Report progress | Status Report | Status → Highlights → Risks → Next steps → Asks |

### Narrative Arc
Every deck should follow: **Hook → Build → Turn → Resolution → Echo**.
- **Hook:** Bold claim or surprise within the first 8 seconds.
- **Build:** Supporting evidence, context, and data.
- **Turn:** The complication, bottleneck, or contrast.
- **Resolution:** The strategy, answer, or path forward.
- **Echo:** One memorable takeaway and actionable call to action.

---

## 5. Layout & Generation Rules

- **Miller's Law:** Maximum 7 elements for Speaker decks, 9 for Reading decks.
- **Data Integrity:** Never invent numbers. Transform format, never fabricate data.
- **Focal Point:** Accent color marks only the most important element on the slide.
- **Two-Slide Buffer:** Separate identical layout types with at least two different slide forms.
- **Adhoc Canvas:** 1280x720px coordinate space. Elements carry `data-object="true"` and `data-object-type`.
- **Template Constraints:** Required template shapes must be filled. Auto-remove optional empty shapes. Never fall back to adhoc HTML when a corporate template is requested.

---

## 6. Anti-Patterns

- Generating slides straight from raw notes without an approved outline.
- Leaving placeholder text or mock metrics in final output.
- Emitting the same slide layout twice in a row.
- Promising corporate-template ingestion when only built-in themes are configured.
