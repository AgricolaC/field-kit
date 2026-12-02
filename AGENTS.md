# field-kit

field-kit is the private companion for every repository on this machine. Machine-wide rules live in `rules/global.md`, loaded globally by each harness through a symlink. Shared terms and architectural boundaries live in `CONTEXT.md`; decisions live in `docs/adr/`. This file holds only the rules for working on field-kit itself.

Edits on the main clone immediately affect later sessions in every harness. Verify locally before saving.

## Harnesses

- Active harnesses are **Claude Code** and **Antigravity** (including T3 Code's separate Antigravity homes). Exact global link targets live in `plugins/core/scripts/lib/global_install.py`.
- `bin/setup-global` syncs global rules, Antigravity hooks/plugins, `~/.local/bin/fk-run`, and enabled non-deferred skills into `~/.gemini/config/skills/` (pruning stale/broken field-kit links) while verifying `bin/fk-guard` freshness (`bin/build-fk-guard`).
- `bin/setup-global` and `bin/check-agent-rules` always resolve symlinks against the **main clone**, even when run from a git worktree. Branch edits to `rules/` or `harness/` take effect globally only after merge; run `bin/setup-global` after merging changes there.

## Guards

- Every required guard in `bin/check-hooks` must be wired with parity in both harnesses. `bin/check-hooks` is the authoritative list and fails when any guard or tool matcher is missing.

## Skills

- New skills enter through the off-by-default `shelf`. A broken or misrouting skill is fixed, with an eval case via `bin/check-evals`, or deleted. It is never parked in the shelf. Promoting or deleting a skill needs human approval.
- Batch reviews ask four questions of each skill: does it tell the model something it does not already know; is any part mechanically checkable and so belongs in a script; does it overlap or conflict with another skill; is it written for the model that reads it, the coordinator or a worker on a cheaper model. Verdict: keep, trim, enhance, merge, script or delete.
- `plugins/vault` holds only thin skill hubs, MCP wiring, and fail-open hooks (no-op if `understory-sync` is absent). The vault engine lives in `~/dev/understory` (ADR-0037); cross-repo changes must keep both repositories aligned.

## Verifying

- Run the smallest proof that the change works for normal edits: `bin/check-manifests`, `bin/check-agent-rules`, `bin/check-hooks`, `bin/check-core`, `bin/check-skill-cli` (ADR-0038), `bin/check-prose`, or `bin/check-notice`.
- Run the full CI gate in `.github/workflows/verify.yml` before opening a PR or after changing shared infrastructure (`rules/`, `harness/`, `plugins/core/hooks/`, `bin/`).

## Adding to this file

- A correction earns a line after the second time. Once is a mistake, twice is a pattern.
- A hazard earns a line the first time, if the damage cannot be undone.
- Everything else goes behind a skill. Every line here loads in every field-kit session.
