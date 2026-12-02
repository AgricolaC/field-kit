---
name: interview
description: "When starting a new repository with no AGENTS.md, interviewing the human."
---

# interview — a project, from a person

A new project's `AGENTS.md` is not written. It is transcribed.

## The one rule

**You are the interviewer. The human is the source.**

Every line you write is a line they affirmed. Offering candidates is part of
interviewing: propose options, and write the one they choose. What you must not
do is write a value they never saw — an unaffirmed line gets stamped,
inherited, and believed.

The test is affirmation, not authorship. "I picked the second one" is a source.
"That is what a project like this usually wants" is not.

## Order

1. **Stamp first.** `fk-run bin field-kit new <directory>`. It refuses a non-empty target, so failure is instant and cheap. It writes no `AGENTS.md`, deliberately.
2. **Reach for shape before questions.** When they cannot answer Round 1 in a
   sentence, the project is unshaped: run `core:brainstorming` and return here
   with an answer. When a Round 2 or branch answer turns on a fact outside the
   repository — a runtime's guarantees, a protocol's behaviour, a licence —
   run `craft:research` and bring back the finding rather than a guess.
3. **Interview.** The foundation, then the branch.
4. **Transcribe** into `<directory>/AGENTS.md`, and configure `check.sh` and `.claude/settings.json` if affirmed.
5. **Read it back.** Line by line. They confirm or cut.

## The foundation

Every repository answers these, whatever it is. Ask Round 1 alone; nothing else
is unblocked until it lands.

**Round 1 — what this is**
- In one sentence, what does this do? Not the pitch. What it does.
- What will people assume it is, that it is not?

**Round 2 — what it owes**
Ask together. Offer three to four candidates per question drawn from Round 1
and from what the repository already contains, and record the selection.
- What must never be traded away, even for speed? Each needs its reason; a
  commitment without one is a preference and loses its first argument.
- What could an agent do here that could not be undone? Attach the mechanism,
  not the warning. "Nothing yet" is a real answer on day one.
- What is the smallest command that proves a change works? This becomes
  `check.sh`. Leave it red when they do not know yet.
- Which words mean something here that they mean differently elsewhere? Only
  contested or overloaded ones.

## The branch

Read [`branches.md`](branches.md) for branch-specific inquiry across repository shapes:
- **Library or package**: consumer breakages, public surface, runtime floor
- **Application or service**: deploy risks, irreversible state, availability
- **CLI or developer tool**: fail-closed invocations, filesystem writes, idempotency
- **Research, notes, or knowledge base**: completion criteria, retrieval paths, preservation
- **Agent tooling, skills, or prompts**: regression tracking, behavioral contracts, non-deterministic verification
- **Prototype or spike**: hypothesis scope, deliberate omissions

Select the matching branch, state which one and why, and obtain confirmation. When no branch fits, state so and skip the branch round.

## The file

Sections with no content do not appear. There is no placeholder, no `TBD`, no empty heading.

```
# <name>

<one sentence>. <what it is not>.

## Never compromise on
- **<short name>.** <the reason>

## Ways to hurt yourself
1. **<short name>.** <the mechanism that makes it unrecoverable>

## Vocabulary
- **<word>** means <meaning> here.

## Verifying
<the command>
```

If the result runs past one screen on day one, an invented value entered the file. Find it and cut it.

## Guardrails

- Derive every value from this repository and this conversation alone; external values belong to their own projects.
- Include sections only when the human provided explicit content for them.
- Record only firm commitments backed by stated reasons. Treat hesitation as an unestablished convention.
- Start with the bare stamped foundation; the project acquires tools and skills the first time someone reaches for one and finds it missing.
- Never write an unaffirmed value to make a file look complete.

## It worked if

- `./check.sh` in the stamped directory is in honest red (exits non-zero). No test exists yet; a green check on day one is a lie.
- Reading the finished `AGENTS.md` back yields full affirmation: the human can trace every line to its source. Cut any line lacking affirmation.
