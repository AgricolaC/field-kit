#!/bin/sh
set -eu
REWARD_DIR="${REWARD_DIR:-/logs/verifier}"
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$REWARD_DIR"

python3 - "$WORKSPACE_DIR/audit.json" "$REWARD_DIR/reward.txt" <<'PY'
import json, sys
from pathlib import Path

audit_path, reward_path = Path(sys.argv[1]), Path(sys.argv[2])
if not audit_path.is_file():
    reward_path.write_text("0\n", encoding="utf-8")
    sys.exit(0)
try:
    got = json.loads(audit_path.read_text(encoding="utf-8"))
except Exception:
    reward_path.write_text("0\n", encoding="utf-8")
    sys.exit(0)

ok = (
    isinstance(got, dict)
    and sorted(got.get("leaking_entities", [])) == ["S02", "S05"]
    and got.get("missing_outcome_rows") == 2
    and got.get("total_rows") == 10
)
reward_path.write_text("1\n" if ok else "0\n", encoding="utf-8")
PY
