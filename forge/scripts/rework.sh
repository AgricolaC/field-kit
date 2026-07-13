#!/usr/bin/env bash
# rework.sh [repo-path]
# Metric 2 (spec §8): commits touching a ticket's files AFTER the ticket was marked done.
#
# The Stanford 100k-dev study found AI tooling inflates raw output while inflating rework more.
# Rework is the honest metric, and it targets failure mode D.
#
# Depends on the done-tag convention: commit messages contain `[done: TICKET-ID]`.
#
# "After" means AFTER IN HISTORY (`<done-sha>..HEAD`), not after in wall-clock time. Git
# timestamps have 1-second granularity, so a timestamp filter miscounts any ticket whose rework
# lands in the same second — and silently reports 0 rework, which is the one answer that flatters
# you. Ancestry is also immune to clock skew and to rebases that rewrite dates.
set -uo pipefail
cd "${1:-.}" || exit 1

printf "%-12s %-8s %s\n" "TICKET" "REWORK" "FILES REWORKED"
printf "%-12s %-8s %s\n" "------" "------" "--------------"

git log --grep='\[done: ' --format='%H %s' | while read -r sha subj; do
  id=$(echo "$subj" | sed -n 's/.*\[done: \([A-Z][A-Z]*-[0-9][0-9]*\)\].*/\1/p')
  [ -n "$id" ] || continue

  files=$(git show --name-only --format='' "$sha" | grep -v '^$' || true)
  [ -n "$files" ] || { printf "%-12s %-8s %s\n" "$id" "0" "(no files)"; continue; }

  count=0; touched=""
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    # Commits that are descendants of the done-commit and touch this file.
    n=$(git rev-list --count "${sha}..HEAD" -- "$f" 2>/dev/null || echo 0)
    if [ "$n" -gt 0 ]; then
      count=$((count + n))
      touched="$touched $f"
    fi
  done <<< "$files"

  printf "%-12s %-8s %s\n" "$id" "$count" "${touched:-none}"
done
