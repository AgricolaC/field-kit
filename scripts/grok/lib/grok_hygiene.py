#!/usr/bin/env python3
"""Disable Claude-hitchhiked forge/rigor in Grok config without killing native installs."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Import path helpers from sibling module
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_grok_policy import KIT_PLUGIN_NAMES, is_claude_path, is_grok_native_path  # noqa: E402


def disable_keys_for_claude_kit(inspect: dict) -> list[str]:
    plugins = [p for p in (inspect.get("plugins") or []) if isinstance(p, dict)]
    by_name: dict[str, list] = {}
    for p in plugins:
        n = p.get("name") or ""
        if n in KIT_PLUGIN_NAMES:
            by_name.setdefault(n, []).append(p)

    keys: list[str] = []
    for name, group in by_name.items():
        natives = [p for p in group if is_grok_native_path(str(p.get("path") or ""))]
        claudes = [p for p in group if is_claude_path(str(p.get("path") or ""))]
        for p in claudes:
            path = str(p.get("path") or "")
            pid = p.get("id") or p.get("pluginId")
            if natives:
                keys.append(str(pid) if pid else path)
            else:
                keys.append(name)
    seen: set[str] = set()
    out: list[str] = []
    for k in keys:
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def apply_disabled(config_text: str, keys: list[str]) -> str:
    if not keys:
        return config_text
    # Ensure [plugins] exists
    if not re.search(r"(?m)^\[plugins\]\s*$", config_text):
        block = "[plugins]\ndisabled = []\nenabled = []\n"
        if config_text and not config_text.endswith("\n"):
            config_text += "\n"
        config_text += "\n" + block

    m = re.search(
        r"(?ms)^(\[plugins\]\s*\n)(.*?)(?=^\[|\Z)",
        config_text,
    )
    if not m:
        raise SystemExit("grok_hygiene: could not find [plugins] section")

    head, body = m.group(1), m.group(2)
    # Extract existing disabled strings
    dm = re.search(r"(?ms)^disabled\s*=\s*\[(.*?)\]", body)
    existing: list[str] = []
    if dm:
        existing = re.findall(r'"((?:\\.|[^"\\])*)"', dm.group(1))

    merged = existing[:]
    for k in keys:
        if k not in merged:
            merged.append(k)

    new_arr = "disabled = [\n"
    for item in merged:
        esc = item.replace("\\", "\\\\").replace('"', '\\"')
        new_arr += f'    "{esc}",\n'
    new_arr += "]\n"

    if dm:
        body2 = body[: dm.start()] + new_arr + body[dm.end() :]
        # If disabled ended mid-body, keep rest; normalize double newlines lightly
    else:
        body2 = new_arr + body

    start, end = m.start(), m.end()
    return config_text[:start] + head + body2 + config_text[end:]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inspect", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    inspect = json.loads(Path(args.inspect).read_text(encoding="utf-8"))
    keys = disable_keys_for_claude_kit(inspect)
    cfg_path = Path(args.config)
    text = cfg_path.read_text(encoding="utf-8") if cfg_path.exists() else ""
    new_text = apply_disabled(text, keys)

    print("hygiene keys:", json.dumps(keys))
    if args.write:
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(new_text, encoding="utf-8")
        print(f"wrote {cfg_path}")
    else:
        print(new_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
