# Partial rename (`field-kit` + `rigor`) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rename marketplace `claude-kit` → `field-kit` and rigor plugin `axiom` → `rigor` so install ids become `forge@field-kit` and `rigor@field-kit`, without renaming skills, `./axiom/`, repo path, or ledger Project tags.

**Architecture:** Repo manifests and living plan are edited first (git-reversible). Live Claude plugin state is then re-registered under the new marketplace name, new plugins installed with fully-qualified ids, old plugins uninstalled with fully-qualified ids, and `check-plugins` + `test_all` prove no half-state. Skill directories and frontmatter stay `axiom-*`.

**Tech Stack:** Claude Code plugin marketplace JSON, bash (`scripts/sync.sh`, `scripts/check-plugins.sh`), forge test suite (`forge/scripts/test_all.sh`), operator live config under `~/.claude/`.

**Spec:** `docs/superpowers/specs/2026-07-22-partial-rename-field-kit-design.md`  
**Ledger:** idea #25 (`go`, `solo`, `closed`)

## Global Constraints

- Marketplace name **must** be `field-kit` (not `claude-kit`).
- Rigor plugin id **must** be `rigor` (not `axiom`); source path stays `./axiom`.
- Workflow plugin id stays `forge`.
- Fully-qualified ids: `forge@field-kit`, `rigor@field-kit`.
- **Do not** rename: `axiom/skills/**`, skill frontmatter `name: axiom-*`, repo path `~/dev/claude-kit`, ledger Project tags `claude-kit`, test fixtures that use `claude-kit` as a Project **tag**.
- Always uninstall/install with **fully-qualified** `plugin@marketplace` ids; verify `~/.claude/plugins/installed_plugins.json` after every uninstall (bare-name uninstall pitfall).
- Historical text in `learnings.md` / killed IDEAS rows may keep old names; operational docs (README, CLAUDE.md, sync comments) must use new ids.
- End state: no dual registration of marketplace `claude-kit` for these plugins; `check-plugins` OK; `test_all` green.
- Ship: mark ledger #25 `shipped` only after accept suite passes (terminal-verified).

## File map

| File | Responsibility |
|---|---|
| `.claude-plugin/marketplace.json` | Marketplace name + plugin id list (C1) |
| `plugin.json` | Root package name mirror |
| `settings.snapshot.json` | Living plan of user-global enables + marketplaces (C2) |
| `scripts/sync.sh` | Force reinstall defaults (C3) |
| `README.md`, `CLAUDE.md`, `forge/HARNESSES.md` | Operational install/sync prose |
| `~/.claude/settings.json` | Live intent (C5) — operator machine |
| `~/.claude/plugins/*` | Runtime install/marketplace reality (C5) |
| `IDEAS.md` (ledger) | #25 → shipped after accept |

**Not modified:** `axiom/skills/**`, `forge/scripts/test_*.sh` Project-tag fixtures, `learnings.md` (except optional note), `scripts/check-plugins.sh` (already name-agnostic).

---

### Task 1: Repo manifests (marketplace + root plugin.json)

**Files:**
- Modify: `.claude-plugin/marketplace.json`
- Modify: `plugin.json`
- Test: grep accept on those two files

**Interfaces:**
- Consumes: locked names from PRD
- Produces: marketplace name `field-kit`; plugins `rigor` (source `./axiom`) + `forge`

- [ ] **Step 1: Replace `.claude-plugin/marketplace.json` contents**

Write exactly:

```json
{
  "name": "field-kit",
  "owner": {
    "name": "Berk",
    "email": "ahmetberkc2000@gmail.com"
  },
  "plugins": [
    {
      "name": "rigor",
      "source": "./axiom",
      "description": "Mathematical rigor toolkit for ML research: formalization gates, falsification, socratic interrogation, and ablation discipline"
    },
    {
      "name": "forge",
      "source": "./forge",
      "description": "Idea-to-shipped workflow conductor: idea ledger, tracer-bullet kill gate, spec grilling, and stage routing"
    }
  ]
}
```

- [ ] **Step 2: Replace root `plugin.json` name**

Write exactly:

```json
{
  "name": "field-kit",
  "skills": ["forge/skills", "axiom/skills"]
}
```

Note: `"axiom/skills"` is a **filesystem path**, not the plugin id — leave it.

- [ ] **Step 3: Grep accept (runtime manifests)**

Run:

```bash
grep -nE 'claude-kit|"name": "axiom"' .claude-plugin/marketplace.json plugin.json || true
```

Expected: **no output** (exit 0 from grep means matches found — we want zero matches). Prefer:

```bash
if grep -nE 'claude-kit|"name": "axiom"' .claude-plugin/marketplace.json plugin.json; then
  echo "FAIL: old ids still present"; exit 1
else
  echo "PASS: manifests clean"
fi
```

- [ ] **Step 4: Commit**

```bash
git add .claude-plugin/marketplace.json plugin.json
git commit -m "refactor(marketplace): rename claude-kit→field-kit, axiom→rigor [done: T25-1]"
```

---

### Task 2: Living plan + sync.sh

**Files:**
- Modify: `settings.snapshot.json`
- Modify: `scripts/sync.sh`
- Test: grep accept on both; `bash -n scripts/sync.sh`

**Interfaces:**
- Consumes: `field-kit`, `rigor`, `forge` from Task 1
- Produces: snapshot keys `forge@field-kit`, `rigor@field-kit`, marketplace `field-kit`; sync defaults `(forge rigor)` @ `field-kit`

- [ ] **Step 1: Update `settings.snapshot.json` enabledPlugins + marketplaces**

In `enabledPlugins`, replace:

```json
    "forge@claude-kit": true,
    "axiom@claude-kit": true,
```

with:

```json
    "forge@field-kit": true,
    "rigor@field-kit": true,
```

In `extraKnownMarketplaces`, replace the `"claude-kit"` key with `"field-kit"` (keep the same directory `path` value — still the repo path `/Users/berkcalisir/dev/claude-kit`):

```json
    "field-kit": {
      "source": {
        "source": "directory",
        "path": "/Users/berkcalisir/dev/claude-kit"
      }
    },
```

Remove the old `"claude-kit": { ... }` marketplace block entirely.

Update `_comment_restore` text so it says `claude plugin install <plugin>@field-kit` and does not instruct installing `@claude-kit` for these plugins. The filesystem path `~/dev/claude-kit` in prose is fine (path ≠ marketplace id).

Example restore sentence:

```text
After copying intent into settings.json you MUST still: claude plugin marketplace add <path-to-this-repo> (if needed), then claude plugin install forge@field-kit and rigor@field-kit. Skipping that reproduces the 2026-07-13 failure: enable flags pointing at plugins the runtime never installed.
```

- [ ] **Step 2: Rewrite `scripts/sync.sh` marketplace/plugin defaults**

Final script should be equivalent to:

```bash
#!/usr/bin/env bash
# sync.sh [plugin ...] — force Claude Code to re-read a field-kit plugin from this repo.
#
# WHY THIS EXISTS: the plugin cache is keyed by name/version, and it is a COPY of the
# source directory, not a symlink. `claude plugin update` compares VERSION NUMBERS, not
# file contents — so after editing a skill it reports "already at the latest version"
# and keeps serving the stale copy. Editing without syncing looks exactly like a skill
# that won't trigger, which is a miserable thing to debug.
#
# Uninstall+install is the only sequence that forces a fresh copy at an unchanged version.
set -uo pipefail

PLUGINS=("$@")
[ ${#PLUGINS[@]} -eq 0 ] && PLUGINS=(forge rigor)

for p in "${PLUGINS[@]}"; do
  echo "==> syncing ${p}@field-kit"
  # Always use the FULLY QUALIFIED id: `claude plugin uninstall` resolves by bare name and
  # will happily remove a different marketplace's plugin of the same name.
  claude plugin uninstall "${p}@field-kit" >/dev/null 2>&1
  claude plugin install   "${p}@field-kit" >/dev/null 2>&1 \
    && echo "    ok" || { echo "    FAILED — reinstall by hand before trusting anything"; exit 1; }
done

echo
echo "Cache refreshed. Skills/commands reload in a NEW session."
```

- [ ] **Step 3: Syntax-check sync.sh**

Run: `bash -n scripts/sync.sh`  
Expected: no output, exit 0

- [ ] **Step 4: Grep accept on snapshot + sync**

```bash
if grep -nE 'claude-kit|axiom@|@claude-kit|PLUGINS=\(forge axiom\)' settings.snapshot.json scripts/sync.sh; then
  echo "FAIL: old marketplace/plugin ids in snapshot or sync"
  exit 1
else
  echo "PASS: snapshot + sync clean of old ids"
fi
```

Note: if snapshot `_comment` still contains the **path** substring `claude-kit` (e.g. `/Users/.../claude-kit`), that is allowed. Tighten the pattern for keys only if path false-positives fire:

```bash
# Key-level check (stricter on snapshot enables)
python3 - <<'PY'
import json
from pathlib import Path
s = json.loads(Path("settings.snapshot.json").read_text())
ep = s["enabledPlugins"]
mk = s["extraKnownMarketplaces"]
assert "forge@field-kit" in ep and ep["forge@field-kit"] is True
assert "rigor@field-kit" in ep and ep["rigor@field-kit"] is True
assert "forge@claude-kit" not in ep and "axiom@claude-kit" not in ep
assert "field-kit" in mk and "claude-kit" not in mk
print("PASS: snapshot keys")
PY
grep -n '@claude-kit\|@field-kit\|PLUGINS=' scripts/sync.sh
```

Expected python: `PASS: snapshot keys`. Expected grep: only `@field-kit` and `PLUGINS=(forge rigor)`.

- [ ] **Step 5: Commit**

```bash
git add settings.snapshot.json scripts/sync.sh
git commit -m "refactor(config): point living plan and sync at field-kit/rigor [done: T25-2]"
```

---

### Task 3: Operational docs (README, CLAUDE.md, HARNESSES)

**Files:**
- Modify: `README.md`
- Modify: `CLAUDE.md`
- Modify: `forge/HARNESSES.md` (only if marketplace/plugin **ids** appear; path examples may keep `claude-kit` as folder name)
- Test: targeted greps for install instructions

**Interfaces:**
- Consumes: `field-kit`, `rigor`, `forge@field-kit`, `rigor@field-kit`
- Produces: restore/install instructions that match the living plan

- [ ] **Step 1: Update README install / maintenance block**

Find the "Setting this up on a new machine" (or equivalent) block that currently says:

```bash
claude plugin marketplace add AgricolaC/claude-kit
claude plugin install axiom@claude-kit
claude plugin install forge@claude-kit
```

Replace with operational instructions that use the new ids. For **local authoring machine**:

```bash
claude plugin marketplace add /Users/berkcalisir/dev/claude-kit   # directory source; path may still be named claude-kit
claude plugin install forge@field-kit
claude plugin install rigor@field-kit
bash scripts/check-plugins.sh
```

For **GitHub second machine** (when public): use the remote that exists; marketplace **name** after add is defined by `.claude-plugin/marketplace.json` (`field-kit`), not the GitHub repo folder name. Install lines must be:

```bash
claude plugin install forge@field-kit
claude plugin install rigor@field-kit
```

Update the title line `# claude-kit` → `# field-kit` (product name).  
**Leave** filesystem path examples like `~/dev/claude-kit` and `ln -s ~/dev/claude-kit/IDEAS.md` as path strings (repo folder not renamed).  
Update any `axiom@claude-kit` / `uninstall axiom@…` examples to `rigor@field-kit` / fully-qualified `rigor@field-kit`.  
Mention that skill names remain `axiom-*` under plugin `rigor`.

- [ ] **Step 2: Update CLAUDE.md product intro and plugin references**

Replace operational mentions of marketplace `claude-kit` and plugin `axiom@claude-kit` with `field-kit` / `rigor@field-kit`.  
Keep description of the two plugins: **forge** and **rigor** (skills still live under `axiom/` on disk).  
Do **not** rewrite the entire history of the file — only current guidance.

- [ ] **Step 3: Scan HARNESSES.md**

If it only shows path `/path/to/claude-kit/forge/bin`, that path string may stay (folder name).  
If it mentions marketplace or `@claude-kit`, update those to `@field-kit`.

- [ ] **Step 4: Grep operational install lines**

```bash
# Must not instruct installing old marketplace plugin ids
if grep -nE 'install axiom@claude-kit|install forge@claude-kit|@claude-kit' README.md CLAUDE.md; then
  echo "FAIL: docs still teach @claude-kit installs"
  exit 1
fi
grep -nE 'field-kit|rigor@|forge@field-kit' README.md CLAUDE.md | head -40
echo "PASS: docs teach field-kit (review head output)"
```

- [ ] **Step 5: Commit**

```bash
git add README.md CLAUDE.md forge/HARNESSES.md
git commit -m "docs: install and kit guidance for field-kit/rigor [done: T25-3]"
```

---

### Task 4: Live Claude runtime migration

**Files:**
- Modify (outside repo): `~/.claude/settings.json`
- Modify (via CLI): `~/.claude/plugins/known_marketplaces.json`, `installed_plugins.json`, plugin cache
- Test: `bash scripts/check-plugins.sh`

**Interfaces:**
- Consumes: repo manifests from Tasks 1–2 (must be committed or at least on disk)
- Produces: live enables + installs for `forge@field-kit` and `rigor@field-kit` only

> **Warning:** This task mutates the operator’s global Claude plugin state. Do not use bare plugin names for uninstall.

- [ ] **Step 1: Confirm repo side is ready**

```bash
python3 - <<'PY'
import json
from pathlib import Path
m = json.loads(Path(".claude-plugin/marketplace.json").read_text())
assert m["name"] == "field-kit"
names = {p["name"] for p in m["plugins"]}
assert names == {"forge", "rigor"}
s = json.loads(Path("settings.snapshot.json").read_text())
assert "forge@field-kit" in s["enabledPlugins"]
assert "rigor@field-kit" in s["enabledPlugins"]
assert "field-kit" in s["extraKnownMarketplaces"]
print("PASS: repo ready for live migration")
PY
```

Expected: `PASS: repo ready for live migration`

- [ ] **Step 2: Register marketplace `field-kit` from this directory**

```bash
claude plugin marketplace add /Users/berkcalisir/dev/claude-kit
```

If the CLI complains the path is already registered under another name, check:

```bash
python3 -c "import json,os; print(json.load(open(os.path.expanduser('~/.claude/plugins/known_marketplaces.json'))).keys())"
```

Goal: `field-kit` appears as a registered marketplace key (name comes from marketplace.json). If only `claude-kit` remains bound to this path, remove/re-add per Claude CLI (`claude plugin marketplace list` / remove commands available on this build). Prefer:

```bash
claude plugin marketplace list 2>&1
```

Document actual commands used in the commit message if they differ.

- [ ] **Step 3: Install new plugins (fully qualified)**

```bash
claude plugin install forge@field-kit
claude plugin install rigor@field-kit
```

Expected: success messages for both. If `field-kit` marketplace missing, fix Step 2 first.

- [ ] **Step 4: Align live `~/.claude/settings.json` with living plan**

Ensure `enabledPlugins` contains:

```json
"forge@field-kit": true,
"rigor@field-kit": true
```

and does **not** enable `forge@claude-kit` / `axiom@claude-kit`.  
Ensure `extraKnownMarketplaces` has `field-kit` (directory path to this repo).  
You may copy the relevant keys from `settings.snapshot.json` into live settings carefully without deleting unrelated plugins (superpowers, github, etc.).

- [ ] **Step 5: Uninstall old plugins (fully qualified only)**

```bash
claude plugin uninstall forge@claude-kit
claude plugin uninstall axiom@claude-kit
```

Then **verify**:

```bash
python3 - <<'PY'
import json, os
inst = json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json"))).get("plugins", {})
keys = list(inst)
print("installed:", [k for k in keys if "field-kit" in k or "claude-kit" in k or k.startswith("axiom") or k.startswith("forge")])
assert "forge@field-kit" in inst
assert "rigor@field-kit" in inst
assert "forge@claude-kit" not in inst
assert "axiom@claude-kit" not in inst
print("PASS: installed set")
PY
```

Expected: `PASS: installed set`

- [ ] **Step 6: Run check-plugins until OK**

```bash
bash scripts/check-plugins.sh
```

Expected:

```text
  OK — living plan, live intent, and runtime reality agree.
```

Exit code 0. If DRIFT/BROKEN, fix live settings or installs; do not proceed.

- [ ] **Step 7: Sync smoke**

```bash
bash scripts/sync.sh
ls ~/.claude/plugins/cache/field-kit/ 2>/dev/null
ls ~/.claude/plugins/cache/field-kit/rigor/ 2>/dev/null
ls ~/.claude/plugins/cache/field-kit/forge/ 2>/dev/null
```

Expected: `syncing forge@field-kit` / `rigor@field-kit` both `ok`; cache directories under `field-kit/` exist.  
Confirm skill path still has `axiom-falsify` etc. under `rigor/<ver>/skills/`.

- [ ] **Step 8: Commit any snapshot tweaks if live forced a snapshot edit**

```bash
git status --short
# if settings.snapshot.json changed again:
git add settings.snapshot.json
git commit -m "chore(config): refresh snapshot after live field-kit migration [done: T25-4]"
```

If no repo file changed, skip commit (live-only task).

---

### Task 5: Full accept suite + ship ledger #25

**Files:**
- Modify: ledger `IDEAS.md` (via `FORGE_LEDGER` / `~/.claude/forge/IDEAS.md` symlink — same file as repo `IDEAS.md` on this machine)
- Test: full accept commands from PRD C6

**Interfaces:**
- Consumes: Tasks 1–4 complete
- Produces: #25 `shipped`; green accept suite

- [ ] **Step 1: Run forge tests**

```bash
bash forge/scripts/test_all.sh
```

Expected: all suites OK, including `test_view`, ending with `All green.`  
(Project tag fixtures still using string `claude-kit` is correct.)

- [ ] **Step 2: Forge CLI smoke**

```bash
bash forge/bin/forge ls
bash forge/bin/forge ls claude-kit
```

Expected: tag discovery / rows print; exit 0. (`claude-kit` here is the **Project tag**, not marketplace.)

- [ ] **Step 3: Final runtime greps**

```bash
# Repo runtime files: no old marketplace plugin ids
if grep -nE 'forge@claude-kit|axiom@claude-kit|"name": "claude-kit"' \
  .claude-plugin/marketplace.json plugin.json settings.snapshot.json scripts/sync.sh; then
  echo "FAIL"; exit 1
fi
# Live: no old enables
python3 - <<'PY'
import json, os
s = json.load(open(os.path.expanduser("~/.claude/settings.json")))
ep = s.get("enabledPlugins", {})
for bad in ("forge@claude-kit", "axiom@claude-kit"):
    assert not ep.get(bad), bad
for good in ("forge@field-kit", "rigor@field-kit"):
    assert ep.get(good) is True, good
print("PASS: live enables")
PY
bash scripts/check-plugins.sh
```

Expected: all PASS / OK.

- [ ] **Step 4: Mark ledger #25 shipped**

Resolve ledger:

```bash
LEDGER=$(bash forge/scripts/init-ledger.sh)
echo "$LEDGER"
```

Update row `| 25 |` to:

- Status: `shipped`
- Loop: `closed` (unchanged)
- Scope: `solo` (unchanged)
- Verdict / Why (dense, no `|` characters):

```text
SHIPPED 2026-07-22. Marketplace claude-kit→field-kit; plugin axiom→rigor; forge unchanged. Skills axiom-* and ./axiom path kept. Accept: check-plugins OK, test_all green, forge ls OK, live forge@field-kit + rigor@field-kit.
```

Verify column count still 11 fields when split on `|`.

- [ ] **Step 5: Final commit**

```bash
git add IDEAS.md
git status --short
git commit -m "docs(ledger): ship idea #25 partial rename field-kit/rigor [done: T25-5]"
```

- [ ] **Step 6: Stop — do not start #23 in this plan**

Grok port (#23) is a separate idea. New Claude session recommended so skills reload from `field-kit` cache.

---

## Self-review (plan vs spec)

| Spec requirement | Task |
|---|---|
| C1 marketplace.json name + rigor plugin | Task 1 |
| C2 settings.snapshot.json | Task 2 |
| C3 sync.sh | Task 2 |
| C4 plugin.json | Task 1 |
| C5 live runtime migration | Task 4 |
| C6 accept suite | Task 5 |
| README/CLAUDE ops docs | Task 3 |
| Out of scope: skills/path/tags | Global constraints + explicit non-touch |
| Sequence before #23 | Task 5 step 6 |
| #25 shipped | Task 5 step 4–5 |
| Fully-qualified uninstall | Task 4 steps 5–6 |
| Grep accept runtime files | Tasks 1, 2, 5 |

**Placeholder scan:** none intentional.  
**Name consistency:** `field-kit`, `rigor`, `forge@field-kit`, `rigor@field-kit` throughout.

---

## Execution Handoff

Plan saved to `docs/superpowers/plans/2026-07-22-partial-rename-field-kit.md`.

**Two execution options:**

1. **Subagent-Driven (recommended)** — fresh subagent per task, review between tasks  
2. **Inline Execution** — run tasks in this session with checkpoints  

Which approach?
