---
name: sound-pipeline
description: "5-part physical acoustic Foley synthesis, dialogue pacing, and ambient score cue generation."
disable-model-invocation: true
---

# Sound Pipeline: Acoustic Direction

Supervises acoustic Foley synthesis, physical material interactions, and textured ambient soundscapes for multimodal cinematic generation.

---

## 1. The 5-Part Acoustic Foley Schema (`AcousticFoleyCue`)

Never use emotional or generic descriptors (*"scary ambient, epic hit"*). Every cue must specify physical acoustic properties matching `plugins/studio/scripts/lib/contracts.py`:

```yaml
object_name: "Heavy wrought-iron gate"
material: "Rusted cast iron against wet cobblestone"
action: "Slowly groaning open with high-friction metallic screech"
acoustic_environment: "Cavernous subterranean stone crypt with 3.2s natural reverberant decay"
duration_seconds: 3.5
```

---

## 2. Invariant Rules

1. **Physical Causality:** Sound must originate from an observable material contact event (e.g. leather on wood, steel on stone).
2. **Room Acoustics Explicit:** Always declare the boundary volume and decay time (`0.2s dry room` vs `4.0s cathedral`).
3. **Pacing Alignment:** Match Foley clip duration (`duration_seconds`) exactly to the micro-shot visual length.
