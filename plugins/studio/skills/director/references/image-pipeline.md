# Studio Image & Motion Pipeline

Compiles canonical 6-slot Art Direction Briefs into target multimodal production decks via deterministic CLI tooling.

---

## 1. Execution Protocol

```bash
plugins/studio/scripts/compile-brief <brief.md> --output dist/deck.md
```

### Compiler Arguments (verified against `compile-brief`)
- `brief`: Path to the markdown input file defining the 6-slot brief.
- `--output`, `-o`: Destination path for the compiled production deck (prints to stdout if omitted).
- `--camera-motion`: Kinetic trajectory for video generation (default: `"Slow forward pedestal tracking shot"`).
- `--ambient-score`: Custom acoustic texture prompt for Udio/Suno ambient soundscapes.
- `--strict`: Fail closed on linter warnings as well as errors.
- `--skip-lint`: Bypass the deterministic art-direction linter.

---

## 2. Target Compilation Formats

The compiled deck produces copy-pasteable blocks for production tools:
1. **Midjourney v6.1 / v7:** Parameterized `/imagine` prompts with `--ar`, `--cref`, `--sref`, and `--cw`.
2. **Kling 3.0 & Runway Gen-4:** Camera motion vectors, subject dynamics, and atmospheric drift.
3. **ElevenLabs / MMAudio:** Physical 5-part acoustic Foley cues.
4. **Udio / Suno:** Microtonal ambient drone beds and textural cues.
