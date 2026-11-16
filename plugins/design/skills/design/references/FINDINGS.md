<!--
VENDORED: adapted from upstream; re-derive rather than patching blindly.
  Source:    https://github.com/BarryThrill/design-measure
  Path:      FINDINGS.md
  Commit:    58a6a5f4414c944ad971b22a934ea88b9b206580  (2026-09-05)
  Author:    Barry Aljawari <barry.aljawari@gmail.com>
  License:   MIT
  Adapted:   plugins/design/skills/design/references/FINDINGS.md: unmodified body
-->

# What 350 award-winning sites actually measure at

All figures 1440 px, measured 2026-09-03 with the tools in this repository. Re-measure rather
than cite: the instruments are here and the samples are one command away, and these numbers age
the way any research does.

Three samples, and keeping them apart is the whole point:

- **Site of the Day**, 244 collected / 241 measured. 365 entries a year — the broad field.
- **Site of the Year and Site of the Month**, 113 measured. Twelve a year and one a year — the
  actual ceiling.
- **Category catalogues**, 18 B2B outdoor-furniture and equipment suppliers — the market a real
  project of mine competes in.

---

## The ceiling is quieter than the field below it

| | Year / Month | Day |
|---|---|---|
| Display size, median | **49 px** | 80 px |
| Display : body ratio, median | **4.0** | 5.6 |
| Display weight | 400 dominant, more so | 400 on 104 of 231 |
| Body size, median | 16 px | 16 px |
| Loads a webfont | **73 %** | 94 % |
| Distinct transition durations, median | **4** | 5 |
| Distinct transition easings, median | **6** | 7 |
| Video on the page | **31 %** | 51 % |
| WebGL canvas | 47 % | 53 % |
| Animations running at load, median | 0 | 0 |

Every instinct that says award-level means bigger, louder and more is contradicted. A project
reaching for the daily gallery's 80 px and 5.6× is reaching **past** the ceiling, not toward it.

**Motion lives in transitions, not keyframes.** Median animations running at load is zero in both
samples — a review counting `getAnimations()` alone would report most of these pages as static.

**Two cautions that travel with the table.** Half the top sample carries too little running text
to measure a body size at all (24 of 48 on the type pass), so these are pages where reading is
not the job; take display and motion from them and sweep direct competitors for anything about
reading. And the smaller display sizes partly reflect that — a first screen that is a canvas does
not need 80 px of type to be the loudest thing on it.

---

## There is no typeface to copy

**211 different display families across 231 sites. 198 of them appear exactly once.** The most
frequent is on five sites — two per cent. In the top tier it is starker still: 39 families across
40 sites, 38 appearing once.

Whatever these pages have in common, it is not a font. A project reaching for "the typeface award
sites use" has misread the entire sample. **Distinctiveness is the convention**, which is also why
a family list would be useless as a shopping list and the distribution is the finding.

They do not shout with weight either. Regular outnumbers bold better than three to one on the
display step.

Only 12 of 231 set their display step in a system stack — worth knowing for any contract that
bans webfonts on rights grounds, because the ban is then a decision to look unlike the entire
sample, and it should be made knowingly.

---

## Nobody honours reduced motion. Not even the ceiling.

**Site of the Year / Month: 10 %. Site of the Day: 9 %.**

Of 239 daily entries, 97 animate and change nothing at all under
`prefers-reduced-motion: reduce`.

This is not ignorance at the bottom of the industry. It is left out all the way up. It is
invisible in every screenshot and in every review conducted from stills, and it is the clearest
example in this whole exercise of why a frequency count is evidence of a convention and never
permission to follow one.

Honouring it puts a project ahead of nine tenths of prize-winning work, on a criterion the
Awwwards developer jury also scores.

---

## Nobody uses CSS scroll-driven animation. Zero of 239.

Everything is JavaScript: **Lenis on 65 sites, GSAP on 50, ScrollTrigger on 44**, Barba on 17.
Not one uses `animation-timeline`.

That is not proof the CSS route is wrong — `animation-timeline` runs off the main thread and a JS
scroll loop does not, so the sample is buying browser support and control at a real cost. But it
does mean the CSS route is not what the field does, and anyone recommending it should say so.

**Library detection is a floor, not a census.** It reads globals, and it falls off sharply at the
top: GSAP on 12 of 113 against 50 of 239, Lenis on 3 against 65. Top-tier sites bundle and minify
more aggressively and expose fewer globals. The duration and easing figures come from computed
styles and are unaffected.

---

## "One grammar" means about five durations, not one

The median page declares 5 distinct transition durations and 7 easings, clustered on 0.2–0.6 s
with **0.3 s as the centre** — 156 of 239 sites declare it. Then 0.2 s (111), 0.5 s (110),
0.4 s (103), 0.6 s (85).

One duration everywhere is not what this tier does. Twenty-seven — the observed maximum — is the
failure the award criteria name. Take the band, not the single number.

---

## The composition metric runs backwards, and I published the wrong number first

This is the part worth reading twice.

A first pass over **ten** hand-picked sites suggested that composed pages carry 12–18 distinct
left edges against 4–7 for stacked catalogues. That number went into a reference document and
into a gate. Then the sample got wider:

| | n | left edges, median | sections, median |
|---|---|---|---|
| Site of the Year / Month | 48 | **2.5** | **1.0** |
| Site of the Day | 60 | 4.5 | 7.0 |
| Category / B2B catalogues | 18 | **6.0** | 7.5 |

**The ordering is clean and inverted.** The top tier scores lowest and the catalogues highest, so
a left-edge count is *negatively* correlated with award level. The original figure was ten sites
already judged interesting: **selection dressed as measurement**, which is the exact failure this
whole approach is supposed to prevent.

The section median explains it. The top tier reports **one** structural band, because those pages
are largely not built from content bands at all — a canvas, a scroll-driven sequence, one
continuous surface — and the instrument counts bands. It measures how *conventional* a page's
structure is, and the best work is the least conventional.

**So never use a left-edge count as a quality target, in either direction.** Chasing a high number
builds a catalogue; chasing a low one builds a page with nothing on it. What the number is still
good for is comparing a project against **itself**: three concepts sold as distinct designs that
report the same section count, the same layout signatures and the same edges are one design three
times, and that comparison holds whatever the absolute numbers mean.

---

## Where the instruments stop working

Ten Site-of-the-Year entries captured with `capture-motion`:

| | Observed |
|---|---|
| Zero interactive elements found | **2 / 10** — controls are objects in a canvas, not DOM nodes |
| Screenshot timeout on hover frames | 1 / 10 — heavy WebGL, the page cannot be stilled quickly |
| Controls present, none in the first screen | 1 / 10 |
| Sections detected | median **1** |

A systematic bias, not bad luck. Everything here reads the DOM, and the work at the top of this
field increasingly does not put its interface in the DOM. `check-states` on a canvas site reports
no missing states because it found no states to miss — and "0 interactive elements, clean" is a
report that nothing was looked at.

---

## Method

`collect-awards.mjs` walks the gallery listing and resolves each entry to the live site, one URL
per host — ten entries from one studio's own domain are one data point, not ten. Each page is then
loaded in headless Chromium at 1440×900, consent and newsletter dialogs are dismissed, the page is
scrolled once so lazy sections exist, and the measurement reads computed styles rather than
parsing CSS.

**What this sample can and cannot answer.** A gallery selects for the unusual, so it is a bad
frequency sample for what a market does and it should never enter a competitor sweep. It is the
only valid sample for what a level of craft costs. Two questions, two samples, and confusing them
is how a catalogue ends up with a campaign site's conventions.

**Three claims died against measurement while this was being written**: that award-level means
bigger type, that the composition metric discriminated, and that a hand-picked ten-site reading
was a measurement. Each is corrected above with the numbers that killed it, which is worth more
than if the first guesses had been right.
