# Technical Investigation: What can a solo builder ship on Steam/itch.io that fills a verifiable market gap?

**Date:** 2026-09-02
**Question owner:** Berk
**Constraints given:** no audience, no recurring support burden, one-time purchase, solo build, platform-run discovery.

## Summary of Findings

Steam's **Software** category holds 2,575 titles against a games catalogue of ~125,000+ — roughly 50x less crowded, with a payment rail, refund system and search engine already built. Craft-driven creative tools compound there for a decade: Aseprite has ~514,000 paid copies, ~$14.9M gross / ~$4.4M net, and still showed **6,626 peak concurrent users** ten years after launch. A solo dev shipping a €5.49 desktop toy in April 2025 (MateEngine) reached 974 reviews at 97% positive in 17 months.

The single clearest supply gap: **there is no 2D skeletal or procedural animation tool on Steam at all.** Spine sells direct at $379, Creature at $50, DragonBones is free and aging — none are on the shelf where Aseprite's 1-2M owners already shop. Adjacent to it, "game feel / juice" tooling exists **only as engine-locked plugins** (e.g. FeelCraft for Unity), never as a standalone, engine-agnostic tool.

## Primary Source Evidence

### 1. The Software shelf is ~50x less crowded than Games

- **Source**: [Steam store search, category1=994 (Software)](https://store.steampowered.com/search/?category1=994)
- **Verbatim**: `"2,575 results match your search"`
- **Cross-check**: [Steam catalogue size, Jan 2026](https://hi-tech.ua/en/nearly-70-new-titles-daily-steam-is-flooded-with-games-in-2026/) — 234,984 total titles; a narrower August 2026 count of actively purchasable listings puts the live library at ~125,000.
- **Analysis**: Competition density is one to two orders of magnitude lower than Games. This is the structural reason to prefer a tool over a game.

### 2. …but the window is closing, fast

- **Source**: [Steam Software sorted by release date](https://store.steampowered.com/search/?category1=994&sort_by=Released_DESC)
- **Observed**: 1 Sep 2026 alone shows six new software releases (Screen Pals, VoIPVault, ItaDesk, TopOverlay, Pixydra Studio, Simple Image Converter, PulseCross). Late-August cadence runs ~9/day.
- **Analysis**: The uncrowded shelf is being discovered. Whatever moat exists must be craft, not category choice — the category advantage has maybe a year left.

### 3. Over half of Steam software has zero reviews

- **Source**: same category, [sorted by review count](https://store.steampowered.com/search/?category1=994&sort_by=Reviews_DESC) — `"1,106 total results"` against 2,575 unsorted.
- **Analysis**: The review sort appears to exclude titles with no reviews, implying ~57% of Steam software never gets a single one. **Unverified inference** — the delta could be regional or filter-related. Treat as directional, not established.

### 4. Craft-driven tools compound for a decade

- **Source**: [Aseprite on Steam](https://store.steampowered.com/app/431730/Aseprite/) — €20.49, **12,126 reviews, 99% positive**, released 22 Feb 2016, Igara Studio.
- **Source**: [SteamSpy 431730](https://steamspy.com/app/431730) — owners **1,000,000–2,000,000**; **peak concurrent yesterday 6,626**; followers 48,873.
- **Source**: [Video Game Insights / revenue estimates](https://steam-revenue-calculator.com/app/431730/aseprite) — ~514,000 paid copies, ~$14.9M gross, ~$4.4M net to developer.
- **Analysis**: 6,626 concurrent users on a ten-year-old *tool* is the load-bearing number. It proves gamedev-tool buyers live on Steam in volume and use what they buy daily. Aseprite won on feel, not feature count.

### 5. A recent solo launch reached ~1k reviews in 17 months

- **Source**: [MateEngine on Steam](https://store.steampowered.com/app/3625270/MateEngine/) — €5.49, **974 reviews, 97% positive**, released 16 Apr 2025, developer Shinyflvres.
- **Analysis**: Proof the shelf still works for an unknown solo dev shipping a small, visually immediate tool. Note the price point: recent entrants cluster at €2–10 while Aseprite holds €20.49.

### 6. The median outcome is poor — this is a power law

- **Source**: [Steam revenue data, 2026](https://www.steampageanalyzer.com/blog/how-much-does-steam-game-make) — median Steam title grosses **$5,000–$15,000 lifetime**; top 5% gross over $2M.
- **Analysis**: Tier 3 source, directionally consistent with everything else. Any plan must survive the median case, not assume the tail.

### 7. itch.io is a discovery channel, not a revenue channel

- **Source**: [itch.io top-rated tools](https://itch.io/tools/top-rated) — Medieval Fantasy City Generator (free, 3,567 ratings), Wigglypaint (free), One Page Dungeon (free), Godot (free), ChipTone (free), Tiled (free). **Aseprite at $19.99 is the only paid entry in the top 8.**
- **Analysis**: Do not plan to earn on itch. Use it for a free demo, devlog and community; sell on Steam.

### 8. THE GAP — no 2D skeletal/procedural animation tool exists on Steam

- **Source**: [Steam Software, term=animation](https://store.steampowered.com/search/?category1=994&term=animation) — 922 results, all sprite/flipbook/voxel/pixel: Aseprite, Retro Sketch, Flips, Bit - Animation Editor, Anima Toon. **No skeletal rigging tool.**
- **Source**: [2D skeletal animation landscape 2026](https://www.armanimation.com/post/best-2d-skeletal-animation-software-in-2026-free-paid-options-compared) — Spine Professional **$379 one-time**, "considered expensive for indie developers"; DragonBones free/open-source (Tencent); Creature Basic $50; Spriter. **None distribute on Steam.**
- **Analysis**: A category with proven paid demand, an established $379 price anchor, and zero presence on the shelf where its buyers already have wallets on file.

### 9. Game-feel tooling is engine-locked, never standalone

- **Source**: [FeelCraft devlog](https://codingmojo.itch.io/feelcraft/devlog/960064/v100-initial-release) — "ultimate tool **for Unity**… bring your non-rigged models to life with seamless game feel."
- **Source**: [Game feel technique survey](https://valdemird.com/blog/game-feel-on-the-web/) — names the primitives: "spring-damper systems for secondary motion, procedural IK for foot placement, and wiggle bones for soft-body feel"; squash-and-stretch "does more for liveliness than any other."
- **Analysis**: Every existing answer is a plugin bound to one engine, requiring the buyer to already own and use that engine. An engine-agnostic tool that exports **baked frames** serves Unity, Godot, Unreal, GameMaker, Löve and custom engines simultaneously.

## Constraints & Edge Cases

- **Runtime integration is the support trap.** Spine's cost is not the editor, it's maintaining runtimes for a dozen engines. Any tool exporting a *runtime format* inherits permanent integration support. Exporting **sprite sheets / PNG sequences / GIF** eliminates this entirely — and is what makes the supportless constraint survivable.
- **Scope creep toward Spine is the failure mode.** Mesh deformation, IK solvers, and skinning are where the decade went. A secondary-motion tool must refuse them.
- **"No competitor" can mean "no demand."** Falsifier: Aseprite's 6,626 concurrent and 48,873 followers establish the buyer pool is present on Steam. The absence of a skeletal tool is better explained by Spine's incumbency and direct-sales habit than by absent demand — but this remains the thesis's weakest joint.
- **Price anchoring.** Recent Steam software clusters at €2–10; Aseprite sustains €20.49. A craft-heavy tool should anchor near Aseprite, not near the €2.99 utilities, or it trains buyers to expect throwaway quality.
- **AI-generation tools are the wrong fight.** The audio and asset gaps are real but closing toward server-backed AI SaaS (ElevenLabs SFX, Stable Audio), which requires infrastructure, subscriptions and support — the exact opposite of the stated constraints.

## Actionable Recommendation

Build an **engine-agnostic secondary-motion / game-feel tool** for 2D sprites: import existing sprites or simple bone chains, apply spring-damper secondary motion (squash-and-stretch, follow-through, wiggle, overshoot, impact response), preview live, and export baked sprite sheets, PNG sequences or GIF.

Why this specific shape:

1. It is the one niche where the rarest skill on hand — spring physics and motion craft (`design:animate`, `design:overdrive`, `design:delight`) — *is* the product rather than the polish.
2. Baked-frame export means no engine runtime, no integration matrix, no support tail. The supportless constraint becomes a design decision, not a hope.
3. Engine-agnostic beats every existing answer, all of which are Unity-locked plugins.
4. Scope is a fraction of Spine: no IK solver, no mesh deformation, no skinning, no runtime.
5. It sells from a five-second looping GIF, which is exactly how Steam software store pages convert.
6. It sits beside Aseprite in the same buyer's cart rather than competing with it.

**Do not** attempt a Spine competitor. **Do not** ship a Unity asset. **Do not** add a server.

## Next Steps

1. Falsify the demand assumption before building — the weakest joint is §8's inference. Interview or survey indie devs; check whether Spine's price is genuinely the blocker or whether skeletal animation is simply niche.
2. Narrow to a precise v1 feature set under `core:brainstorming`, then spec.
3. flow's on-ramp 2 routes next to `rigor:socratic` and `rigor:referee` for adversarial pressure on this thesis. **The `rigor` plugin is currently switched off** — enable it or the step is unavailable; do not substitute a neighbouring skill.
