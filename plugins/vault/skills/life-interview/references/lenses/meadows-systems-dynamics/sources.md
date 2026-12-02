# Sources

Open-access primary sources ingested for this skill. Staged text lives under
`.scratch/ingest/<stem>/staged.md` (untracked scratch; re-create with
`fk-run bin extract-media <source>`).

| # | Citation | URL | Staged stem | Extent |
|---|---|---|---|---|
| S1 | Meadows, D. H. (1999). *Leverage Points: Places to Intervene in a System.* Hartland, VT: The Sustainability Institute. | https://donellameadows.org/wp-content/userfiles/Leverage_Points.pdf | `meadows-leverage-points-1999` | 21 pp, ~10,500 words |

**Access terms.** S1 is distributed at no charge by the Donella Meadows Project /
Academy for Systems Change. It carries no explicit open licence; it is freely
published for reading and citation. Quote with attribution; do not redistribute
the PDF from this repo.

**Extraction note.** S1 is a two-column magazine layout. Default `pdftotext`
interleaves the columns and destroys phrase continuity, so it was re-extracted
with per-column crops (`-x/-W` at the x=72 / x=270 gutter, `-layout`), then
ligatures and smart punctuation were normalised so grep-based slicing works.

## Coverage

S1 is the primary source of the **12 leverage points** hierarchy. All twelve
ranks in `cheatsheet.md` were verified verbatim against the staged text
(summary list plus the per-point discussion sections).

## Not ingested

*Thinking in Systems: A Primer* (Chelsea Green, 2008) is a commercial monograph
with no open-access edition; it was **not** ingested. Material in this skill
that derives from the book rather than S1 — notably the stock-and-flow
accounting treatment and the system archetypes diagnostic matrix — remains
synthesis from secondary knowledge and is **not** page-verified.
