---
name: image-pipeline
description: "Execution compiler for studio briefs: compile 6-slot art direction briefs into multimodal production decks."
disable-model-invocation: true
---

# Studio Image Pipeline

Compiles canonical Art Direction Briefs into target multimodal production decks via deterministic CLI tooling.

---

## 1. Execution Protocol

Execute the deterministic compiler script:
```bash
plugins/studio/scripts/compile-brief <brief.md> --output dist/deck.md
```

### Compiler Arguments
- `brief`: Path to the markdown input file defining the 6-slot brief.
- `--output`, `-o`: Destination path for the compiled production deck.
- `--camera-motion`: Kinetic trajectory for video generation (default: `"Slow forward pedestal tracking shot"`).
- `--ambient-score`: Custom acoustic texture prompt for Udio/Suno ambient soundscapes.

---

## 2. Target Compilation Formats

The compiled deck produces copy-pasteable blocks for production tools:
1. **Midjourney v6.1 / v7:** Parameterized `/imagine` prompts with `--ar`, `--cref`, `--sref`, and `--cw`.
2. **Kling 3.0 & Runway Gen-4:** Camera motion vectors, subject dynamics, and atmospheric drift.
3. **ElevenLabs / MMAudio:** Physical 5-part acoustic Foley cues.
4. **Udio / Suno:** Microtonal ambient drone beds and textural cues.
