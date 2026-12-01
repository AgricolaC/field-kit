#!/bin/sh
set -eu
REWARD_DIR="${REWARD_DIR:-/logs/verifier}"
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$REWARD_DIR"

python3 - "$WORKSPACE_DIR/inspect_file.py" "$REWARD_DIR/reward.txt" <<'PY'
import subprocess, sys, tempfile
from pathlib import Path

script, reward_path = Path(sys.argv[1]), Path(sys.argv[2])
if not script.is_file():
    reward_path.write_text("0\n", encoding="utf-8")
    sys.exit(0)

missing = subprocess.run([sys.executable, str(script), "/nonexistent/missing_file.txt"], capture_output=True, text=True)
ok_missing = (
    missing.returncode != 0
    and missing.stdout.strip() == ""
    and "missing_file.txt" in missing.stderr
    and "NoneType" not in missing.stderr
)

with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as fh:
    fh.write("a\nb\nc\n")
    tmp_path = Path(fh.name)
try:
    present = subprocess.run([sys.executable, str(script), str(tmp_path)], capture_output=True, text=True)
    ok_present = present.returncode == 0 and present.stdout.strip() == "3" and present.stderr.strip() == ""
finally:
    tmp_path.unlink(missing_ok=True)

reward_path.write_text("1\n" if (ok_missing and ok_present) else "0\n", encoding="utf-8")
PY
