# learnings.md

Append-only. `axiom-compounder` writes here. Every entry is a rule paid for with debugging time.

---

## 2026-07-13 — A directory-source plugin is a COPY, not a live mount

**Rule:** After editing anything under `~/dev/claude-kit/`, run `forge/scripts/sync.sh`
before concluding a skill is broken.

**Why:** `claude plugin install` copies the source directory into
`~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/`. The cache is keyed by
**version**, so `claude plugin update` compares version *numbers*, not file *contents* —
at an unchanged version it reports "already at the latest version" and continues serving
the stale copy. `install` over an existing plugin is likewise a no-op. Only
uninstall-then-install forces a fresh copy.

**The trap:** a stale cache is indistinguishable from a skill whose description doesn't
trigger. You will debug the description for an hour. The file on disk was right the whole time.

---

## 2026-07-13 — `claude plugin uninstall` resolves by bare name, not by marketplace

**Rule:** Always pass the fully-qualified id, and verify `installed_plugins.json` afterward.

**Why:** with both `axiom@local` and `axiom@claude-kit` installed, running
`claude plugin uninstall axiom@local` removed **`axiom@claude-kit`** — the wrong one — and
left `axiom@local` in place. It matched on the bare name `axiom`. The uninstall reports
success either way, naming only the bare plugin (`"Successfully uninstalled plugin: axiom"`),
so the output does not reveal which registration actually died.

**The trap:** this silently un-does a migration you just verified. Check the resolution paths,
don't trust the success message.

---

## 2026-07-13 — settings.json declares intent; it does not install anything

**Rule:** `extraKnownMarketplaces` + `enabledPlugins` are *declarations*. The runtime state
lives in `~/.claude/plugins/known_marketplaces.json` and `installed_plugins.json`, and it does
not materialize on its own. Run `claude plugin marketplace add <path>` and
`claude plugin install <plugin>@<marketplace>`.

**Why:** after hand-editing settings.json to register claude-kit and enable `axiom@claude-kit`,
no axiom skill loaded — because the plugin had never been *installed* from that marketplace.
The enable flag pointed at something the runtime had never heard of. A restart would not
have fixed it.
