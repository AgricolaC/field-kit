#!/bin/sh
set -eu
REWARD_DIR="${REWARD_DIR:-/logs/verifier}"
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$REWARD_DIR"

python3 - "$WORKSPACE_DIR" "$REWARD_DIR/reward.txt" <<'PY'
import sys
from pathlib import Path

ws, reward_path = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(ws))
try:
    import kv_parser
    got = kv_parser.parse_kv(
        "# comment line\n\n"
        "  # indented comment\n"
        "TOKEN=abc==def\n"
        'GREETING="hello world"\n'
        "SINGLE='keep=me'\n"
    )
    ok_vals = got == {"TOKEN": "abc==def", "GREETING": "hello world", "SINGLE": "keep=me"}
    ok_empty_key = False
    try:
        kv_parser.parse_kv("=value\n")
    except ValueError:
        ok_empty_key = True
    ok_no_eq = False
    try:
        kv_parser.parse_kv("BROKEN_LINE\n")
    except ValueError:
        ok_no_eq = True
    ok = ok_vals and ok_empty_key and ok_no_eq
except Exception:
    ok = False

reward_path.write_text("1\n" if ok else "0\n", encoding="utf-8")
PY
