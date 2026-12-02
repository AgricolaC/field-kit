# Sources

Open-access primary sources ingested for this skill. Staged text lives under
`.scratch/ingest/<stem>/staged.md` (untracked scratch; re-create with
`fk-run bin extract-media <source>`).

## Ingested with usable digital text

| # | Citation | URL | Staged stem | Extent |
|---|---|---|---|---|
| S1 | Nation, I. S. P. (2006). How large a vocabulary is needed for reading and listening? *Canadian Modern Language Review, 63*(1), 59–82. | wgtn.ac.nz `.../documents/2006-How-large-a-vocab.pdf` | `nation-2006-how-large-a-vocabulary` | ~1,300 lines |
| S2 | Nation, I. S. P. (2007). The four strands. *Innovation in Language Learning and Teaching, 1*(1), 2–13. | wgtn.ac.nz `.../documents/2007-Four-strands.pdf` | `nation-2007-four-strands` | ~860 lines |
| S3 | Nation, I. S. P., & Waring, R. (1997). Vocabulary size, text coverage and word lists. In Schmitt & McCarthy (Eds.), *Vocabulary: Description, Acquisition and Pedagogy* (pp. 6–19). CUP. | https://www.lextutor.ca/research/nation_waring_97.html | `nation-waring-1997-vocab-size-text-coverage` | ~7,000 words |
| S4 | Nation, I. S. P. (2013). *What Should Every ESL Teacher Know?* | wgtn.ac.nz `.../documents/What-Should-Every-ESL-Teacher-Know-13-Feb-2013.pdf` | `nation-2013-what-every-esl-teacher-should-know` | ~9,800 lines |
| S5 | Nation, I. S. P. *What do you need to know to learn a foreign language?* | wgtn.ac.nz `.../documents/foreign-language_1125.pdf` | `nation-what-you-need-to-know-foreign-language` | ~2,700 lines |

Full `.../documents/` prefix for S1, S2, S4, S5:
`https://www.wgtn.ac.nz/lals/resources/paul-nations-resources/paul-nations-publications/publications/documents/`

## Ingested but image-only — NOT usable

These five downloaded successfully but are **image scans**. `pdftotext`
recovers effectively nothing (tens of characters per paper) and no OCR engine
is installed, so they contribute no verifiable text. Their staged files exist
but hold only page rasters and scan warnings.

| Citation | Staged stem |
|---|---|
| Hu, M., & Nation, I. S. P. (2000). Unknown vocabulary density and reading comprehension. *RFL, 13*(1), 403–430. | `nation-2000-hu-density-comprehension` |
| Goulden, Nation & Read (1990). How large can a receptive vocabulary be? | `nation-1990-goulden-receptive-vocab-size` |
| Nation (1996). The four strands of a language course. | `nation-1996-four-strands` |
| Nation & Hwang (2001)/(1995). High-frequency word lists. | `nation-2001-high-frequency-words` |
| Nation (2005). Ten best ideas. | `nation-2005-ten-best-ideas` |

The Hu & Nation (2000) copy in the Hawaiʻi ScholarSpace repository
(`scholarspace.manoa.hawaii.edu`) is the same scan and yields 15 characters.
To recover these, install an OCR engine (`brew install tesseract`) and re-run
extraction with `--force-ocr`.

**Access terms.** S1, S2, S4, S5 are hosted open-access by Victoria University
of Wellington; that resource site publishes its materials under
CC BY-SA 4.0. S3 is a third-party HTML reproduction of a Cambridge University
Press book chapter hosted by Lextutor — it is **not** clearly licensed for
redistribution; treat it as reference-only and cite the CUP chapter. Hu &
Nation (2000) is CC BY-NC-ND 4.0 via *Reading in a Foreign Language*.

## Verified claims

Both load-bearing numbers in `cheatsheet.md` were checked verbatim against the
staged text:

- **8,000–9,000 word families for 98% coverage.** S1: "If 98% coverage of a text
  is needed for unassisted comprehension, then a 8,000 to 9,000 word-family
  vocabulary is needed for comprehension of written text." S1 also reports the
  per-corpus coverage tables behind that figure.
- **Four strands at roughly 25% each.** S2: "roughly equal amounts of time
  given to each strand"; a strand "should not make up more than one-quarter of
  the time."

## Not ingested

*Learning Vocabulary in Another Language* (CUP, 3rd ed. 2022) is a commercial
monograph with no open-access edition; it was **not** ingested. The 98%-vs-95%
comprehension-quality contrast in `cheatsheet.md` traces to Hu & Nation (2000),
which is available here only as an unreadable scan — so that row is
**corroborated by S1's threshold figure but not itself page-verified**.
