# Ledger Project Tagging Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Spec:** `docs/superpowers/specs/2026-07-15-ledger-project-tagging-design.md` — read it first; it holds the rationale and the binding constraints.

**Goal:** Add a `Project` tag column (field 10, comma-separated) to the single idea ledger, plus a read-only filtered view (`view.sh` / `/forge:ls`), so working in one project stops surfacing every other project's rows — without splitting the file or touching what `gate.sh`/`handoff.sh` read.

**Architecture:** One physical ledger, project-scoped views. The column is APPENDED (field 10, after Scope) so gate indices ($5/$7) and the handoff index ($9) never move. The view is a pure-read awk script following the house pattern (`handoff.sh`-style ledger resolution via `init-ledger.sh`, `test_gate.sh`-style test harness). Write path (tag inference) lives in the `idea-ledger` skill instructions.

**Tech Stack:** bash + BSD awk (macOS), markdown plugin files. No new dependencies.

## Global Constraints

- **Column order is a contract:** new columns get APPENDED, never inserted. Project is field 10, after Scope. (`IDEAS.md` header, Law 1.)
- **Tags:** lowercase-kebab; no pipes, no spaces; commas only as list separators. Empty cell = untagged/legacy.
- **`view.sh` is read-only.** It never writes anything, anywhere.
- **Command preambles use `$ARGUMENTS`, never `$1`** — positional substitution silently yields `""` when a command is invoked programmatically via the Skill tool (verified 2026-07-15 on `prd.md`).
- **The ledger of record is a SYMLINK** (`~/.claude/forge/IDEAS.md` → repo `IDEAS.md`). Any in-place rewrite must resolve the real path first and `mv` onto the REAL path, or the symlink gets replaced by a regular file and the two ledgers silently fork.
- **After editing anything under the repo, run `scripts/sync.sh`** before concluding a skill/command works — the plugin cache serves a stale copy otherwise (learnings.md 2026-07-13).
- Untagged rows must SURFACE in every filtered view. Silent row-dropping is the design's named failure mode.

---

### Task 1: `view.sh` filter mode + test harness

**Files:**
- Create: `forge/scripts/view.sh`
- Create: `forge/scripts/test_view.sh`

**Interfaces:**
- Consumes: `forge/scripts/init-ledger.sh` (echoes ledger path), fixture ledgers in `$TMP`.
- Produces: `view.sh [ledger-path] [tag]` — arg resolution mirrors `handoff.sh`: if `$1` is a file/path/`*.md`, it's the ledger and `$2` is the tag; otherwise the ledger is resolved via `init-ledger.sh` and `$1` is the tag. Filter output format (Tasks 2–4 and the command rely on it):
  ```
  == <tag> (<N> matched) ==
    <ID>   <Status>  <Type>  <Pitch, truncated to 80 chars>
  == UNTAGGED (<M>) ==
    <ID>   <Status>  <Type>  <Pitch...>
  ```

- [ ] **Step 1: Write the failing tests**

Create `forge/scripts/test_view.sh`:

```bash
#!/usr/bin/env bash
# Test harness for view.sh. Run: bash forge/scripts/test_view.sh
set -uo pipefail
HERE="$(dirname "$0")"
VIEW="$HERE/view.sh"
GATE="$HERE/gate.sh"
HANDOFF="$HERE/handoff.sh"
TMP=$(mktemp -d)
pass=0; fail=0

FIX="$TMP/IDEAS.md"
cat > "$FIX" <<'EOF'
| ID | Date | Pitch (one line) | Status | Type | Loop | Verdict / Why | Scope | Project |
|----|------|------------------|--------|------|------|---------------|-------|---------|
| T1 | 2026-07-15 | kit go row | go | tool | closed | fixture | solo | claude-kit |
| T2 | 2026-07-15 | football venture row | grilled | tool | | | | football,venture |
| T3 | 2026-07-15 | second kit row with a very long pitch that keeps going well past the eighty character mark to exercise truncation | logged | tool | | | | claude-kit |
| T4 | 2026-07-15 | legacy row, pre-Project format | parked | tool | | old 9-field | |
| T5 | 2026-07-15 | etsy row | logged | tool | | | | etsy-sheets,venture |
EOF

check() { # name, expected, actual
  if [ "$2" = "$3" ]; then echo "PASS: $1"; pass=$((pass+1));
  else echo "FAIL: $1 (expected [$2], got [$3])"; fail=$((fail+1)); fi
}

ids_matched()  { bash "$VIEW" "$FIX" "$1" | awk '/^== UNTAGGED/{u=1} /^  /{if(!u) printf "%s,", $1}' | sed 's/,$//'; }
ids_untagged() { bash "$VIEW" "$FIX" "$1" | awk '/^== UNTAGGED/{u=1;next} /^  /{if(u) printf "%s,", $1}' | sed 's/,$//'; }

# 1. single-tag filter returns exactly the matching rows (known non-zero)
check "claude-kit matches T1,T3"        "T1,T3" "$(ids_matched claude-kit)"

# 2. multi-tag row matches under EITHER tag
check "football matches T2"             "T2"    "$(ids_matched football)"
check "venture matches T2,T5"           "T2,T5" "$(ids_matched venture)"

# 3. legacy/untagged row surfaces in EVERY filtered view, never dropped
check "untagged shows T4 (claude-kit)"  "T4"    "$(ids_untagged claude-kit)"
check "untagged shows T4 (football)"    "T4"    "$(ids_untagged football)"

# 4. zero-match control (Law 2): nonexistent tag matches nothing, header says 0,
#    untagged still present
check "nosuch matches nothing"          ""      "$(ids_matched nosuch)"
bash "$VIEW" "$FIX" nosuch | grep -q '^== nosuch (0 matched) ==$'
check "nosuch header says 0 matched"    "0"     "$?"
check "untagged shows T4 (nosuch)"      "T4"    "$(ids_untagged nosuch)"

# 5. long pitch is truncated with ellipsis
bash "$VIEW" "$FIX" claude-kit | grep -q '\.\.\.$'
check "long pitch truncated"            "0"     "$?"

# missing ledger refuses
bash "$VIEW" "$TMP/nope.md" x >/dev/null 2>&1
check "missing ledger exits 1"          "1"     "$?"

rm -rf "$TMP"
echo "---"; echo "passed=$pass failed=$fail"
[ "$fail" -eq 0 ]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `bash forge/scripts/test_view.sh`
Expected: every check FAILs or errors (view.sh does not exist yet). If this passes, the harness is broken — stop.

- [ ] **Step 3: Write the implementation**

Create `forge/scripts/view.sh`:

```bash
#!/usr/bin/env bash
# view.sh [ledger-path] [tag] — project-scoped VIEW of the single ledger of record.
#
# The ledger stays ONE file (criterion 4 needs one comparison set at gate time); this
# script is the view layer that makes it feel per-project. It never writes anything.
#
#   view.sh              discovery — distinct tags with row counts, plus untagged count
#   view.sh <tag>        filter    — rows whose Project list contains <tag>, then the
#                                    UNTAGGED section. Legacy rows are NEVER dropped:
#                                    silent row-dropping is this filter's nearest failure mode.
#
# Project is field 10, APPENDED after Scope so gate.sh (Status=$5/Loop=$7) and
# handoff.sh (Scope=$9) indices stay valid. Cell = comma-separated kebab tags;
# empty = untagged/legacy row from before the column existed.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"

# Arg resolution mirrors handoff.sh: explicit ledger path first, else resolve.
if [ -f "${1:-}" ] || [[ "${1:-}" == */* ]] || [[ "${1:-}" == *.md ]]; then
  LEDGER="${1:-}"; TAG="${2:-}"
else
  LEDGER=$(bash "$HERE/init-ledger.sh"); TAG="${1:-}"
fi

[ -f "$LEDGER" ] || { echo "REFUSE: ledger not found: $LEDGER" >&2; exit 1; }

if [ -z "$TAG" ]; then
  # Discovery mode — implemented in Task 2. Until then, refuse loudly rather than
  # pretend: an empty-but-exit-0 mode would pass vacuously.
  echo "REFUSE: discovery mode not implemented yet" >&2
  exit 1
fi

awk -F'|' -v tag="$TAG" '
  function cell(n,   s) { s=$n; gsub(/^[ \t]+|[ \t]+$/, "", s); return s }
  function line(   p) {
    p = cell(4); if (length(p) > 80) p = substr(p, 1, 77) "..."
    printf "  %-5s %-9s %-9s %s\n", cell(2), cell(5), cell(6), p
  }
  !/^\|/ { next }
  { id = cell(2) }
  id == "ID" || id ~ /^-+$/ || id == "" { next }
  {
    proj = cell(10)
    if (proj == "") { u[++nu] = $0; next }
    n = split(proj, tags, ",")
    for (i = 1; i <= n; i++) {
      t = tags[i]; gsub(/^[ \t]+|[ \t]+$/, "", t)
      if (t == tag) { m[++nm] = $0; next }
    }
  }
  END {
    printf "== %s (%d matched) ==\n", tag, nm + 0
    for (i = 1; i <= nm; i++) { $0 = m[i]; line() }
    printf "== UNTAGGED (%d) ==\n", nu + 0
    for (i = 1; i <= nu; i++) { $0 = u[i]; line() }
  }
' "$LEDGER"
```

Then: `chmod +x forge/scripts/view.sh` (match the other scripts).

- [ ] **Step 4: Run tests to verify they pass**

Run: `bash forge/scripts/test_view.sh`
Expected: `passed=10 failed=0`, exit 0.

- [ ] **Step 5: Commit**

```bash
git add forge/scripts/view.sh forge/scripts/test_view.sh
git commit -m "feat(forge): add view.sh filter mode — project-scoped ledger views

Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>"
```

---

### Task 2: `view.sh` discovery mode

**Files:**
- Modify: `forge/scripts/view.sh` (replace the discovery-mode REFUSE stub)
- Modify: `forge/scripts/test_view.sh` (add discovery cases)

**Interfaces:**
- Consumes: Task 1's `view.sh` and fixture.
- Produces: no-arg mode printing one `%-20s %d` line per distinct tag (sorted), then `(untagged) <count>` last. Comma-lists are split before counting.

- [ ] **Step 1: Add failing tests**

In `forge/scripts/test_view.sh`, insert BEFORE the `rm -rf "$TMP"` line:

```bash
# 6. discovery mode: distinct tags with correct counts, comma-lists split, untagged last
disc() { bash "$VIEW" "$FIX"; }
disc | grep -Eq '^claude-kit +2$';   check "discovery: claude-kit 2" "0" "$?"
disc | grep -Eq '^venture +2$';      check "discovery: venture 2"    "0" "$?"
disc | grep -Eq '^football +1$';     check "discovery: football 1"   "0" "$?"
disc | grep -Eq '^etsy-sheets +1$';  check "discovery: etsy-sheets 1" "0" "$?"
disc | grep -Eq '^\(untagged\) +1$'; check "discovery: untagged 1"   "0" "$?"
check "discovery: untagged is last line" "(untagged)" "$(disc | tail -1 | awk '{print $1}')"
```

- [ ] **Step 2: Run tests to verify the new ones fail**

Run: `bash forge/scripts/test_view.sh`
Expected: the 6 new checks FAIL (stub exits 1); the original 10 still PASS.

- [ ] **Step 3: Implement discovery mode**

In `forge/scripts/view.sh`, replace the stub block:

```bash
if [ -z "$TAG" ]; then
  # Discovery mode — implemented in Task 2. Until then, refuse loudly rather than
  # pretend: an empty-but-exit-0 mode would pass vacuously.
  echo "REFUSE: discovery mode not implemented yet" >&2
  exit 1
fi
```

with:

```bash
if [ -z "$TAG" ]; then
  awk -F'|' '
    function cell(n,   s) { s=$n; gsub(/^[ \t]+|[ \t]+$/, "", s); return s }
    !/^\|/ { next }
    { id = cell(2) }
    id == "ID" || id ~ /^-+$/ || id == "" { next }
    {
      proj = cell(10)
      if (proj == "") { untagged++; next }
      n = split(proj, tags, ",")
      for (i = 1; i <= n; i++) {
        t = tags[i]; gsub(/^[ \t]+|[ \t]+$/, "", t)
        if (t != "") count[t]++
      }
    }
    END {
      for (t in count) printf "%-20s %d\n", t, count[t] | "sort"
      close("sort")
      printf "%-20s %d\n", "(untagged)", untagged + 0
    }
  ' "$LEDGER"
  exit 0
fi
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `bash forge/scripts/test_view.sh`
Expected: `passed=16 failed=0`, exit 0.

- [ ] **Step 5: Commit**

```bash
git add forge/scripts/view.sh forge/scripts/test_view.sh
git commit -m "feat(forge): add view.sh discovery mode — tag counts + untagged

Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>"
```

---

### Task 3: gate/handoff regression + foreign-root cases

**Files:**
- Modify: `forge/scripts/test_view.sh` (test-only task; no production code changes expected)

**Interfaces:**
- Consumes: real `gate.sh`, `handoff.sh`, `init-ledger.sh`; Task 1 fixture (its T1 row is `go`/`closed`/`solo`, T2 is `grilled` — chosen for exactly these cases).
- Produces: the standing proof that 10-field (Project-bearing) rows leave both gates' index reads unshifted, and that `view.sh` resolves `FORGE_LEDGER` from a foreign root (Law 3).

- [ ] **Step 1: Add the regression tests**

In `forge/scripts/test_view.sh`, insert BEFORE the `rm -rf "$TMP"` line:

```bash
# 7. gate.sh regression on Project-bearing rows: indices $5/$7 unshifted
bash "$GATE" "$FIX" T1 >/dev/null 2>&1; check "gate PASSes tagged go row"      "0" "$?"
bash "$GATE" "$FIX" T2 >/dev/null 2>&1; check "gate REFUSEs tagged grilled row" "1" "$?"

# 8. handoff.sh regression: reads Scope at $9, not the tag at $10
bash "$HANDOFF" "$FIX" T1 >/dev/null 2>&1; check "handoff reads solo (exit 2)" "2" "$?"

# 9. foreign root (Law 3): no-path invocation resolves FORGE_LEDGER, not a repo path
FH="$TMP/fakehome"; mkdir -p "$FH"
got=$(env HOME="$FH" FORGE_LEDGER="$FIX" bash "$VIEW" claude-kit \
      | awk '/^== UNTAGGED/{u=1} /^  /{if(!u) printf "%s,", $1}' | sed 's/,$//')
check "foreign-root resolve via FORGE_LEDGER" "T1,T3" "$got"
```

- [ ] **Step 2: Run the full suite**

Run: `bash forge/scripts/test_view.sh`
Expected: `passed=20 failed=0`, exit 0. If case 7/8 fails, STOP — the fixture or a gate script changed shape; do not patch the assertion to match.

Also run the neighbors to prove no cross-damage:
`bash forge/scripts/test_gate.sh && bash forge/scripts/test_prd_gate.sh && bash forge/scripts/test_portable.sh`
Expected: `passed=8 failed=0`, `passed=6 failed=0`, `passed=9 failed=0`.

- [ ] **Step 3: Commit**

```bash
git add forge/scripts/test_view.sh
git commit -m "test(forge): gate/handoff regression + foreign-root cases for view.sh

Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>"
```

---

### Task 4: `/forge:ls` command + `$1` preamble fixes + stale comment

**Files:**
- Create: `forge/commands/ls.md`
- Modify: `forge/commands/prd.md` (line 8)
- Modify: `forge/scripts/handoff.sh` (lines 46–47 comment)
- Modify: `forge/ROUTER.md` (ledger paragraph, one added line)

**Interfaces:**
- Consumes: Task 1–2 `view.sh` output format.
- Produces: `/forge:ls [tag]` for the operator; no programmatic consumers.

- [ ] **Step 1: Create the command**

Create `forge/commands/ls.md`:

```markdown
---
description: Project-scoped view of the idea ledger. No argument lists tags with counts; with a tag, shows that project's rows plus the untagged section.
allowed-tools: Bash(bash:*)
---

## Ledger view

!`bash "${CLAUDE_PLUGIN_ROOT}/scripts/view.sh" $ARGUMENTS`

Relay the output above verbatim in a code block — it is already compact by design.
Do not re-read the full ledger to "add detail"; the whole point of the view is not
loading every project's rows. If the operator asks about a specific row, THEN read
that row from the ledger of record.
```

Note: `$ARGUMENTS` is deliberately unquoted in the preamble and MUST NOT be changed to `$1` — positional substitution silently yields `""` under programmatic (Skill tool) invocation.

- [ ] **Step 2: Fix the same latent defect in prd.md**

In `forge/commands/prd.md`, replace:

```markdown
!`bash "${CLAUDE_PLUGIN_ROOT}/scripts/prd-gate.sh" "$1" "$PWD"`
```

with:

```markdown
!`bash "${CLAUDE_PLUGIN_ROOT}/scripts/prd-gate.sh" "$ARGUMENTS" "$PWD"`
```

- [ ] **Step 3: Correct the stale comment in handoff.sh**

In `forge/scripts/handoff.sh`, replace:

```bash
# Scope is the LAST column (field 9). It is appended rather than inserted so that gate.sh's
# Status=$5 / Loop=$7 indices stay valid — inserting mid-table would silently shift them.
```

with:

```bash
# Scope is field 9; Project (field 10) is appended AFTER it. Both trail the gate-read
# fields, so gate.sh's Status=$5 / Loop=$7 and this script's Scope=$9 stay valid —
# inserting a column mid-table would silently shift them.
```

- [ ] **Step 4: Add the view to ROUTER.md**

In `forge/ROUTER.md`, after the paragraph ending `Set \`FORGE_LEDGER\` to a git-tracked file to version it.`, add:

```markdown
View it per-project with `/forge:ls [tag]` (backed by `scripts/view.sh`). One file,
filtered views: the Project column (field 10) holds comma-separated kebab tags, and
untagged legacy rows surface in every view rather than disappearing.
```

- [ ] **Step 5: Verify**

Run: `bash -c 'CLAUDE_PLUGIN_ROOT=forge; bash "${CLAUDE_PLUGIN_ROOT}/scripts/view.sh"'`
Expected: discovery output against the real ledger — at this point in the plan (before Task 6's migration) that is just `(untagged)          12`, which is correct, not a failure. It proves the preamble line works with no argument.

Run: `bash forge/scripts/test_gate.sh && bash forge/scripts/test_prd_gate.sh && bash forge/scripts/test_portable.sh && bash forge/scripts/test_view.sh`
Expected: all green (8, 6, 9, 20).

- [ ] **Step 6: Commit**

```bash
git add forge/commands/ls.md forge/commands/prd.md forge/scripts/handoff.sh forge/ROUTER.md
git commit -m "feat(forge): /forge:ls command; fix \$1 preamble defect in prd.md; unstale handoff.sh comment

Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>"
```

---

### Task 5: contract text — ledger header + template

**Files:**
- Modify: `IDEAS.md` (repo root — this IS the ledger of record via the `~/.claude/forge/IDEAS.md` symlink; header lines only, no data rows in this task)
- Modify: `forge/templates/IDEAS.template.md`

**Interfaces:**
- Consumes: nothing.
- Produces: the documented contract that Task 6's migration and all future rows follow.

- [ ] **Step 1: Update the repo ledger header**

In `IDEAS.md`, replace:

```markdown
- **Scope** — `solo` or `split`. Set at TRACER time, on GO. Decides whether the bulk stages go to
  the cheap harness. `/handoff` refuses a `go` row that never set it.
```

with:

```markdown
- **Scope** — `solo` or `split`. Set at TRACER time, on GO. Decides whether the bulk stages go to
  the cheap harness. `/handoff` refuses a `go` row that never set it.
- **Project** — comma-separated kebab tags (no pipes, no spaces; commas only as separators).
  Empty = untagged/legacy; untagged rows surface in every `/forge:ls` view. Cross-cutting tags
  (`venture`) coexist with specific ones (`football`) — a row is findable by either.
```

And replace:

```markdown
> **Column order is a contract.** `gate.sh` reads Status and Loop by INDEX (fields 5 and 7), and
> `handoff.sh` reads Scope (field 9). New columns get APPENDED. Inserting one mid-table silently
> shifts the indices and the gate starts reading the wrong cell — which fails closed, refuses
> everything, and still passes every refuse-test. See Law 1.
```

with:

```markdown
> **Column order is a contract.** `gate.sh` reads Status and Loop by INDEX (fields 5 and 7),
> `handoff.sh` reads Scope (field 9), and `view.sh` reads Project (field 10). New columns get
> APPENDED. Inserting one mid-table silently shifts the indices and the gate starts reading the
> wrong cell — which fails closed, refuses everything, and still passes every refuse-test. See Law 1.
```

(Do NOT touch the table itself here — the header row, separator, and data rows all change together in Task 6 so the table is never momentarily inconsistent.)

- [ ] **Step 2: Update the template**

In `forge/templates/IDEAS.template.md`, make the same two header edits as Step 1 (the template's column-meanings block and contract blockquote are near-identical; the blockquote is identical). Then replace the table:

```markdown
| ID | Date | Pitch (one line) | Status | Type | Loop | Verdict / Why | Scope |
|----|------|------------------|--------|------|------|---------------|-------|
| EX-1 | 2026-07-13 | Example row — delete me | killed | tool | closed | Riskiest assumption failed: API had no such hook | |
```

with:

```markdown
| ID | Date | Pitch (one line) | Status | Type | Loop | Verdict / Why | Scope | Project |
|----|------|------------------|--------|------|------|---------------|-------|---------|
| EX-1 | 2026-07-13 | Example row — delete me | killed | tool | closed | Riskiest assumption failed: API had no such hook | | |
```

(The template's EX-1 stays untagged on purpose — a fresh user's first `/forge:ls` then demonstrates the untagged section instead of showing a tag that means nothing to them.)

- [ ] **Step 3: Verify seeding**

Run: `FH=$(mktemp -d) && env HOME="$FH" bash -c 'unset FORGE_LEDGER; bash forge/scripts/init-ledger.sh' && grep -c 'Project' "$FH/.claude/forge/IDEAS.md"`
Expected: the seeded path is echoed and the grep count is ≥ 3 (column meaning, blockquote, table header).

Run: `bash forge/scripts/test_portable.sh`
Expected: `passed=9 failed=0`.

- [ ] **Step 4: Commit**

```bash
git add IDEAS.md forge/templates/IDEAS.template.md
git commit -m "docs(forge): Project column contract in ledger header + template

Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>"
```

---

### Task 6: migrate all 12 existing rows

**Files:**
- Modify: `IDEAS.md` (repo root, via resolved real path — see the symlink warning in Global Constraints)

**Interfaces:**
- Consumes: Task 5's header contract; the tag assignments from the spec's §6 table.
- Produces: a fully tagged ledger — the untagged section starts empty.

- [ ] **Step 1: Run the migration**

```bash
LEDGER=$(bash forge/scripts/init-ledger.sh)
REAL=$(python3 -c "import os,sys; print(os.path.realpath(sys.argv[1]))" "$LEDGER")
echo "real ledger: $REAL"   # MUST print the repo path, not ~/.claude/...
awk -F'|' '
  BEGIN {
    tags["EX-1"]="claude-kit";        tags["1"]="football,venture"
    tags["2"]="yks,venture";          tags["3"]="yks,venture"
    tags["4"]="history-pov,venture";  tags["5"]="etsy-sheets,venture"
    tags["6"]="etsy-sheets,venture";  tags["7"]="portfolio"
    tags["8"]="portfolio";            tags["9"]="claude-kit"
    tags["10"]="claude-kit";          tags["11"]="claude-kit"
  }
  /^\|/ {
    id=$2; gsub(/^[ \t]+|[ \t]+$/,"",id)
    if (id=="ID")        { print $0 " Project |"; next }
    if (id ~ /^-+$/)     { print $0 "---------|"; next }
    if (id in tags)      { print $0 " " tags[id] " |"; next }
  }
  { print }
' "$REAL" > "$REAL.new" && mv "$REAL.new" "$REAL"
```

Why the `realpath` dance: `mv` onto the symlink path would replace the symlink with a regular file, silently forking `~/.claude/forge/IDEAS.md` from the repo ledger. Writing to `$REAL` and `mv`-ing onto `$REAL` keeps the link intact.

- [ ] **Step 2: Verify — counts, gates, symlink**

Run: `bash forge/scripts/view.sh`
Expected discovery output (order alphabetical, then untagged):

```
claude-kit           4
etsy-sheets          2
football             1
history-pov          1
portfolio            2
venture              6
yks                  2
(untagged)           0
```

Run: `bash forge/scripts/gate.sh "$(bash forge/scripts/init-ledger.sh)" 11 && bash forge/scripts/prd-gate.sh 11 "$PWD"; bash forge/scripts/handoff.sh 11; echo "handoff exit: $?"`
Expected: gate PASS, prd-gate PASS (two PASS lines), handoff prints SOLO and `handoff exit: 2`.

Run: `ls -la ~/.claude/forge/IDEAS.md`
Expected: still a symlink (`->` pointing at the repo file). If it is a regular file, STOP and restore from git — the migration forked the ledger.

Run: `bash forge/scripts/test_view.sh && bash forge/scripts/test_gate.sh`
Expected: 20 and 8, all green.

- [ ] **Step 3: Commit**

```bash
git add IDEAS.md
git commit -m "feat(forge): tag all 12 ledger rows with Project column

Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>"
```

---

### Task 7: tagging flow in the idea-ledger skill

**Files:**
- Modify: `forge/skills/idea-ledger/SKILL.md` (Procedure section)

**Interfaces:**
- Consumes: the contract text from Task 5.
- Produces: every future `/forge:idea` row arrives tagged; the under-60-seconds rule survives because inference costs zero questions.

- [ ] **Step 1: Update the procedure**

In `forge/skills/idea-ledger/SKILL.md`, replace:

```markdown
1. Ask ONLY for the one-line pitch, if not already obvious from what the user said.
2. Ask ONLY the type: `research` or `tool`. (This selects kill criterion 5 later.)
3. Append a row to the resolved ledger path with status `logged`. Leave Loop and
   Verdict empty.
4. Say what was logged, in one sentence. Then STOP.
```

with:

```markdown
1. Ask ONLY for the one-line pitch, if not already obvious from what the user said.
2. Ask ONLY the type: `research` or `tool`. (This selects kill criterion 5 later.)
3. Derive the Project tag — do NOT ask in the normal case. Use the session repo's name
   (`basename "$(git rev-parse --show-toplevel)"`), falling back to the working directory's
   basename; ask only when neither gives a signal. Tags are lowercase-kebab, comma-separated
   if the operator names more (e.g. `football,venture`); no pipes, no spaces.
4. Append a row to the resolved ledger path with status `logged` and Project set to the
   derived tag (field 10 — APPENDED after Scope; the column order is a contract). Leave
   Loop and Verdict empty.
5. Say what was logged AND the tag, in one sentence — "logged #12, tagged `claude-kit`" —
   so a wrong inference is visible immediately and correctable as a one-cell edit. Then STOP.
```

- [ ] **Step 2: Verify the text landed**

Run: `grep -n "tagged" forge/skills/idea-ledger/SKILL.md`
Expected: the new step 5 line appears.

- [ ] **Step 3: Commit**

```bash
git add forge/skills/idea-ledger/SKILL.md
git commit -m "feat(forge): idea-ledger infers Project tag from cwd, states it in confirmation

Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>"
```

---

### Task 8: sync and prove the served copy

**Files:**
- None created/modified. This task exists because a stale plugin cache is indistinguishable from a broken feature (learnings.md 2026-07-13), and because the file you wrote is not necessarily the file being served (the sync.sh/marker lesson).

- [ ] **Step 1: Sync**

Run: `bash scripts/sync.sh`
Expected: completes without error.

- [ ] **Step 2: Smoke-test the SERVED copy, not the repo copy**

```bash
SERVED=$(find ~/.claude/plugins/cache -path "*forge*" -name view.sh | head -1)
echo "served: $SERVED"
bash "$SERVED"
```

Expected: the same discovery output as Task 6 Step 2 (claude-kit 4 … untagged 0), produced by the CACHE copy. If `SERVED` is empty or output differs, the sync did not land — do not conclude the feature works.

- [ ] **Step 3: Update the ledger row and stop**

Set row 11's Status from `building` to `shipped` (one cell), and append to its Verdict/Why: `SHIPPED <date>. 1-week behavioral trial starts now (Loop plan); tell fires -> re-grill physical separation.` Do not start idea #10 — it is sequenced after this ships, and it is the operator's call to trigger.

```bash
git add IDEAS.md
git commit -m "chore(forge): mark idea 11 shipped; behavioral trial underway

Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>"
```

---

## Self-Review Notes (written at plan time)

- **Spec coverage:** §1 data model → Tasks 5+6; §2 contracts → Tasks 4 (comment) + 5; §3 view → Tasks 1–2; §4 command + `$1` fixes → Task 4; §5 tagging flow → Task 7; §6 migration → Task 6; §7 error handling → Tasks 1–2 (REFUSE + zero-match cases); §8 testing → Tasks 1–3; §9 loop → Task 8 Step 3; sync note → Task 8.
- **Fixture tag counts** (Task 2 expectations): claude-kit 2 (T1,T3), venture 2 (T2,T5), football 1, etsy-sheets 1, untagged 1 (T4) — checked by hand against the fixture block.
- **Migration counts** (Task 6 expectations): claude-kit 4 (EX-1,9,10,11), venture 6 (1,2,3,4,5,6), yks 2 (2,3), etsy-sheets 2 (5,6), portfolio 2 (7,8), football 1, history-pov 1 — 12 rows, 18 tag instances.
- **Status note:** row 11 is `go` at plan time. The executing agent sets it to `building` when starting Task 1 (one-cell edit), and `shipped` in Task 8 Step 3.
