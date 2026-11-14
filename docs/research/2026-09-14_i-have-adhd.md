# Technical Investigation: `i-have-adhd` Skill

## Summary of Findings

`ayghri/i-have-adhd` is an MIT-licensed behavioral output-shaping skill. It re-engineers agent conversational ergonomics around five cognitive constraints of adult ADHD (working memory limits, execution friction, initiation paralysis, time insensitivity, and dopamine scarcity). It enforces 10 non-negotiable rules centered on putting the immediate action first, numbering steps, restating state every turn, suppressing conversational tangents, capping lists to 5 items, and banning pleasantries and conversational padding.

## Primary Source Evidence

### 1. The Core 10 Behavioral Invariants
- **Source**: [`skills/i-have-adhd/SKILL.md:31-118`](https://github.com/ayghri/i-have-adhd/blob/main/skills/i-have-adhd/SKILL.md#L31-L118)
- **Verbatim Core**:
  ```markdown
  1. Lead with the next action (The first line is something the reader can do. If command, path, or snippet, it goes first).
  2. Number multi-step tasks (Each step is one bounded action. No step contains "and then" twice).
  3. End with one concrete next action (Under 2 minutes to execute).
  4. Suppress tangents (Finish the first issue; offer second as a separate question).
  5. Restate state every turn ("Step 3 of 5 done... Next: ...").
  6. Give specific time estimates (Ballpark in concrete units: minutes, hours).
  7. Make completed work visible (Show what now works in concrete terms).
  8. Matter-of-fact tone for errors (State cause and fix; no "Uh oh" or "There seems to be a problem").
  9. Cap lists to 5 items (Rank top 5, retain others internally).
  10. No preamble, no recap, no closing pleasantries (Banned: "Great question", "Hope this helps", etc.).
  ```
- **Analysis**: Unlike standard "concise" prompts that simply truncate text or reduce length, this skill specifically restructures the information layout to lower cognitive initiation friction and prevent decision fatigue.

### 2. Multi-Turn Session Persistence Gate
- **Source**: [`skills/i-have-adhd/SKILL.md:15-20`](https://github.com/ayghri/i-have-adhd/blob/main/skills/i-have-adhd/SKILL.md#L15-L20)
- **Verbatim Rule**:
  ```markdown
  These rules apply to every response for the rest of the session, not only this one.
  They do not expire after a few turns and they do not lapse when the topic changes.
  If you are unsure whether they still apply, they do.
  Turn them off only when the reader says "stop adhd mode" or "normal mode".
  ```
- **Analysis**: Solves instruction drift over long sessions where models typically relapse into conversational filler ("Sure!", "Here is what I did...").

### 3. Safety & Task Precedence Exceptions
- **Source**: [`skills/i-have-adhd/SKILL.md:119-129`](https://github.com/ayghri/i-have-adhd/blob/main/skills/i-have-adhd/SKILL.md#L119-L129)
- **Verbatim Rule**:
  ```markdown
  Override the defaults when:
  1. User asks to "explain" or "walk me through" (explain fully, add skim headers).
  2. Destructive action ahead (rm -rf, force push, schema drop: confirm before acting).
  3. Debug spiral (after 3 failed turns, stop iterating and ask one diagnostic question).
  4. Real ambiguity in the request.
  5. A rule fights the task / harness.
  ```
- **Analysis**: Explicit escape hatches prevent pathological brevity from suppressing required explanations, confirmations, or error diagnostics.

## Comparison with field-kit Capabilities

| Feature / Behavior | `i-have-adhd` | field-kit Existing Equivalent | Gap / Synergy |
|---|---|---|---|
| Cutting conversational filler & promotional copy | Rule 10 (No preamble/recap/closers) | [`craft:unslop`](file:///Users/berkcalisir/dev/field-kit/plugins/craft/skills/unslop/SKILL.md) | Both ban filler; `i-have-adhd` adds structural rules like action-first and list capping. |
| Lazy, minimal code diffs | Out of scope (focuses on output shape) | [`shelf:ponytail`](file:///Users/berkcalisir/dev/field-kit/plugins/shelf/skills/ponytail/SKILL.md) & `principle-laziness-protocol` | Ponytail governs *what code you write*; `i-have-adhd` governs *how you format the message*. |
| State restatement across multi-turn runs | Rule 5 ("Step N of M done") | `core:writing-plans` (step checklists) | `i-have-adhd` enforces immediate working-memory anchors in conversational responses. |
| Time estimation | Rule 6 (explicit concrete minutes) | None | Novel capability; field-kit currently lacks concrete time-cost estimation rules. |
| Error tone & debug spiral break | Rule 8 & Break Rule 3 | [`craft:bug-fix`](file:///Users/berkcalisir/dev/field-kit/plugins/craft/skills/bug-fix/SKILL.md) | Synergistic: enforces matter-of-fact tone and breaks spirals after 3 failures. |

## Actionable Recommendation

`i-have-adhd` is a pure instruction skill with zero runtime code dependencies (its hooks and tests in the upstream repo are just wrapper distributions for various IDEs).

1. **Cannibalization Target**:
   Extract `skills/i-have-adhd/SKILL.md` directly into [`plugins/shelf/skills/i-have-adhd/SKILL.md`](file:///Users/berkcalisir/dev/field-kit/plugins/shelf/skills/i-have-adhd/SKILL.md) (or into `plugins/core/skills/` as an explicit output mode).
2. **De-frameworking**:
   Strip all upstream platform wrappers (`.cursor`, `.codex-plugin`, `.opencode`, `extensions/`, `hooks/`) and keep only the pristine single-file `SKILL.md` with complete provenance.
3. **Integration Seam**:
   Can be invoked explicitly (`/i-have-adhd`) when the user wants action-first, low-cognitive-load communication, or paired with [`craft:unslop`](file:///Users/berkcalisir/dev/field-kit/plugins/craft/skills/unslop/SKILL.md) and [`shelf:ponytail`](file:///Users/berkcalisir/dev/field-kit/plugins/shelf/skills/ponytail/SKILL.md).
