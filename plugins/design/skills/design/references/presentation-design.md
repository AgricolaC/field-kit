# Presentation & Office Document Design

Structured workflow for creating presentations (PPTX / HTML decks) and office documents (DOCX, XLSX) where every visual and narrative choice has a clear rationale.

---

## 1. Five-Step Production Workflow

### Step 1: Context (Clarify Before Designing)
Determine:
- **Goal:** What should the audience learn, decide, or do?
- **Audience:** Who is reading or listening, and what is their baseline knowledge?
- **Mode:** Speaker deck `[S]` (max 25 words/slide), Reading deck `[R]` (max 170 words/slide), or Document `[D]` (DOCX/XLSX).
- **Source Material:** Notes, documents, or data containing the verified facts.

### Step 2: Theme & Visual Tone
Pick a built-in theme (or match the client's brand tokens):
- **Executive (Dark):** Background `#1F2937`, Accent `#3B82F6`, Text `#FFFFFF`.
- **Modern (Light):** Background `#FFFFFF`, Accent `#2563EB`, Text `#1E293B`.
- **Minimal (Black & White):** Background `#FFFFFF`, Accent `#000000`, Text `#1A1A1A`.

### Step 3: Plan & Outline
Outline before generating any slides:
- One key message per slide with action titles ("Revenue Doubled in Q1", not "Revenue").
- Match slide types (title, section, content, KPI, closing) to the deck mode.
- Align the narrative arc with one of the storytelling frameworks below.

### Step 4: Generate
Build the artifact with verified local libraries or project tooling (e.g. `python-pptx` / `pptxgenjs` for PPTX, `python-docx` for DOCX, `openpyxl` for XLSX, or HTML/CSS slides rendered to PDF):
- **Adhoc Deck:** Map each slide's title, subtitle, visual form, and speaker notes onto a consistent 16:9 (`1280x720`) grid.
- **Template-Backed Deck:** Inspect the target `.pptx` slide masters and placeholder indices first; fill required placeholders and remove unused optional placeholders rather than inventing an adhoc layout.
- **Documents & Workbooks:** Generate structured DOCX briefs or XLSX models matching the slide narrative and verified data.

### Step 5: Deliver & Visually Inspect
Render slide previews (e.g. LibreOffice -> PDF -> PNG or headless browser screenshots) to inspect text overflow, alignment, and contrast before delivery.

---

## 2. Deck Modes & Visual Vocabulary

- **Speaker `[S]`:** Max 25 words/slide; visual-first; speaker notes carry the detail.
- **Reading `[R]`:** Max 170 words/slide; standalone and self-explanatory.
- **Document `[D]`:** Narrative report (DOCX) or tabular model (XLSX).

| Form | Communicates | Use When |
|---|---|---|
| Chevron chain | Sequence, progress | Steps, phases, timelines |
| KPI cards | Quantified metrics | 1 to 6 load-bearing figures |
| Side-by-side | Contrast, choice | Before/after, pros/cons |
| 2x2 Matrix | Two-axis analysis | SWOT, priority matrices |
| Funnel | Filtering, conversion | Pipelines, funnel drop-off |
| Cycle | Iteration, feedback | Recurring processes |
| Pyramid | Hierarchy, layers | Foundation-to-peak architectures |

---

## 3. Storytelling Frameworks & Narrative Arc

| Goal | Framework | Structure |
|---|---|---|
| Recommend strategy | SCR | Situation -> Complication -> Resolution |
| Analyze problem | SCQA | Situation -> Complication -> Question -> Answer |
| Brief executives | Pyramid | Conclusion first -> Key arguments -> Supporting evidence |
| Sell idea | Problem-Solution | Pain -> Solution -> Proof -> Benefits -> Call to Action |
| Present data | Data Story | Key finding -> Context -> Discovery -> Implication |
| Report progress | Status Report | Status -> Highlights -> Risks -> Next steps -> Asks |

Every deck follows: **Hook -> Build -> Turn -> Resolution -> Echo**.

---

## 4. Layout Invariants & Anti-Patterns

- **Miller's Law:** Max 7 visual elements for Speaker decks, 9 for Reading decks.
- **Data Integrity:** Never invent or pad numbers; transform format, never fabricate data.
- **Focal Point:** Accent color marks only the single most important element on a slide.
- **Two-Slide Buffer:** Separate identical layout types with at least two different visual forms.
- **Anti-Patterns:** Generating slides straight from raw notes without an outline; leaving placeholder text or mock metrics; repeating the same layout twice in a row.
