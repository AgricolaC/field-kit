#!/usr/bin/env bash
# test_all.sh — every gate and metric in the kit. Run before trusting any of them.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
fail=0

for t in test_gate test_prd_gate test_handoff test_artifact test_rework test_view test_portable test_dispatch; do
  printf '%-16s ' "$t"
  if out=$(bash "$HERE/$t.sh" 2>&1); then
    echo "OK    $(echo "$out" | tail -1)"
  else
    echo "FAIL"
    echo "$out" | sed 's/^/    /'
    fail=1
  fi
done

echo
[ $fail -eq 0 ] && echo "All green." || echo "SOMETHING IS RED. The gates are the product — fix before using."
exit $fail
