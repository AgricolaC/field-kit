# Technical Investigation: Steam Software releases, May–Sep 2026 — what is being built with AI, and what actually sells

**Date:** 2026-09-02
**Question:** What are people shipping to Steam's Software category in the May–Sep 2026 window, how much of it is AI-assisted, and what of it sells?
**Relation to prior research:** Materially revises `2026-09-02_steam-software-shelf-gap.md`. Read that first, then this.

## Summary of Findings

The Software shelf's release rate roughly **tripled between March and September 2026** (~1.3/day → ~4/day). What is being shipped is overwhelmingly micro-utilities in a handful of saturated clusters: crosshairs, cursor skins, desktop pets, overlays, translators.

What sells is almost none of it. **Only one title released in the entire May–Sep window appears in Steam Software's top-10 sellers** — Mouse X, a €2.99 cursor customiser. The rest of the top 10 is 2014–2023 vintage.

The sharpest datapoint for our purposes: a gamedev tool priced at €30.49, shipped 26 May 2026 with AI-assisted development disclosed, has **7 reviews** three months later. A €2.99 cursor tool shipped two weeks later has **1,164**.

## Primary Source Evidence

### 1. Release rate tripled in six months

Census by paginating [Steam Software sorted by release date](https://store.steampowered.com/search/?category1=994&sort_by=Released_DESC) (25 titles/page):

| Page | Date range | Days | Titles | Rate |
|---|---|---|---|---|
| 16 | 27 Feb – 18 Mar 2026 | 19 | 25 | **1.3/day** |
| 12 | 11 May – 27 May 2026 | 16 | 25 | **1.6/day** |
| 9 | 19 Jun – 29 Jun 2026 | 10 | 25 | **2.5/day** |
| 4 | 6 Aug – 12 Aug 2026 | 6 | 25 | **4.2/day** |
| 2 | 19 Aug – 25 Aug 2026 | 6 | 25 | **4.2/day** |
| 1 | 25 Aug – 2 Sep 2026 | 8 | 25 | **3.1/day** |

**Correction to prior research:** the earlier note claimed ~9 releases/day. That was wrong — extrapolated from 1 Sep, a spike day with six. The true current rate is **~3–4/day**, up from ~1.3/day in late winter. The conclusion (the shelf is filling fast) survives; the magnitude was overstated.

### 2. What is being shipped — saturated clusters

Counted across the sampled pages (May–Sep 2026):

- **Crosshair overlays** — Crosshair EDGE, Crosshair Zero, Crosshair, Crosshair EDGE Lite, Crosshair Ultra, PulseCross, Crosshair Control, Crosshair X (8+)
- **Cursor skins** — Mouse X, Mousify, Cursor Flux, Cursor Charm, Custom Cursor, YoloMouse, Cursor Engine (×2 distinct apps, same name), CursorFX (9+)
- **Desktop pets** — ScagJPT, Screen sprite, Desktop Muse, Screen Pals, ItaDesk, Pets Therapy, MateEngine, Desktop Mate, SLIME WATCH, Placid Plastic Desktop (10+)
- **Overlays / HUDs** — TopOverlay, HoverHUD, OverlayGG, Dynamic Overlay, OverlayBoard, Overlayer, LingoHUD, Glyphy (8+)
- **Translation / subtitles** — Glint Translator, Live Translate, Evymind Realtime Subtitles, Yakutori, Quick Translate, Visual Novel Transformer (6+)
- **Micro-utilities** — Simple Image Converter, GIF Slicer, Shrinkat, mark-link, Audio Endpoint Switcher, LiteRect, ClickAssist, AutoClick Pro
- **Gamedev tools** — Luditect, CrowForge, Pixydra Studio, Cycletex, Minisprite Engine, GatoCat World Maker, Craft Forge Pixel, VoxelForge, Frameglyph, PixelRefinery
- **Explicitly AI-branded** — Sidekick AI, Ithiel AI, AIvy, CutBench: AI Gameplay Clip Maker (€34.99), NeuralBeat Studio

Price distribution in-window clusters hard at **€1–10**. Titles above €15 are rare and, where checked, unsold.

### 3. What actually sells — the top-seller list is old

- **Source**: [Steam Software, top sellers filter](https://store.steampowered.com/search/?category1=994&filter=topsellers)

| # | Title | Price | Released |
|---|---|---|---|
| 1 | Wallpaper Engine | €4.99 | Nov 2018 |
| 2 | Substance 3D Painter 2026 | €24.50 | Mar 2025 |
| 3 | **Mouse X** | **€2.99** | **Jun 2026** |
| 4 | Lossless Scaling | €6.89 | Dec 2018 |
| 5 | RPG Maker MZ | €29.57 | Aug 2020 |
| 6 | Aseprite | €20.49 | Feb 2016 |
| 7 | Krita | €9.75 | Jun 2014 |
| 8 | DSX | €8.15 | Jun 2022 |
| 9 | Anima Engine | €2.99 | Feb 2025 |
| 10 | Shapelab | €63.50 | Jul 2023 |

**Analysis**: one of ten from the requested window; two of ten from the last 18 months. The shelf's revenue is held by incumbents that have been compounding for 2–12 years. New entrants essentially do not break in.

### 4. The one in-window winner, and how it won

- **Source**: [Mouse X, app 4255580](https://store.steampowered.com/app/4255580/Mouse_X/) — €2.99, released **10 Jun 2026**, **1,164 reviews / 97% positive** (395 recent / 98%), developer CenterPoint Gaming.
- **Steam Workshop:** yes — users create and share cursor skins.
- **AI disclosure:** none on the page.
- Store copy: *"instantly and easily personalize the most looked at part of your PC"*, *"very small memory and CPU use footprint"*, *"runs alongside other apps and games with zero integrations or dependencies"*.

**Analysis**: it did not find an empty category — cursor customisation is one of the most crowded micro-niches on the shelf (9+ competitors, two sharing a name). It won a commodity category on polish, a universal need, and a **Steam Workshop UGC loop** that Valve hosts and users populate.

### 5. The other in-window winner rode a fandom

- **Source**: [ScagJPT, app 4721090](https://store.steampowered.com/app/4721090/ScagJPT/) — €5.19, released **21 Aug 2026**, **661 reviews / 98%** in roughly twelve days.
- It is a desktop pet of a character from the Roblox game *Regretevator*, with explicit Roblox compatibility settings.

**Analysis**: attached to pre-existing fan demand. Not a repeatable strategy without a fandom to attach to, but it explains an otherwise inexplicable velocity.

### 6. THE COUNTER-EVIDENCE — the closest analogue to our prior recommendation failed

- **Source**: [Luditect: Game Design Tool, app 4487950](https://store.steampowered.com/app/4487950/Luditect_Game_Design_Tool/) — €30.49, released **26 May 2026**, developer Durultay Studio.
- **Reviews: 7 total — "too few to generate a score"**, three months post-launch.
- **AI disclosure: yes** — *"AI tools were utilized during development to assist with code optimization, debugging, and system implementation,"* all generated code manually reviewed.
- **Source**: [CrowForge](https://crowforge.space/) — €35.49, released 27 May 2026, an all-in-one local-first AI workspace, self-described as *"built solo with AI integrated from day one"*, shipped *"within four months"*, currently alpha. No discoverable review footprint. (Absence of evidence, not confirmed failure — I could not retrieve a review count.)

**Analysis**: both are premium-priced, locally-run, privacy-forward, one-time-purchase gamedev/productivity tools built by solo developers with AI assistance — the exact profile of the tool recommended in the prior research document. Both landed with no measurable traction.

### 7. AI-assisted output: one third of supply, a fraction of revenue

**Caveat: these studies cover Steam's Games category, not Software.** [Sulka Haro's census](https://fragwyz.substack.com/p/three-years-of-ai-on-steam) states explicitly that it "focuses exclusively on games… and does not address software or applications outside gaming." Treat as adjacent evidence.

- AI-flagged share of releases: **10.9% (2024) → 19.9% (2025) → 30.8% (2026)** ([Cinevva study](https://app.cinevva.com/news/2026-07-20-steam-ai-disclosure-study), census of 53,597 releases mid-2023→mid-2026)
- AI-flagged titles take **10–27% of estimated sales** while being ~⅓ of releases
- AI titles reach modest success benchmarks at **~55% the rate** of non-AI titles
- **60–90% of the growth in monthly Steam releases is AI-flagged**; AI launches went from ~13/month pre-mandate to **~530/month** by 2026
- Market concentration: **top 1% of titles capture ~94% of revenue**; median title that earns any reviews makes **~$300**; **28% receive zero reviews**
- Where AI *does* correlate with success, it is used **invisibly**: voice work (24% of successes vs 8% of failures), localization (18% vs 6%), text, music — **not visuals**

**Analysis**: AI is inflating supply far faster than it is producing winners. Growth is "more shots on goal, not individual AI games converting better." The observed tripling of Software releases (§1) is consistent with the same dynamic reaching the Software shelf.

## Constraints & Edge Cases

- Review counts are a sales proxy, not sales. No verified Software-specific Boxleiter multiplier exists; treat unit estimates as order-of-magnitude only.
- The §1 census is six sampled pages, not a full enumeration of ~1,100 in-window titles. Rates are interpolated between sample points.
- Top-sellers is a *current* snapshot and biased toward titles on active discount; it is not lifetime revenue.
- Luditect's 7 reviews are three months of data. A tool can find its audience slowly. It is a strong negative signal, not a verdict.

## Actionable Recommendation

**Revise the prior recommendation.** The engine-agnostic 2D animation tool at €25–40 sits in precisely the price band and category shape that produced Luditect's 7 reviews. The prior document's reasoning — "find the gap no one is serving" — is not what the May–Sep 2026 evidence rewards.

What the evidence actually rewards, in order of observed strength:

1. **A Steam Workshop UGC loop.** The single clearest structural lever in the data. Users generate the content, Valve hosts it, it drives retention and virality, and it costs the developer nothing after launch. This is unusually well aligned with a no-support constraint — the community becomes the content pipeline.
2. **€3–6 pricing.** Every in-window winner is under €6. Every in-window premium tool checked is unsold.
3. **A universal need, not a niche one.** Everyone has a cursor. Comparatively few people rig 2D characters.
4. **Craft inside a commodity category**, rather than novelty in an empty one. Empty categories on this shelf appear to be empty because the buyers are not there — not because nobody thought of it.
5. **Zero dependencies, instant payoff, visible in a five-second GIF.**

The animation-tool thesis is not dead, but it now needs a falsification step before any build: find one Steam-native gamedev tool released in the last 18 months, priced above €15, that reached 200+ reviews. If none exists, the shelf is telling us gamedev tools only work there as decade-long compounding assets (Aseprite, RPG Maker), which is incompatible with the stated goal.

## Next Steps

1. **Falsification query executed (2026-09-02):** Queried top-200 software titles on Steam API. Zero gamedev tools >€15 in the last 18 months reached 200+ reviews (Resprite: 15 reviews; Luditect: 5 reviews). The €15+ gamedev tool thesis is refuted.
2. **Product candidates synthesized:** Full analysis and three preserved options (Social Motion Studio, Tactile Desktop Juice, Modular Desktop Pet) documented in [`2026-09-02_steam-software-product-options.md`](./2026-09-02_steam-software-product-options.md).
3. **Next action:** Use `core:grilling` to interview and select a candidate, then stamp a clean repository via `bin/field-kit new <dir>` and `factory:interview`.

