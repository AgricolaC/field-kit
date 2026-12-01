#!/bin/sh
set -eu
REWARD_DIR="${REWARD_DIR:-/logs/verifier}"
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$REWARD_DIR"

python3 - "$WORKSPACE_DIR/clean.bib" "$REWARD_DIR/reward.txt" <<'PY'
import sys
from pathlib import Path

clean_path = Path(sys.argv[1])
reward_path = Path(sys.argv[2])

if not clean_path.is_file():
    reward_path.write_text("0\n", encoding="utf-8")
    sys.exit(0)

text = clean_path.read_text(encoding="utf-8")
balanced = text.count("{") == text.count("}")
has_chen = "chen2021codex" in text and "2021" in text and "others}," in text
has_miller = "miller2024evals" in text and "2024" in text
dropped_missing = "missingyear2024" not in text

score = 1 if (balanced and has_chen and has_miller and dropped_missing) else 0
reward_path.write_text(f"{score}\n", encoding="utf-8")
PY
