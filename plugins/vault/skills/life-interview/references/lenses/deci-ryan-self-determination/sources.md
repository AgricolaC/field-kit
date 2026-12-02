# Sources

Open-access primary sources ingested for this skill. Staged text lives under
`.scratch/ingest/<stem>/staged.md` (untracked scratch; re-create with
`fk-run bin extract-media <source>`).

| # | Citation | URL | Staged stem | Extent |
|---|---|---|---|---|
| S1 | Ryan, R. M., & Deci, E. L. (2000). Self-determination theory and the facilitation of intrinsic motivation, social development, and well-being. *American Psychologist, 55*(1), 68–78. | https://selfdeterminationtheory.org/SDT/documents/2000_RyanDeci_SDT.pdf | `ryan-deci-2000-sdt-amerpsych` | 11 pp, ~9,800 words |
| S2 | Ryan, R. M., & Deci, E. L. (2000). Intrinsic and extrinsic motivations: Classic definitions and new directions. *Contemporary Educational Psychology, 25*(1), 54–67. | https://selfdeterminationtheory.org/SDT/documents/2000_RyanDeci_IntExtDefs.pdf | `ryan-deci-2000-intext-definitions` | ~700 lines |
| S3 | Ryan, R. M., & Deci, E. L. (2020). Intrinsic and extrinsic motivation from a self-determination theory perspective. *Contemporary Educational Psychology, 61*. (Author preprint.) | https://selfdeterminationtheory.org/wp-content/uploads/2020/04/2020_RyanDeci_CEP_PrePrint.pdf | `ryan-deci-2020-cep-preprint` | ~1,500 lines |
| S4 | Ryan, R. M., & Deci, E. L. (2022). Self-Determination Theory. In *Encyclopedia of Quality of Life and Well-Being Research*. Springer. | https://selfdeterminationtheory.org/wp-content/uploads/2023/01/2022_RyanDeci_SDT_Encyclopedia.pdf | `ryan-deci-2022-sdt-encyclopedia` | 7 pp, ~4,400 words |

**Access terms.** All four are author-hosted reprints/preprints published by the
authors on selfdeterminationtheory.org for scholarly use. Quote with
attribution; do not redistribute the PDFs from this repo.

**Extraction note.** S1 and S4 are two-column journal layouts; default
`pdftotext` interleaved the columns, so both were re-extracted with per-column
crops at auto-detected gutters. S4 additionally carried a vertical margin
running-title that deposited one stray glyph per line; those were stripped.
Ligatures were normalised corpus-wide (`identiﬁed` → `identified`), without
which grep-based slicing silently misses terms.

## Coverage

The **organismic integration continuum** — amotivation, external, introjected,
identified, and integrated regulation, through to intrinsic motivation — and
the three basic psychological needs (autonomy, competence, relatedness) were
verified present in the staged text of S1 and S4.

## Not ingested

*Self-Determination Theory: Basic Psychological Needs in Motivation,
Development, and Wellness* (Guilford, 2017) is a commercial 800-page treatise
with no open-access edition; it was **not** ingested. The six mini-theories are
covered only as far as S1–S4 treat them; claims traceable solely to the 2017
book are **not** page-verified.
