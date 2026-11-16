# From evidence to a skill rule

Use this when a skill should change, or be written, because of something observed: a session that went wrong, a user correction that keeps repeating, a batch-review verdict, or a spec the agent must follow.

## 1. Name the evidence

A rule needs a named artifact: the transcript turn, the diff, the stack trace, the review-log entry, or the spec section. Without one, do not write the rule. Do not run sub-agent experiments to manufacture evidence; batch reviews and real sessions supply it.

For a session trace, find the first turn where the agent took the wrong path (Claude transcripts in `~/.claude/projects/`, Antigravity in `<GEMINI_HOME>/antigravity-acp/brain/<id>/.system_generated/logs/transcript.jsonl`). Keep the prompt, the reasoning and the tool call from that turn; drop the rest.

Signals worth a rule:
- the agent loops on shell trial and error that a script could replace;
- commands fail on paths, environment or missing setup;
- the agent guesses at an internal API;
- the user corrects the same thing twice;
- the agent claims completion while skipping or mocking verification.

## 2. Classify the failure, then pick the fix

| Failure | Fix |
|---|---|
| Mechanical slip: a command skipped or misused | A script in `bin/` or `scripts/`, or a hook. Not prose. |
| Boundary slip: a file outside scope, an unverified assumption | One to three lines stating what not to do, and when. |
| Shape slip: prose where a schema was needed | A template or schema the output must follow. |
| Routing slip: the skill did not load, or loaded for the wrong request | The `description`, plus a routing case in `evals/routing/` (`bin/check-evals`). |

Write the rule for the model that reads it. A coordinator can take a judgment call; a worker on a cheaper model needs explicit conditions, a schema and a stop condition.

## 3. From a spec or RFC

1. Sweep for normative words. MUST and REQUIRED become rules or schemas; MUST NOT becomes a short negative rule; SHOULD becomes a default with the condition for deviating.
2. State data contracts as types or JSON schemas, not paragraphs.
3. Put options, status codes and limits in tables with exact types, defaults and numbers.
4. Prove it with a fixture that validates a real request or response against the schema.

## 4. Check the change

- `bin/check-manifests && bin/check-provenance && bin/check-agent-rules`
- `bin/check-prose` on the edited Markdown.
- `bin/check-evals` when the description or routing changed.
- Say which piece of evidence the change answers in the commit message.
