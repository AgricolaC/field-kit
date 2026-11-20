---
name: director
description: "Author 6-slot art direction briefs, enforce intentionality over AI clutter, critique iterations as an art director, and compile multimodal production decks (brand, story, image, sound)."
disable-model-invocation: true
---

# Studio Director

Unified creative direction hub for intentional image generation, narrative micro-shot decomposition, brand aesthetic constitutions (`StyleMatrix`), dual-scale critique loops, and compiled multimodal production decks.

For executable local motion graphics and MP4 export, use [`studio:openfilm`](../openfilm/SKILL.md).

## Dispatch Table

| Task Scope | Load Reference |
|---|---|
| Core art-direction rules & anti-cliché catalog | [`references/art-direction-principles.md`](references/art-direction-principles.md) |
| Full 6-slot brief anatomy specification | [`references/6-slot-spec.md`](references/6-slot-spec.md) |
| Macro thumbnail + 1:1 crop critique rubric | [`references/dual-scale-eval.md`](references/dual-scale-eval.md) |
| Brand positioning & `StyleMatrix` aesthetic tokens | [`references/brand-strategy.md`](references/brand-strategy.md) |
| Narrative beats & 2 to 4s micro-shot decomposition | [`references/story-engine.md`](references/story-engine.md) |
| Keyframe & motion deck compilation (`compile-brief`) | [`references/image-pipeline.md`](references/image-pipeline.md) |
| 5-part physical acoustic Foley & ambient scoring | [`references/sound-pipeline.md`](references/sound-pipeline.md) |

---

## 1. Core Invariants & Four Operational Rules

> 1. *Design should look intentional, not merely impressive.*
> 2. *Detail should reveal the nature of the subject, not advertise the generator.*
> 3. *Intentional complexity over visual noise.*

1. **Affirmative Physical Physics (No Keyword Soup or Negative Prompt Bans):** Comma-separated tag stacks (`masterpiece, 8k`) degrade cross-attention on Diffusion Transformers (DiTs), and negative prompt strings (`"no rim lights, no neon"`) trigger semantic attention leakage. Keep brand prohibitions inside the review/lint `StyleMatrix` ([`references/brand-strategy.md`](references/brand-strategy.md)), and translate them into **affirmative physical physics** in the prompt (e.g., *"matte ambient occlusion, flat diffuse daylight"*).
2. **Two Operational Budgets:**
   - **Entity Budget (1+1 Rule):** 1 primary focal subject + 1 secondary contextual prop. Everything else is quiet negative space or broad environmental planes.
   - **Material Budget:** Max 2 to 3 physical materials per frame (e.g., *linen + oiled oak + raw slate*).
3. **6-Slot Anatomy** (details in [`references/6-slot-spec.md`](references/6-slot-spec.md)):
   - **Subject** (physical markers, clothing, wear) · **Action** (active verb + prop) · **Setting** (depth, negative space) · **Lighting** (directional source, Kelvin, resting shadows) · **Composition** (optics, single focal point) · **Medium** (grounded film stock or physical print process).
4. **Decouple Variables via Reference Parameters:** Pass identity via `--cref <URL> --cw 0` (or PuLID), style/palette via `--sref <URL> --sw <weight>`, and enclose literal in-image typography in `"QUOTES"` with zero filler taglines.

---

## 2. Authoring a Brief

1. Clarify vague creative intent; ground visual tokens in a `StyleMatrix` ([`references/brand-strategy.md`](references/brand-strategy.md)) and scene beats in micro-shots ([`references/story-engine.md`](references/story-engine.md)).
2. Write the brief markdown matching `plugins/studio/scripts/compile-brief`:
```markdown
# Art Direction Brief: <Scene Title>

- Subject: <Physical description; 1+1 Entity Budget>
- Action: <Active posture and prop interaction>
- Setting: <Environment, depth, quiet negative space>
- Lighting: <Directional sources, Kelvin, resting shadows>
- Composition: <Focal length, angle, single focal point>
- Medium: <Film stock or physical print technique>
- Materials: <Max 2-3 physical materials>
- In-Image Text: <Optional "QUOTED" text>
- Character Ref: <URL or assets/characters/<id>.png>
- Character Weight: 0
- Style Ref: <URL or local path>
- Style Weight: 200
- Aspect Ratio: 16:9
- Version: 7

## Revision History
### Iteration 1
- Initial brief compiled from concept.
```

---

## 3. Dual-Scale Critique Loop

Stop treating generation as a slot machine. After every generation:

1. **Inspect at Dual Scale** ([`references/dual-scale-eval.md`](references/dual-scale-eval.md)):
   ```bash
   plugins/studio/scripts/inspect-image <path_to_image> --output-dir <review_dir>
   ```
   - **Macro (256px thumbnail + 3-value luminance map):** Single dominant focal point, silhouette readability, negative space.
   - **Micro (100% 1:1 crops):** Material differentiation, dark resting shadows, zero rim-light halos, restrained microcontrast.
2. **Emit Critique Card:** State Macro Check, Micro Check, Preserved Elements, and Root-Cause Correction (affirmative physical adjustment).
3. **Log Revision Delta:** Append the preserved elements, root cause, and correction under `## Revision History`.

---

## 4. Compile to Option A Production Deck

Validate against `brief_linter.py` and compile keyframes, motion vectors, Foley cues, and ambient beds (see [`references/image-pipeline.md`](references/image-pipeline.md) and [`references/sound-pipeline.md`](references/sound-pipeline.md)):

```bash
plugins/studio/scripts/compile-brief brief.md --output decks/scene_01.md
```
