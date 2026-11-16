<!--
VENDORED: adapted from upstream; re-derive rather than patching blindly.
  Source:    https://github.com/DietrichGebert/ponytail
  Path:      skills/ponytail-review/SKILL.md
  Commit:    356918eba965ee1eac64bd3a7f0dd02108350de5  (2026-09-07)
  Author:    Dietrich Gebert
  License:   MIT
  Adapted:   plugins/craft/skills/code-review/references/over-engineering.md: condensed as a code-review reference; added Reusable Heuristics from skills/ponytail/SKILL.md
  Deviation: 55 lines: condensed examples and added Reusable Heuristics from skills/ponytail/SKILL.md
-->

# Over-Engineering Review Pass

Adversarial review pass focused exclusively on eliminating unnecessary complexity, speculative abstractions, and dead flexibility. The best outcome for a diff is getting shorter.

## Finding Format

One line per finding:
`L<line>: <tag> <what>. <replacement>.`
For multi-file diffs:
`<file>:L<line>: <tag> <what>. <replacement>.`

## Finding Categories (Tags)

- `delete:` Dead code, unused flexibility, speculative features. Replacement: nothing.
- `stdlib:` Hand-rolled logic the standard library already ships. Name the stdlib function/module.
- `native:` Dependency or code duplicating what the platform/language runtime already does. Name the feature.
- `yagni:` Abstraction with one implementation, config nobody sets, layer with one caller.
- `shrink:` Same logic, fewer lines. Show the concise alternative.

## Reusable Heuristics

- **The Ladder:** Stop at the first rung that holds: YAGNI -> existing codebase util -> stdlib -> native platform -> installed dependency -> one-liner -> minimum working code.
- **No Unrequested Abstractions:** No interface with one implementation, no factory for one product, no configuration for values that never change. Scaffolding "for later" is rejected; later can scaffold for itself.
- **Root Cause over Symptom:** A bug fix in a shared helper is a smaller diff than patching every caller. Fix it once where callers route through.

## Scoring

End the review with the net line count impact:
`net: -<N> lines possible.`

If the diff is already minimal and introduces no speculative complexity:
`Lean already. Ship.`

## Boundaries

- **Complexity Only:** Focus strictly on over-engineering. Correctness defects, security vulnerabilities, and performance issues belong in primary review passes, not here.
- **Verification is Not Bloat:** A single smoke test, assertion, or self-check verifying non-trivial logic is essential engineering, never bloat. Never flag test verification for deletion.
- **List, Do Not Apply:** Findings report exact cut-and-replace instructions; do not silently rewrite the author's code.
