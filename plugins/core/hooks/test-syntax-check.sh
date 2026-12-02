#!/bin/bash
# Test harness for syntax-check.sh (cross-harness PostToolUse syntax check).
set -u

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

HOOK="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)/syntax-check.sh"
TMPDIR_TEST=$(mktemp -d)
trap 'rm -rf "$TMPDIR_TEST"' EXIT

pass=0
fail=0
ok() { pass=$((pass + 1)); }
bad() { echo "FAIL [$1] $2"; fail=$((fail + 1)); }

claude_clean() {
  local label="$1" path="$2" out rc=0
  out=$(jq -cn --arg p "$path" '{tool_name:"Edit",tool_input:{file_path:$p}}' | "$HOOK" claude 2>&1) || rc=$?
  [ "$rc" -eq 0 ] && [ -z "$out" ] && ok || bad "$label" "rc=$rc out=$out"
}

claude_err() {
  local label="$1" path="$2" needle="$3" out rc=0 ctx
  out=$(jq -cn --arg p "$path" '{tool_name:"Write",tool_input:{file_path:$p}}' | "$HOOK" claude 2>&1) || rc=$?
  ctx=$(printf '%s' "$out" | jq -r '.hookSpecificOutput.additionalContext // empty' 2>/dev/null)
  if [ "$rc" -eq 0 ] && [[ "$ctx" == *"$needle"* ]]; then
    ok
  else
    bad "$label" "rc=$rc out=$out"
  fi
}

agy_clean() {
  local label="$1" path="$2" out err rc=0
  err=$(mktemp)
  out=$(jq -cn --arg p "$path" '{toolCall:{name:"edit_file",args:{Path:$p}}}' | "$HOOK" antigravity 2>"$err") || rc=$?
  local err_txt
  err_txt=$(cat "$err")
  rm -f "$err"
  [ "$rc" -eq 0 ] && [ "$out" = "{}" ] && [ -z "$err_txt" ] && ok || bad "$label" "rc=$rc out=$out err=$err_txt"
}

agy_err() {
  local label="$1" path="$2" needle="$3" out err rc=0
  err=$(mktemp)
  out=$(jq -cn --arg p "$path" '{toolCall:{name:"write_file",args:{Path:$p}}}' | "$HOOK" antigravity 2>"$err") || rc=$?
  local err_txt
  err_txt=$(cat "$err")
  rm -f "$err"
  if [ "$rc" -eq 0 ] && [ "$out" = "{}" ] && [[ "$err_txt" == *"$needle"* ]]; then
    ok
  else
    bad "$label" "rc=$rc out=$out err=$err_txt"
  fi
}

# Python
printf 'def add(a, b):\n    return a + b\n' > "$TMPDIR_TEST/good.py"
printf 'def broken(:\n    pass\n' > "$TMPDIR_TEST/bad.py"
claude_clean "valid python" "$TMPDIR_TEST/good.py"
claude_err "invalid python" "$TMPDIR_TEST/bad.py" "Python syntax error"
agy_clean "antigravity valid python" "$TMPDIR_TEST/good.py"
agy_err "antigravity invalid python" "$TMPDIR_TEST/bad.py" "Python syntax error"

# JSON
printf '{"ok": true, "n": 1}\n' > "$TMPDIR_TEST/good.json"
printf '{"ok": true,}\n' > "$TMPDIR_TEST/bad.json"
claude_clean "valid json" "$TMPDIR_TEST/good.json"
claude_err "invalid json" "$TMPDIR_TEST/bad.json" "JSON syntax error"
agy_err "antigravity invalid json" "$TMPDIR_TEST/bad.json" "JSON syntax error"

# TOML
printf '[section]\nkey = "val"\n' > "$TMPDIR_TEST/good.toml"
printf '[section\nkey = \n' > "$TMPDIR_TEST/bad.toml"
claude_clean "valid toml" "$TMPDIR_TEST/good.toml"
claude_err "invalid toml" "$TMPDIR_TEST/bad.toml" "TOML syntax error"

# Shell (.sh)
printf '#!/bin/bash\nif [ -n "ok" ]; then echo hi; fi\n' > "$TMPDIR_TEST/good.sh"
printf '#!/bin/bash\nif [ -n "bad" ]; echo hi\n' > "$TMPDIR_TEST/bad.sh"
claude_clean "valid sh" "$TMPDIR_TEST/good.sh"
claude_err "invalid sh" "$TMPDIR_TEST/bad.sh" "Shell syntax error"
agy_err "antigravity invalid sh" "$TMPDIR_TEST/bad.sh" "Shell syntax error"

# Extensionless shebang scripts
printf '#!/usr/bin/env python3\nx = (\n' > "$TMPDIR_TEST/py_tool"
printf '#!/usr/bin/env bash\nif true; echo oops\n' > "$TMPDIR_TEST/sh_tool"
claude_err "extensionless python shebang" "$TMPDIR_TEST/py_tool" "Python syntax error"
claude_err "extensionless bash shebang" "$TMPDIR_TEST/sh_tool" "Shell syntax error"

# Unsupported extensions, missing files, and malformed stdin fail open cleanly
printf '# just markdown\n{ not json\n' > "$TMPDIR_TEST/notes.md"
claude_clean "markdown ignored" "$TMPDIR_TEST/notes.md"
claude_clean "missing file fails open" "$TMPDIR_TEST/does_not_exist.py"

out=$(printf 'not-json' | "$HOOK" claude 2>&1)
[ -z "$out" ] && ok || bad "claude malformed stdin fails open" "out=$out"
out=$(printf 'not-json' | "$HOOK" antigravity 2>&1)
[ "$out" = "{}" ] && ok || bad "antigravity malformed stdin fails open" "out=$out"

# Double-JSON-encoded Antigravity Path argument
double_quoted=$(jq -rn --arg p "$TMPDIR_TEST/bad.py" '$p | tojson')
err=$(mktemp)
out=$(jq -cn --arg dp "$double_quoted" '{toolCall:{name:"edit_file",args:{Path:$dp}}}' | "$HOOK" antigravity 2>"$err")
err_txt=$(cat "$err")
rm -f "$err"
if [ "$out" = "{}" ] && [[ "$err_txt" == *"Python syntax error"* ]]; then
  ok
else
  bad "antigravity double-encoded path" "out=$out err=$err_txt"
fi

echo ""
echo "syntax-check: passed: $pass, failed: $fail"
[ "$fail" -eq 0 ] || exit 1
