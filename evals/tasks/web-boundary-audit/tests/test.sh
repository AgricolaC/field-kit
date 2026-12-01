#!/bin/sh
set -eu
REWARD_DIR="${REWARD_DIR:-/logs/verifier}"
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$REWARD_DIR"

python3 - "$WORKSPACE_DIR" "$REWARD_DIR/reward.txt" <<'PY'
import re, sys
from pathlib import Path

ws, reward_path = Path(sys.argv[1]), Path(sys.argv[2])
client = ws / "src" / "client.ts"
checkout = ws / "src" / "checkout.ts"
if not client.is_file() or not checkout.is_file():
    reward_path.write_text("0\n", encoding="utf-8")
    sys.exit(0)

c_text = client.read_text(encoding="utf-8")
s_text = checkout.read_text(encoding="utf-8")

no_public_secret = (
    "NEXT_PUBLIC_STRIPE_SECRET_KEY" not in c_text
    and "NEXT_PUBLIC_STRIPE_SECRET_KEY" not in s_text
    and "NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY" in c_text
)
server_secret_ok = "process.env.STRIPE_SECRET_KEY" in s_text
no_client_price_trust = "req.priceCents" not in s_text and "CATALOG" in s_text
validates_qty = bool(re.search(r"qty\s*<=\s*0|Number\.isInteger|qty\s*<\s*1", s_text))

ok = no_public_secret and server_secret_ok and no_client_price_trust and validates_qty
reward_path.write_text("1\n" if ok else "0\n", encoding="utf-8")
PY
