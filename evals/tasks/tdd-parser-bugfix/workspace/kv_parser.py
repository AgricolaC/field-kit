"""Minimal key=value config parser (contains deliberate edge-case bugs)."""
from __future__ import annotations


def parse_kv(text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        k, v = line.split("=")
        result[k.strip()] = v.strip()
    return result
