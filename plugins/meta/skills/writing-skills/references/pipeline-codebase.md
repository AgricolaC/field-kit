# External Codebase Harvesting

Turn a self-contained mechanism from an external repository into a field-kit skill.

## When to harvest into a skill instead of a dependency

- Harvest into a skill when the mechanism is self-contained, runs on the standard library or existing workspace dependencies, and wraps a workflow or CLI an agent runs.
- Keep it as a declared dependency when the package relies on native bindings, frequent upstream API changes, or network protocols you do not want to maintain.
- When the source is an external skill, plugin, or marketplace candidate, audit it first with [`meta:plugin-review`](../../plugin-review/SKILL.md).

## Extraction

Run [`meta:cannibalize`](../../cannibalize/SKILL.md) to isolate the repository in `.scratch/vendor/<name>`, extract and de-framework the core module, add unit tests, record the `VENDORED` provenance header, and remove `.scratch/vendor/<name>`.

## Scaffolding the skill

- Place speculative or new skills in `plugins/shelf/skills/<slug>/` with `disable-model-invocation: true` and `agents/openai.yaml` setting `allow_implicit_invocation: false` until promoted.
- Place an actively needed skill directly in its domain plugin (for example `craft/`, `web/`, or `science-data/`).
- If the harvested mechanism is a procedural CLI tool or converter, scaffold Topology A (`SKILL.md` at or under 80 lines with invocation flags and examples).
- If the harvested mechanism involves domain trade-offs, scaffold Topology C (`SKILL.md` at or under 150 lines with `cheatsheet.md` and `references/`).
- Keep the extracted code in `scripts/` and invoke it from `SKILL.md` in one command instead of repeating its logic in prose.

## Testing the skill

1. Test the extracted script under `scripts/tests/` (or `plugins/core/scripts/lib/` for core scripts) with offline fixtures covering happy paths and failure boundaries.
2. Run the repo skill gates:
   ```bash
   bin/check-manifests && bin/check-provenance && bin/check-agent-rules && bin/check-prose
   ```
3. If you added or changed a routing case under `evals/routing/`, run `bin/check-evals`.
