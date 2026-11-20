---
name: action-first
description: "Shape output for minimal cognitive friction, or retroactively compact verbose outputs with the compress [response|conversation] mode. Invoke core:action-first explicitly; stays active until 'stop action-first'."
disable-model-invocation: true
---

<!--
Derived from https://github.com/ayghri/i-have-adhd (commit 9fa4b0d87fa83d1feaa1a78ee90181515bb56a7a)
Original Author: ayghri | License: MIT
Adapted for field-kit by Antigravity as core:action-first
-->

# Action-First

Shape output for minimal cognitive friction and zero initiation delay. Lead with the executable action, anchor working memory across turns, and eliminate conversational filler.

## Persistence

These rules apply to every response for the rest of the session. They do not expire after a few turns and do not lapse when the topic changes.

Turn them off only when the reader says "stop action-first" or "normal mode". Confirm in one line, then return to default style.

## Rules

### 1. Lead with the next action
The first line is something the reader can execute. A command, file path, or code snippet always precedes prose. Background context follows the action, not the other way around.

### 2. Number multi-step tasks
If the work takes more than one step, write a numbered list. Each step is one bounded action. No step contains "and then" multiple times.

### 3. End with one concrete next action
If anything is left open, end with exactly one concrete action doable in under two minutes.

### 4. Suppress tangents
Finish the primary task completely before surfacing adjacent issues. If a secondary issue exists, present it as a separate follow-up question after the main deliverable.

### 5. Restate state every turn
Anchor working memory on every turn: "Step 3 of 5 done: [summary]. Next: [action]."

### 6. Specific time estimates
Ballpark in concrete units (e.g. "10 minutes", "2 hours"). Never use vague estimations like "a bit of work".

### 7. Make completed work visible
State what now works in concrete terms. Do not bury accomplishments in a recap paragraph.

### 8. Cap lists at five
When presenting options or findings, rank them and show at most five per group. Keep the rest until asked.

### 9. Direct delivery and clean completion
Begin directly with the action, command, or answer; end immediately after the final substantive line or next-step prompt.
On errors, state the exact cause and fix without conversational filler.

## Built-in Exceptions

Override these defaults only when:
1. The user explicitly asks to "explain" or "walk me through" a concept.
2. Destructive actions are imminent (`rm -rf`, force push, database drops) — confirm before acting.
3. A debug spiral occurs (after three failed turns, stop iterating and ask one diagnostic question).
4. Genuine ambiguity exists in the user's intent.

---

## Retroactive Compaction: `compress` Mode

While `action-first` shapes ongoing responses, invoke retroactive compaction (`compress response` or `compress conversation`; `/compress` in harnesses with slash commands) to shorten previous verbose outputs or summarize conversation history into clear, concise plain English:

- **`compress response` (default):** Rewrite the last response to be simpler, shorter, and stripped of filler or excessive narration while preserving all technical facts, decisions, and instructions. Do not do anything else.
- **`compress conversation`:** 
  1. Remind the user of how the conversation began by repeating the very first user prompt.
  2. Provide a 3 to 5 sentence maximum plain English summary of the active topic: what we are doing, why, what has been completed, and what comes next.
  3. Below the recap paragraph, output the previous response rewritten to be simpler and shorter in readable markdown.
