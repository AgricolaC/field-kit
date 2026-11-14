---
name: story-engine
description: "Scriptwriting, narrative world-building, character consistency bibles, and micro-shot decomposition."
disable-model-invocation: true
---

# Story Engine: Narrative Decomposition

Decomposes dramatic scenes and storyboards into synchronized sequences of micro-shots (2–4 seconds each) for generative film production.

---

## 1. Micro-Shot Decomposition Protocol

Every narrative beat decomposes into numbered micro-shots. Each shot produces the synchronized triplet defined in `plugins/studio/scripts/lib/contracts.py`:

1. **Master Keyframe (`ArtDirectionBrief`):** The 6-slot brief defining character, setting, lighting, composition, and medium.
2. **Motion Vector (`KineticVideoDirective`):** Camera trajectory (`camera_motion`), actor movement (`subject_action`), and atmospheric particles (`environmental_motion`).
3. **Acoustic Cue (`AcousticFoleyCue`):** The 5-part physical Foley recipe synchronized to the visual duration.

---

## 2. Invariant Continuity Rules

1. **Character Preservation:** Bind recurring characters to consistent reference images (`assets/characters/<id>.png`) and pass `--cref` parameters.
2. **Lighting Continuity:** Key light angle, color temperature, and contrast ratios must remain stable across consecutive shots within a single scene.
3. **Pacing Floor:** Standard micro-shots run 2.5 to 4.0 seconds; never specify continuous generative shots exceeding 5 seconds without cuts.
