# Handoff: Video 1 — "Fall of Constantinople" (Kaan)

**Companion to**: `handoff-2026-07-14.md` (meta/process doc). This one has the actual content
details the meta doc deliberately excluded. Ledger row 4 in `IDEAS.md` remains the canonical
record if this doc and the ledger ever disagree.

**Pipeline**: Google AI Studio — Imagen 4 (character reference) → Veo 3.1 (video, native
audio/dialogue/lip-sync, cross-shot consistency via locked reference "Ingredient").

## Character: Kaan

Full character bible (persona, worldview, complete meme lexicon, recurring bits) lives in the
operator's own character-bible document — not reproduced here in full, only what's needed to
execute this video:

- **Identity**: 20-something Turkish content creator, "chronically online toxic-nationalist-gamer
  time-traveler." Treats history as a poorly-balanced multiplayer server; Turkic/Ottoman history
  is his "main account," rival powers are "low-skill tryhards."
- **Visual identity (validated Imagen 4 prompt, reference image confirmed working)**:
  > A cinematic, gritty 35mm filmic photographic portrait. A modern 20-something Turkish Gen-Z
  > male, subtle stubble, messy wavy dark hair, clear skin, defined facial structure. He wears a
  > modern, oversized faded/vintage-wash black hoodie. Relaxed posture, confident and slightly
  > amused expression. High-quality DSLR photography, cinematic rim lighting, blurred subtle neon
  > room background in the distance.
- **Wardrobe rule**: always the black hoodie, regardless of historical setting — the anachronism
  is the joke, not an error to fix.
- **Voice/lexicon touchstones relevant to this video**: "haramball" (chaotic/uncoordinated
  military disaster), direct-address-to-chat framing ("Chat, şu an [location]'teyiz..."),
  grand-strategy-game framing of real historical decisions, a sigh-and-close-out ending pattern
  ("Her neyse... [modern-comfort complaint]... İpi çektik" style).

## Video 1 content: 29 May 1453, Fall of Constantinople

**Existing draft script** (written and voice/delivery-tested on a different pipeline — HeyGen +
a different stock avatar, "Emre" — before the pivot to Kaan/Veo; reused here as a tone reference,
not a finished asset for this pipeline):

> "Aaaahhhh, abi yine geldik bir yere abi... [curious] Bir bakalım... Evet, 29 Mayıs 1453...
> İstanbul surlarındayız. Nevada kafe tarzı. İçeride Bizans sanki haramball paraguay defansı
> yapıyor. Eee, Osmanlı da boş değil. Elimizde koca bir top var, adı Şahi. biz de patlamaya
> hazırız makarayız abi fethederiz abii... [sighs] Yalnız etraf inanılmaz gürültülü ve evde
> rotlamayı tercih edebilirdim. Neyse... hadi birilerine mikrofonumuzu uzatalım."

This already uses "haramball," so there's real tonal overlap with Kaan's established lexicon —
but it predates the full character bible and doesn't use Kaan's specific hook/closer formulas
("Chat, şu an X'teyiz..." / "...İpi çektik") or his other established bits (jestergooning, NPC
references, "vizyon sıfır," the grand-strategy-rage framing). **Whether to reuse this script
as-is or rewrite it fully in Kaan's specific voice is a content decision left to the operator** —
not something to auto-generate here.

**Prior scene-structure draft** (built for HeyGen's Video Agent, not yet adapted for Veo):
alternating Kaan-delivery beats with cinematic B-roll cutaways at the points where the script
names a physical thing — the Theodosian Walls, the Şahi (Orban's) cannon. That structure is
probably still the right shape, but Veo 3.1's actual per-generation and multi-shot capabilities
haven't been confirmed yet (see next steps) — it may support a more integrated single generation
than HeyGen's A-roll/B-roll split required.

## Immediate next steps

1. **Decide the script**: reuse the existing draft as-is, or rewrite it in Kaan's fully
   established voice using his specific hook/closer formulas and lexicon. Operator's call.
2. **Verify Veo 3.1's actual generation limits before planning the full scene sequence**: how
   long is one generation, and can a single prompt produce multiple shots/cuts, or does a
   multi-scene video require separate generations stitched together (via extension/
   first-last-frame interpolation)? This determines whether the prior HeyGen-style scene-by-scene
   breakdown even applies here.
3. **Check actual video-generation rate limits** under the operator's Google subscription in AI
   Studio directly — "free to experiment" doesn't necessarily mean unlimited for compute-heavy
   video generation in practice.
4. **Lock the validated Kaan reference image** as the Veo 3.1 "Ingredient" for character
   consistency.
5. **Run one small test generation first** — a single short line of dialogue with Kaan, before
   committing to the full multi-scene video. This specifically validates native audio/dialogue/
   lip-sync quality on Veo 3.1 + this character, which is an untested combination — the earlier
   "delivery lands" result was on HeyGen + a different avatar and does not carry over
   automatically.
6. Only after step 5 confirms quality, proceed to generating the full sequence.
