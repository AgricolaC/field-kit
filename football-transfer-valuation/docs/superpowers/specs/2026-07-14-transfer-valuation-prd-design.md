# PRD: Aykırı Değer — Turkish Football Transfer Valuation

**Ledger ID:** 1   **Tracer verdict:** go   **Loop:** manual: after each post, check quote/reply sentiment (methodology pushback vs. generic engagement) + view count at 48h — ~10 min per post, first 5 posts to calibrate   **Scope:** solo

## Channel meta & philosophy

**Channel name: Aykırı Değer** ("Outlier") — the double meaning is the identity: a statistical
outlier, and a take that goes against the grain of forum consensus.

- **Every verdict traces to a number, not a vibe.** The model's output (predicted fair value vs.
  actual fee) is always shown on-screen; narrative adjustments are itemized and capped at ±5%
  each — they can nudge a verdict, never launder pure opinion back in.
- **Rigor is the wedge, not a tax on entertainment.** The bet against the incumbent (Hastalık Bu
  Futbol) isn't "depth beats shallow" outright — it's that "popular but shallow" leaves room for
  take-with-receipts content. The name carries this: an outlier is still legible as a *take*, just
  one that shows its work.
- **Public track record.** Since credibility is the entire differentiator, past verdicts stay
  referenceable — viewers (and critics) can check whether an "overpriced" call aged well. Same
  discipline the ledger's manual verification plan already commits to at the tracer stage.
- **Small honest scope over false authority.** A ~30-transfer comparable set doesn't earn
  certainty it doesn't have — model limitations and comparable-set size are disclosed on-screen
  or in-thread, not hidden behind confident delivery.

## Problem

Turkish football fans argue endlessly about whether a transfer fee was justified, and the
popular incumbent (Hastalık Bu Futbol) settles these arguments with opinion, not data. There is
no channel doing this with an actual model — every existing take is a chart or a vibe, never a
number that could be wrong and checked.

## Audience and form

Phased, per the grill (unchanged by the tracer):

- **Phase 1 (this PRD's target):** the general/casual Turkish football fanbase, encountered as
  short-form clips (Shorts/Reels/TikTok) and as Twitter/X thread replies dropped into live
  transfer-window debates — not a standalone long-form video.
- **Phase 2 (contingent on Phase 1 traction, not part of this build):** stats-curious fans
  (FM/fantasy-football crowd) via 8–12 min YouTube breakdowns.

## User stories

- As a fan arguing online about a transfer, I want a data-backed verdict I can quote or link, so
  I can settle the argument instead of trading opinions.
- As the creator, I want a repeatable pipeline (pull fee + stats → run model → get a verdict
  number) so each new transfer can become content within the news cycle, not weeks later.
- As a returning viewer, I want the model's track record to be checkable (did its "overpriced"
  calls age well?) so the channel earns credibility over time, not just on one lucky take.

## Deep modules

Two small, stable interfaces — the contract tests bind here.

1. **Comparable-transfer dataset** (`comparables.csv`, persists and grows across videos).
   One row per past transfer: `fee, age_at_transfer, position, league_tier, per90_output,
   minutes_sample`. Seeded with ~20–30 historical transfers before video 1 ships, so the first
   video's regression isn't fit on an empty or trivially small set.

2. **Valuation model.**
   - Input: a transfer (fee + player's age, position, league tier, per-90 stats).
   - Core: regression against `comparables.csv` → `predicted_fair_value`, `actual_fee`,
     `%_over_under`.
   - Adjustment layer: a fixed checklist of ≤5 narrative factors (injury history, contract
     length remaining, sell-on clause, squad need, release clause), each capped at ±5%. Adjusts
     the verdict; cannot flip it (regression number stays dominant).
   - Output: `predicted_fair_value, actual_fee, %_over_under, adjustment_factors_applied`.

## Implementation notes

- Solo-scoped, manual per video — no scraping automation or bulk pipeline yet. That is a
  deliberate choice from the tracer (Criterion 6 / Scope): this is a per-transfer, per-video
  workflow, not a large corpus or mechanical build, so routing it through a second harness or
  building automation now would be ceremony.
- Data sourced by hand per transfer: fee from Transfermarkt, per-90 stats from FotMob/Sofascore —
  exactly the path the tracer already proved reachable.
- First video's subject: the Mason Greenwood (Marseille → Fenerbahçe, €45M+€5M) transfer, since
  fee and performance data are already in hand from the tracer (16G/7A, 2,472 min, npxG/90 = 0.46,
  top 8th percentile Ligue 1).
- Verification loop is manual (Criterion 6 came back NO): after each post, check quote/reply
  sentiment and 48h view count per the plan already logged in the ledger.

## Out of scope (YAGNI)

- xG shot-quality model and YOLO video tracking — later-cycle bets from the original pitch,
  neither grilled nor tracered yet.
- Scraping automation or API integration (Sportmonks, Apify, etc.) — revisit only if per-video
  manual pulls become the actual bottleneck.
- Long-form YouTube breakdowns — Phase 2, contingent on Phase 1 traction, not part of this build.
- Any bulk/multi-league database beyond the single `comparables.csv` file.
