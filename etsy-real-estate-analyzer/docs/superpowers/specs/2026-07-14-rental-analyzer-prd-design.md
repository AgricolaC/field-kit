# PRD: Etsy Rental Property Investment Analyzer (English/Spanish)

**Ledger ID:** 6   **Tracer verdict:** go   **Loop:** manual: before publishing, a fluent Spanish
speaker reviews all translated terminology, formulas/labels, and the PDF guide — specifically
checking Spain-vs-Latin-America regional variation (e.g. "alquiler" vs "renta," "inmueble" vs
"propiedad") — ~30-60 min one-time review before each publish/update.   **Scope:** solo

## Problem

Etsy real estate investors — English and Spanish-speaking — need a rental property investment
analyzer. Existing Etsy listings that appear to serve Spanish-speaking buyers (surfaced on Etsy's
Spain/es storefront) are confirmed to be English-content spreadsheets auto-translated at the
listing-page level, not genuine localizations — a real, verified gap, not an assumed one.

## Audience and form

Etsy buyers researching rental property investment — landlords and small-scale real estate
investors deciding whether to buy a property — with an explicit named sub-segment of
Spanish-speaking investors (Spain, Latin America, US Hispanic market). Delivered as an Excel +
Google Sheets digital-download listing.

This is explicitly a pre-purchase **investment decision** tool, not an ongoing property-management
/bookkeeping tool — see Out of Scope for why that distinction is deliberate, not an oversight.

## User stories

- As an English-speaking small landlord, I plug in a property's price, financing terms, rent, and
  expenses and get cap rate, cash-on-cash return, NOI, DSCR, and a multi-year IRR/NPV projection,
  so I can decide if this is a good investment.
- As a Spanish-speaking investor, I get the exact same tool with correct, natural Spanish
  financial terminology — not machine-translated — so I'm not stuck hunting for an English-only
  tool or settling for a mistranslated one.
- As a bilingual household/investor, I switch languages instantly within one file, rather than
  buying or maintaining two separate versions.
- As a short-term rental (Airbnb) investor, I want the same analyzer to model nightly-rate income
  instead of monthly rent, so I don't need a separate tool for STR vs. LTR properties.

## Deep modules

Six small, clearly-separated tabs/interfaces — not Listing 1's 14-tab bookkeeping system, not
Listing 2's single-tab-only approach. The label-lookup engine is the one true shared interface
every other tab depends on.

1. **Language/Label Lookup Engine** — a reference tab holding a label-key table (label ID →
   English text, Spanish text), driven by a single "Language" selector cell (dropdown:
   English/Español) via lookup formulas. Every user-facing label in the workbook routes through
   this table — nothing is hardcoded in either language. This is the actual differentiator and
   the interface every other tab consumes.
2. **Inputs/Assumptions Tab** — purchase price, financing terms (down payment %, interest rate,
   loan term), operating expenses (property tax, insurance, maintenance, property management %),
   vacancy rate, currency-symbol selector (label only — see Out of Scope), and a rental-type
   toggle (Long-term / Short-term) that switches the income model: monthly rent (LTR) vs. nightly
   rate × occupancy % × cleaning fees (STR).
3. **Calculation Engine** — Cap Rate, Cash-on-Cash Return, NOI, DSCR, multi-year cash flow
   projection, IRR/NPV — computed against whichever income model (LTR/STR) is active in Inputs.
   Competitive-parity feature set; no analytical depth beyond this (see row 5's kill reason — more
   rigor is not what this category's reviews reward).
4. **Calculator/Dashboard Tab** — single-page KPI view plus charts, respecting the selected
   language. Multi-property analysis is handled by duplicating this tab per property (Listing
   2's simple approach), not a dedicated multi-property bookkeeping system.
5. **Sample Data Tab** — a pre-filled mock property so buyers see the tool working before entering
   their own numbers.
6. **PDF Guides (×2)** — separate English and Spanish guides (not one combined bilingual
   document), each covering setup, metric explanations, and the LTR/STR toggle, at a page count
   matching category norms (~15+ pages).

## Implementation notes

Solo-scoped. Built with native Excel formulas only — no VBA/macros, which keeps the product easy
to troubleshoot (a plus buyers already reward in this category) and keeps Google Sheets parity
straightforward, since Sheets can't run VBA anyway. The same file is mirrored into a matching
Google Sheets version — unlike row 5's Monte Carlo tool, this uses deterministic multi-year
projections, not volatile Monte Carlo recalculation, so Sheets handles it fine.

Manual verification loop (already logged in the ledger, Criterion 6): before publishing, a fluent
Spanish speaker reviews all translated content — labels, formulas, the PDF guide — specifically
checking Spain-vs-Latin-America regional terminology variation, not just generic Spanish
correctness.

Realistic revenue expectation: calibrated against SheetworksStudio (row 5's competitor — an
execution-competent, AI-assisted volume seller) at ~$14k gross over 15 months across 444
listings, roughly one sale per listing. A single flagship listing competing on execution +
localization should be expected to land in a similarly modest range, not a breakout number — go
in with that expectation, not a hopeful one.

## Out of scope (YAGNI)

- **Real multi-currency conversion** — a currency-symbol selector only (€, $, MX$, etc.), no
  exchange-rate logic. Avoids the same jurisdiction/tax-complexity trap row 5's original analysis
  flagged (a wrong regional assumption becomes a 1-star review).
- **Jurisdiction-specific tax calculations** — deliberately excluded for the same reason.
- **Analytical depth beyond competitive parity** — no Monte Carlo stress-testing, no sensitivity
  analysis beyond the standard metric set. The differentiator here is localization, not rigor —
  row 5 already showed rigor isn't what this category's reviews reward.
- **Ongoing property-management/bookkeeping features** — tenant ledger, lease tracker, mileage
  log, maintenance log, a dedicated multi-property bookkeeping system (Listing 1's product
  category). This serves a fundamentally different moment (managing rentals already owned) than
  our named audience (deciding whether to buy) — adding it would dilute the localization
  differentiator under an orthogonal feature set, not strengthen the product.
- **Languages beyond English/Spanish** for this first version.
- **Portfolio-level/cross-property comparison tooling** beyond simple tab duplication — a
  potential separate future product, not this one.
