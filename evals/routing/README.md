# Routing evals

Each Markdown file is one natural request and its expected automatically
invocable skill. Keep skill names out of the prompt so the case measures
ordinary routing. The offline command checks the corpus and skill names; it
does not run a model:

```sh
bin/check-evals
```

`bin/check-evals --run` checks the installed Claude CLI help for the required
`--output-format`, `stream-json`, and `--verbose` flags, records its version,
then runs each case with `claude -p <prompt> --output-format stream-json
--verbose`. Each invocation has a five-minute timeout. Without
`--evidence-dir`, raw output is kept in memory only. An explicit
`--evidence-dir DIR` saves each raw `<case-stem>.jsonl` and its
`<case-stem>.meta.json` sidecar; existing case files cause the command to stop
instead of overwriting them. The summary prints case IDs and counts, never the
prompt or trace contents.

`bin/check-evals --trace-dir DIR` replays those hash-bound trace and sidecar
pairs offline. A missing, oversized, malformed, stale, or unsupported pair is
unobserved. Exit status is `0` when every case is measured and passes, `1` when
any measured case fails, and `2` for configuration errors or incomplete
evidence without a measured failure.

The sidecar binds the trace to a case stem and trace digest, but does not bind
the prompt text or expected skill. Replay reads the current corpus by case
stem, so replaying old evidence is meaningful only with the exact corpus
snapshot used for that run. It is not general live validation for a case that
has since changed. Binding prompt revisions requires a sidecar schema
extension outside this format's current contract.

Routing is measured from structured root-level events: a `Skill` tool call,
its matching successful tool result, and a successful terminal `result` with
process exit zero. A final answer that merely mentions a skill is not routing
evidence. Root-level `Read` calls can record directly reported `SKILL.md` file
exposure, but absence of a read does not establish that no guidance existed.
Nested events, malformed event order, timeouts, nonzero exits, and unsupported
host formats cannot produce a pass. A recorded load shows observed routing;
it does not show that the skill improved the task.

The sidecar schema is `field-kit.routing-trace/1`, version `1`. It binds a case
ID and the `claude.stream-json` host format to the trace SHA-256, records the
actual process exit and timeout state, and declares the host version, natural
delivery mode, normalizer schema, and the exact supported observation
capabilities. Missing or different values remain unobserved. For example, the
following **synthetic** pair is a minimal complete `core:flow` observation;
its digest is for the exact three JSONL lines shown:

`case-one.jsonl`:

```jsonl
{"type":"assistant","message":{"role":"assistant","content":[{"type":"tool_use","id":"toolu-1","name":"Skill","input":{"skill":"core:flow"}}]}}
{"type":"user","message":{"role":"user","content":[{"type":"tool_result","tool_use_id":"toolu-1","is_error":false,"content":"loaded"}]}}
{"type":"result","subtype":"success","is_error":false}
```

`case-one.meta.json`:

```json
{
  "schema": "field-kit.routing-trace/1",
  "version": 1,
  "case_id": "case-one",
  "host": "claude",
  "host_format": "claude.stream-json",
  "host_version": "Claude Code 1.2.3",
  "normalizer_schema": "field-kit.routing-observation/1",
  "process_exit": 0,
  "timed_out": false,
  "trace_sha256": "58c95efd815808c2a7650d96a7dd250f53b94d6fb59ffb93dd5fdb21720eda76",
  "delivery_mode": "natural",
  "capabilities": [
    "observes structured root-level Claude Skill tool calls and paired tool results",
    "records directly reported Read input.file_path values ending in SKILL.md",
    "does not infer routing from prose, shell strings, or absent file reads",
    "does not establish whether any guidance existed outside observed file reads",
    "does not establish that natural routing was uninfluenced by prior prompt content"
  ]
}
```

The sample is synthetic format documentation, not validation against a live
Claude run. A passing routing case says only that the structured trace matched
its expected skill set under this normalizer.

## Mining drafts

To harvest real-world routing friction from Claude Code session transcripts, run:

```sh
bin/mine-routing-evals [--projects-dir DIR] [--since YYYY-MM-DD] [--limit N] [--dry-run]
```

Defaults inspect `~/.claude/projects` for sessions from the last 30 days (up to 50 drafts). `--dry-run` reports heuristic counts without writing files.

Candidate drafts are written to `evals/routing/drafts/` with deterministic filenames (`draft-<hash>.md`). This directory is gitignored; drafts are never auto-promoted. A human reviews candidate drafts, edits the prompt or expected skill if needed, and moves approved cases by hand into `evals/routing/`.

After promoting cases, verify routing behavior with `bin/check-evals --run`. Running live evals is done monthly at most, with no manual human counter tracking.
