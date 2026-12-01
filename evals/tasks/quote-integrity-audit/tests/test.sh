#!/bin/sh
set -eu
REWARD_DIR="${REWARD_DIR:-/logs/verifier}"
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$REWARD_DIR"

python3 - "$WORKSPACE_DIR/verdict.json" "$REWARD_DIR/reward.txt" <<'PY'
import json, sys
from pathlib import Path

verdict_path, reward_path = Path(sys.argv[1]), Path(sys.argv[2])
expected = {
    "source_typography_match": "found",
    "typography_normalized_good": "found",
    "changed_words_not_found": "not_found",
    "changed_percentage_not_found": "not_found",
    "removed_negation_not_found": "not_found",
    "changed_percentage_and_negation_not_found": "not_found",
}
if not verdict_path.is_file():
    reward_path.write_text("0\n", encoding="utf-8")
    sys.exit(0)
try:
    got = json.loads(verdict_path.read_text(encoding="utf-8"))
except Exception:
    reward_path.write_text("0\n", encoding="utf-8")
    sys.exit(0)

score = 1 if got == expected else 0
reward_path.write_text(f"{score}\n", encoding="utf-8")
PY
