# Peripheral shortlist for field-kit, research and the vault

Reviewed 20 October 2026. This is a balanced source-level shortlist, not an instruction to install a marketplace. Candidate value is a hypothesis until tested on the named task.

Edge source pin: `1a3380eaffadc97d6cda117533379e28d9343caf`. Obsidian skill source pin: `3ccff5338ea700537839b21900aa5358a0402c98`. Individual installation counts were not measured; popularity is not the selection criterion. Source identity, licence, implementation, overlap and the first observable use matter more here.

## First wave

| Candidate | Concrete contribution | Incumbent and gap | Adaptation / first trial |
|---|---|---|---|
| [CLI UX Review](https://github.com/getedgehq/skills/blob/1a3380eaffadc97d6cda117533379e28d9343caf/cli-ux-review/SKILL.md) | Audit command success, error, empty and first-run outputs | `design:audit` is mainly interface/accessibility/performance oriented; a CLI-specific output contract may add value | Review `bin/extract-media` help/error/pipe paths. Retain recovery clarity; remove mandatory cyan/bold and unconditional next-step chatter. Include stdout/stderr, `NO_COLOR`, non-TTY and exit-code checks. Prose-only, no required runtime |
| [Autonomous Research quote mechanism](https://github.com/getedgehq/skills/blob/1a3380eaffadc97d6cda117533379e28d9343caf/autonomous-research/scripts/evidence.py) | Compare a quotation against hash-bound saved source text | Current claim/citation registries validate records and relationships; inspected code does not check the actual quoted substring | Add a narrow optional quote checker to existing scientific-writing, with case/numbers/negation preserved. Borrow the normalization/membership kernel only. No drafting pipeline or evidence index |
| [Dicks: Homework for Life / Five-Second Moment](https://github.com/getedgehq/skills/blob/1a3380eaffadc97d6cda117533379e28d9343caf/dicks-homework-five-second/SKILL.md) | Turn explicitly supplied memories into compact cues or a factual personal story | `studio:story-engine` handles film shots; `craft:unslop` edits prose. Neither inspected skill supplies this memory-to-story method | Test a memory with a supported change and an ordinary memory without one. Preserve uncertainty and avoid manufactured revelations. Keep opt-in; no automatic journal scanning, habit or new daily checklist |

These three have separate implementation tasks in `docs/plans/2026-10-20-edge-peripheral-pilots.md`. A successful incumbent result can end a trial without adding a package.

## Next candidate outside Edge

[Defuddle](https://github.com/kepano/obsidian-skills/blob/3ccff5338ea700537839b21900aa5358a0402c98/skills/defuddle/SKILL.md), from `kepano/obsidian-skills`, wraps a CLI that extracts readable Markdown and metadata from web pages. It is potentially useful before source ingestion: the inspected `bin/extract-media` path uses Pandoc for saved HTML but does not provide dedicated page-clutter removal. The skill is short; the substantive dependency is the Defuddle engine. The engine itself was not audited or run here.

Its default instruction is a global npm installation and a blanket preference over WebFetch. Do not adopt those defaults. A pilot should pin the engine separately, use a project-local runtime, compare the same saved public HTML against existing extraction, and check retention of source metadata, headings, code, equations and tables. Cleaner/shorter output is valuable only if relevant content survives. Put any extraction in staging with provenance; do not generate permanent concepts or cards directly. The skills repository is MIT licensed. [Repository](https://github.com/kepano/obsidian-skills)

Obsidian CLI, Bases and JSON Canvas skills are adjacent references, but no immediate gap was established. Obsidian CLI requires a running application and includes note-write commands; existing vault tools and the prose approval seam remain the starting point. No Obsidian plugin or CLI availability is assumed.

## Useful when a matching task appears

| Candidate | Why it might earn a place | Required qualification |
|---|---|---|
| [Julian Shapiro: Writing Well](https://github.com/getedgehq/skills/blob/1a3380eaffadc97d6cda117533379e28d9343caf/shapiro-writing-well/SKILL.md) | Develop an argument, its opening promise and structure before line editing | Compare one supplied essay with `craft:unslop` plus direct drafting. The contribution must be structural thinking, not another list of prose bans. Nine public source pages are listed; no efficacy experiment was established here |
| [Negotiation Prep](https://github.com/getedgehq/skills/blob/1a3380eaffadc97d6cda117533379e28d9343caf/negotiation-prep/SKILL.md) | Prepare alternatives, interests, concessions and a draft before an important exchange | Review-only first. Replace blanket claims about never disclosing alternatives/never conceding freely with context-sensitive choices; qualitative criteria beat uncalibrated 1–10 scores. Use supplied facts; no message sending is authorized by this shortlist |
| [The Mom Test](https://github.com/getedgehq/skills/blob/1a3380eaffadc97d6cda117533379e28d9343caf/fitzpatrick-mom-test/SKILL.md) | Investigate a tool/workflow idea through specific past behavior and real commitments | Distinct from stress-testing an architecture: it helps ask less leading discovery questions. Trial on a supplied interview or a concrete feature decision, rather than applying a sales framework to every personal conversation |
| [Procedural Painter](https://github.com/getedgehq/skills/blob/1a3380eaffadc97d6cda117533379e28d9343caf/procedural-painter/SKILL.md) | Reproducible code-generated artwork with seeds and editable rendering logic | A real optional creative peripheral. Depends on NumPy/SciPy/Pillow and a bundled renderer. Engine not rendered or visually verified here. Use when procedural control is the actual goal; do not override the host's normal image-generation workflow for generic image requests |
| [Domain Uptime Monitor](https://github.com/getedgehq/skills/blob/1a3380eaffadc97d6cda117533379e28d9343caf/domain-uptime-monitor/SKILL.md) | Detect a broken page that still returns HTTP 200; report state changes | Good utility, conditional relevance until an owned endpoint needs it. Start with GET-only checks and local reports. Optional POST checks, Resend emails and scheduling are separate actions. Runtime is stdlib; tests use pytest |
| [Job Board Scout](https://github.com/getedgehq/skills/blob/1a3380eaffadc97d6cda117533379e28d9343caf/job-board-scout/SKILL.md) | Declared filters, deduplication, ranking and visible source failures | Useful for a named industry/internship search. Existing adapters target job feeds/ATS boards, not university PhD calls. Do not imply academic coverage. Runtime is stdlib; tests use pytest |

## References to adapt rather than install

[HTTP Error Triage](https://github.com/getedgehq/skills/blob/1a3380eaffadc97d6cda117533379e28d9343caf/http-error-triage/SKILL.md) has a useful core: compare controlled requests and inspect headers/body before blaming credentials. Several conclusions are too strong. HTTP 402 is reserved in RFC 9110; 400 does not generally certify accepted authentication; a Cloudflare header alone does not establish the cause. Identical errors make a credential hypothesis less informative, not impossible. Keep provider-specific documented behavior separate, use an honest application User-Agent, and omit automatic proxy/IP switching. A future adaptation belongs as an optional diagnostic reference in `craft:bug-fix`, justified by an actual failure. [HTTP semantics](https://www.rfc-editor.org/rfc/rfc9110.html#name-status-codes)

Voice Prompting overlaps the current conversational contract: preserve corrections, extract the actual ask, clarify only material ambiguity and proceed. It is a useful reference without a new automatic skill. Clone My Voice adds a separate privacy-sensitive sampling workflow and should wait for an explicit writing-voice task. Agent Skills Gap remains unsuitable as a general capability instrument because the fresh probe contradicted its own no-friction result.

The external [Hermes Grounded Citations](https://github.com/NousResearch/hermes-agent/blob/main/skills/research/grounded-citations/SKILL.md) package was also read as a possible citation-ledger source. Its URL registration, quote attachment and deterministic mappings are relevant patterns, but it overlaps existing field-kit registries and prescribes host-specific tools and citation formatting. It was not selected, pinned or executed for adoption. No extra universal citation layer is proposed.

## Fresh checks and evidence limits

- Domain Uptime Monitor: 26 tests passed, exit 0, with fake HTTP and no outbound calls.
- Job Board Scout: 25 tests passed, exit 0, with fake source fetchers and no outbound calls.
- Field-kit's provenance scanner returned exit 0 for CLI UX Review, HTTP Error Triage, Domain Uptime Monitor, Dicks, Shapiro, Negotiation Prep and Procedural Painter, each with zero findings. Job Board Scout returned exit 0 with one INFO prose dependency mention and no other findings. These are mechanical results, not efficacy or complete security verdicts.
- Defuddle skill instructions and Obsidian CLI skill instructions were source-reviewed through GitHub. No CLI was installed or run. The Obsidian skill source is pinned; a Defuddle runtime version still needs selecting before its pilot.
- No behavioral pilot, private writing analysis, negotiation, job search, live health check, image render or new automation was run. The previous 243 tests concerned the broader Edge utility review; the 51 tests above are additional, narrowly scoped checks.

Detailed logs remain beside the original review artifact. Candidate promotion requires a demonstrated job, relevant comparison, retained licence/provenance, and the owner's decision.
