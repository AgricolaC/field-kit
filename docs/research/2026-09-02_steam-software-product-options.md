# Technical Investigation: Steam Software Product Options — Post-Falsification Synthesis

**Date:** 2026-09-02  
**Question owner:** Berk  
**Parent investigations:** 
- [`2026-09-02_steam-software-shelf-gap.md`](file:///Users/berkcalisir/dev/field-kit/docs/research/2026-09-02_steam-software-shelf-gap.md) (Original thesis: €25–40 gamedev animation tool)
- [`2026-09-02_steam-software-may-sep-2026.md`](file:///Users/berkcalisir/dev/field-kit/docs/research/2026-09-02_steam-software-may-sep-2026.md) (Tripling release rate, premium failure counter-evidence)

---

## 1. Resolution of the Falsification Gate

The prior investigation established a hard falsification criterion:
> *"Find one Steam-native gamedev tool released in the last 18 months, priced above €15, that reached 200+ reviews. If none exists, the shelf is telling us gamedev tools only work there as decade-long compounding assets (Aseprite, RPG Maker)..."*

### Programmatic Census Results (Steam Store API, Category 994)

Querying the top 200 most-reviewed titles on the shelf yielded a definitive result:

1. **The €15+ Gamedev Tool Thesis is Refuted:**
   - **Resprite** ([app 3146020](https://store.steampowered.com/app/3146020/)): Released 10 Jun 2025 (15 months ago), €25.49 pixel art & sprite animation tool. Total reviews: **15**.
   - **Luditect** ([app 4487950](https://store.steampowered.com/app/4487950/)): Released 26 May 2026, €30.49 game design tool. Total reviews: **5**.
   - **CrowForge** ([app 4656350](https://store.steampowered.com/app/4656350/)): Released 27 May 2026, €35.49 solo AI workspace. Total reviews: **1** (negative).
   - **picoCAD 2** ([app 3675940](https://store.steampowered.com/app/3675940/)): Released 16 Mar 2026, €14.79 low-poly 3D tool. Total reviews: **144** (despite a massive existing cult following from itch.io and Twitter).

2. **The Validated Outliers (What actually converts in 2025–2026):**
   - **Mouse X** ([app 4255580](https://store.steampowered.com/app/4255580/)): Released 10 Jun 2026, **€2.99**, **492 reviews** (97% positive). Cursor customization driven by a **Steam Workshop UGC loop**, zero config, and tiny memory footprint.
   - **ScagJPT** ([app 4721090](https://store.steampowered.com/app/4721090/)): Released 21 Aug 2026, **€5.19**, **661 reviews** (98% positive). Desktop pet attached to pre-existing Roblox fandom demand.
   - **MateEngine** ([app 3625270](https://store.steampowered.com/app/3625270/)): Released 16 Apr 2025, **€5.49**, **974 reviews** (97% positive). Interactive desktop companion.
   - **EmoteLab** ([app 4301100](https://store.steampowered.com/app/4301100/)): Released 01 Feb 2026, **€8.79**, **564 reviews** (97% positive). Character & animated emote creator for Discord, Twitch, and chats.

**Conclusion:** The shelf rewards **€3–9 utilities, creator tools, and desktop artifacts** with immediate visual payoff, zero support overhead, and community loops.

---

## 2. The Three Preserved Product Candidates

All three candidates honor the foundational constraints: *no audience, no recurring support burden, one-time purchase, solo build, platform-run discovery, craft-driven moat*.

```
+-----------------------------------------------------------------------------------+
|                           THE VALIDATED ARCHETYPE                                 |
|          Price: €3–9 | Footprint: <20MB RAM | Discovery: 5-Second GIF             |
|                  Zero-Support Tail | Community Content Loop                       |
+-------------------------+-------------------------+-------------------------------+
                          |                         |
                          v                         v
                   [ OPTION 2 ]              [ OPTION 3 ]
   [ OPTION 1 ]   Tactile Desktop Juice    Modular Desktop Pet
  Social Motion   (Mouse X Evolution)     (MateEngine Evolution)
  (EmoteLab Path) €2.99 – €4.49           €4.99 – €5.99
  €6.99 – €8.99   Native OS hooks,        Zero-CPU pet container,
  Spring emotes,  cursor trails,          100% community rigs,
  Discord/Twitch  micro-haptics           fandom adoption
```

---

### Option 1: Social Motion / Animated Emote Studio
*Direct evolution of the animation thesis, redirected from gamedev to the social creator market.*

- **In one sentence:** A spring-physics character and emote animator that turns static images and drawings into expressive, bouncing stickers, APNGs, and GIFs for Discord, Twitch, and chat.
- **What it is NOT:** It is NOT an engine-integrated gamedev tool (no Spine runtimes, no IK solvers, no Unity/Godot plugins to maintain).
- **Target Audience:** Streamers, Discord community moderators, VTuber fans, digital illustrators, and casual creators.
- **Price Point:** €6.99 – €8.99 (one-time purchase).
- **The Core Moat:** Emil spring physics (`bounce`, `squash-and-stretch`, `overshoot`, `wiggle`, `shake`), 60fps real-time preview, zero-friction 1-click export formatted strictly to Discord/Twitch size and byte limits.
- **Steam Workshop UGC Loop:** Users share custom physics presets, emote templates, and facial feature sticker packs.
- **Why it fits the zero-support constraint:** It exports standard baked media (GIF, APNG, WebP, sprite sheet). No engine runtime means zero compatibility tickets.

---

### Option 2: Tactile Desktop Juice & Pointer FX
*Direct evolution of the Mouse X commodity pattern, elevated by high-end motion craft.*

- **In one sentence:** A featherweight desktop enhancement utility that brings game-feel juice—spring-damper cursor trails, impact click sparks, ripple shaders, and subtle micro-haptic sound effects—to daily desktop navigation.
- **What it is NOT:** It is NOT an invasive DLL injector or game cheat; it is NOT a plain cursor-skin PNG switcher (it is dynamic physics and tactile juice).
- **Target Audience:** PC gamers, aesthetic desk setup enthusiasts, Wallpaper Engine and Mouse X buyers.
- **Price Point:** €2.99 – €4.49 (impulse buy).
- **The Core Moat:** Imperceptible resource usage (<15MB RAM, 0.0% idle CPU), native low-level input hooks, fluid spring-damper cursor physics, and tasteful UI sound design.
- **Steam Workshop UGC Loop:** Community authors custom particle shaders, cursor trail presets, click-impact effects, and sound themes.
- **Why it fits the zero-support constraint:** Self-contained native utility running alongside existing apps with zero external dependencies.

---

### Option 3: Workshop-First Modular Desktop Companion
*Learning from ScagJPT (Roblox fandom) and MateEngine (974 reviews).*

- **In one sentence:** A lightweight, physics-reactive desktop companion runtime whose character library, animations, and voice clips are entirely hosted and expanded by the Steam Workshop community.
- **What it is NOT:** It is NOT a proprietary single-character mascot game; it is an open, unbundled desktop container that outsources all character art and content creation to fandoms.
- **Target Audience:** Anime communities, VTuber fans, gamers wanting interactive screen companions.
- **Price Point:** €4.99 – €5.99.
- **The Core Moat:** Physics-reactive dragging/dropping, multi-monitor window climbing, sandboxed sprite state machine, and zero developer content maintenance.
- **Steam Workshop UGC Loop:** Community builds and uploads characters (from anime, VTubers, indie games). The developer never faces a content treadmill.
- **Why it fits the zero-support constraint:** The client parses strict, safe JSON + PNG packages. Content moderation and variety are handled by the Steam community.

---

## 3. Stamping & Lifecycle via `field-kit`

Per [AGENTS.md](file:///Users/berkcalisir/dev/field-kit/AGENTS.md):
> *"field-kit is two things sharing one repository. A workbench... A stamp. `bin/field-kit new <dir>` starts a project, and `factory:interview` writes its values from what a human said... What it emits stands alone: a stamped project does not depend on field-kit and never reports back to it."*

When one of these three options is selected for execution:
1. **Stamp:** Execute `bin/field-kit new <target-dir>` into a clean directory outside of `field-kit`.
2. **Interview:** Run `factory:interview` with Berk to extract the specific commitments, non-negotiables, and verification command (`check.sh`).
3. **Seed Project Skills:** The stamped repository will independently pull in only the skills it reaches for (e.g. `tauri-v2`, `emil-design-eng`, `steamworks-workshop`). No unused workbench bloat carries over.
