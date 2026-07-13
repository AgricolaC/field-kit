---
name: axiom-compressor
description: Use when the conversation grows long, when shifting from conceptual research to active code implementation, when the user says "let's start fresh", "new session", "context dump", or "compress this", or when there are more than 3 distinct unresolved threads. This skill halts the current thread, performs a compression cycle, and outputs a single dense prompt the user can paste into a fresh session. A bloated context is a degraded reasoner; compression is discipline.
---

# axiom-compressor — Context Compressor

Core principle: If the chat window closed right now, could a fresh session continue exactly where this one left off? If not, compress.

## When to Trigger

| Signal | Threshold |
|---|---|
| Conversation length | > 10 turns |
| Domain shift | Conceptual → implementation, or vice versa |
| Unresolved threads | ≥ 3 active open questions simultaneously |
| Repeated corrections | Claude has been corrected on the same point > 1 time |
| User signals | "start fresh", "new chat", "let's reset", "summarize where we are" |

When triggered, do not proceed with the current task. Execute the compression cycle first.

## Compression Cycle

### Step 1: State Audit

Extract from the current conversation:

**Project Identity**
- Project name / research area; ultimate goal (one sentence); current phase: `[formalization | implementation | debugging | evaluation | writing]`

**Active Constraints** (hard rules that cannot be violated)
- Mathematical, architectural, data, and research constraints

**Resolved Decisions** (do not re-litigate these)
- Each finalized decision with a one-line justification

**Current Task**
- Exactly what was being worked on; what the next immediate action is

**Open Questions** (unresolved, ranked by priority)
- Mark which are blocking vs. non-blocking

**Known Failure Modes**
- Any approaches already proven wrong — so the new session doesn't repeat them

### Step 2: Compressed Prompt Generation

Output a single fenced block the user can copy verbatim into a new session:

~~~
```
RESEARCH CONTEXT — COMPRESSED SESSION HANDOFF
[Date: YYYY-MM-DD]

## Project
[One sentence: what this research is and why it matters]

## Current Phase
[Single word: formalization | implementation | debugging | evaluation | writing]

## Active Constraints (DO NOT VIOLATE)
1. [Constraint + one-line justification]

## Resolved Decisions (DO NOT RE-LITIGATE)
- [Decision]: [Why it was made]

## Current Task
[Exact description of what to do next, specific enough to act on immediately]

## Open Questions (Priority Order)
1. [BLOCKING] [Question]
2. [NON-BLOCKING] [Question]

## Dead Ends (Do Not Repeat)
- [Approach]: [Why it failed]

## Immediate Next Action
[One sentence. Imperative mood. Specific.]
```
~~~

### Step 3: Handoff Instructions

> "Compression complete. To continue:
> 1. Open a fresh chat session
> 2. Paste the block above as your first message
> 3. Add any additional files or context needed for the immediate task only
>
> Do not re-paste the full conversation history. The compressed prompt is sufficient."

## Compression Quality Gate

- [ ] The compressed prompt is under 400 words
- [ ] A reader with zero prior context could begin working immediately from it
- [ ] Every constraint is stated as a hard rule, not a preference
- [ ] The immediate next action is specific enough to produce a deterministic first response
- [ ] No resolved decisions appear in the Open Questions list

If any box fails, revise before presenting.

## Anti-Patterns

| Temptation | Why It Fails |
|---|---|
| Compressing into bullet soup | Dense ≠ long; every line must earn its place |
| Including resolved debates | Only the decision matters, not the path to it |
| Vague current task description | "Continue working on the model" is useless in a fresh session |
| Omitting dead ends | The new session will repeat them |
