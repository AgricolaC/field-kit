---
name: openfilm
description: "Make local HTML motion graphics, inspect film frames, and render MP4 video with the hardened OpenFilm core."
disable-model-invocation: true
provenance:
  mode: grounded-extraction
  grounded: true
  source: plugins/studio/scripts/lib/openfilm/UPSTREAM.json
---

# Local film production

**Author**: OpenFilm contributors; adapted for field-kit.

Use for motion graphics, launch clips, animated explanations, charts and compositions of supplied local media.
The capability gap is executable composition/export: studio's existing brief compiler produces production prompts, not videos.

Run via `fk-run bin film`; keep the film in the current project's own directory.

```bash
fk-run bin film doctor
fk-run bin film setup                 # explicit pinned browser setup, only if missing
fk-run bin film init /absolute/path/to/new-film
fk-run bin film look /absolute/path/to/new-film
fk-run bin film render /absolute/path/to/new-film --out /absolute/path/to/result.mp4
```

Read [the format and command contract](references/format.md) before authoring.
Start from [film.html](assets/film.html) and [scene.html](assets/scene.html).
Render only locally authored or reviewed project code. Browser policy is not an OS sandbox for hostile HTML.

Author `scene.html` with a complete `frame(t)`: any requested time must draw the full state without relying on prior frames.
Use local files for fonts, images, sounds and scripts. HTTP requests to other origins, WebSockets, service workers,
hidden paths and outside-project media links are blocked; no provider or agent integration is included.

Run `look`, inspect its contact sheet, then render. Read failures as failures, not as completed deliverables.
Inspect the final video; sampled repeatability checks do not prove every frame is correct.
Keep one writer active while rendering: changed source prevents publication. Existing outputs require explicit `--force`.
Default to one worker and short clips; code generation and visual revisions use the active agent's normal allowance.
Frame drawing and encoding run locally without a model API.

For aesthetic direction and shot briefs, compose with [director](../director/SKILL.md) when useful.
See [port provenance and limitations](../../scripts/lib/openfilm/PORT.md) for the source boundary.
