#!/usr/bin/env bash
# Builds a throwaway git repo with a known rework pattern, then asserts rework.sh counts it.
set -uo pipefail
SCRIPT="$(cd "$(dirname "$0")" && pwd)/rework.sh"
TMP=$(mktemp -d); cd "$TMP"
git init -q; git config user.email t@t; git config user.name t

echo "v1" > a.py; git add .; git commit -qm "feat: add a [done: T-1]"
echo "v1" > b.py; git add .; git commit -qm "feat: add b [done: T-2]"
# T-1 gets reworked twice after being marked done; T-2 never does.
echo "v2" > a.py; git add .; git commit -qm "fix: bug in a"
echo "v3" > a.py; git add .; git commit -qm "fix: another bug in a"

out=$(bash "$SCRIPT" 2>&1)
echo "$out"
echo "---"
ok=0
echo "$out" | grep -qE "T-1[[:space:]]+2" && { echo "PASS: T-1 rework=2"; } || { echo "FAIL: T-1 should have rework=2"; ok=1; }
echo "$out" | grep -qE "T-2[[:space:]]+0" && { echo "PASS: T-2 rework=0"; } || { echo "FAIL: T-2 should have rework=0"; ok=1; }
cd /; rm -rf "$TMP"
exit $ok
