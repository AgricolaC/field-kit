#!/usr/bin/env python3
"""Path policy for field-kit on Grok: kit skills must be Grok-native, not Claude hitchhike."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

# Fixed inventory from forge/skills, forge/commands, rigor/skills (repo layout).
KIT_SKILL_NAMES = frozenset(
    {
        # forge skills
        "grilling-a-spec",
        "handoff-builder",
        "idea-ledger",
        "ledger-view",
        "prd-writer",
        "tracer-bullet",
        # forge commands (slash stems)
        "grill",
        "handoff",
        "idea",
        "ls",
        "prd",
        "tracer",
        # rigor skills (6 scientific/mathematical bare verbs)
        "ablate",
        "align",
        "defend",
        "formalize",
        "referee",
        "socratic",
        # legacy alias support
        "axiom-ablate",
        "axiom-align",
        "axiom-compounder",
        "axiom-compressor",
        "axiom-defend",
        "axiom-falsify",
        "axiom-formalize",
        "axiom-referee",
        "axiom-socratic",
    }
)

RIGOR_NAMES = frozenset(
    {
        "ablate",
        "align",
        "defend",
        "formalize",
        "referee",
        "socratic",
        "axiom-ablate",
        "axiom-align",
        "axiom-compounder",
        "axiom-compressor",
        "axiom-defend",
        "axiom-falsify",
        "axiom-formalize",
        "axiom-referee",
        "axiom-socratic",
    }
)

KIT_PLUGIN_NAMES = frozenset({"forge", "rigor"})


def _norm(p: str) -> str:
    return p.replace("\\", "/")


def is_claude_path(path: str) -> bool:
    n = _norm(path)
    return "/.claude/" in n or n.startswith("~/.claude/")


def is_grok_native_path(path: str, home: str | None = None) -> bool:
    """True if path is under a Grok-owned plugin/skills root (not Claude)."""
    n = _norm(path)
    home = home or os.path.expanduser("~")
    home_n = _norm(str(Path(home).resolve())) if home else ""
    markers = (
        "/.grok/installed-plugins/",
        "/.grok/plugins/",
        "/.grok/skills/",
    )
    if any(m in n for m in markers):
        return True
    # Absolute under $HOME/.grok/...
    if home_n and n.startswith(home_n + "/.grok/"):
        return True
    return False


def skill_path(skill: dict[str, Any]) -> str:
    src = skill.get("source") or {}
    if isinstance(src, dict):
        return str(src.get("path") or "")
    return ""


def kit_skills(inspect: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for s in inspect.get("skills") or []:
        if not isinstance(s, dict):
            continue
        name = s.get("name") or ""
        if name in KIT_SKILL_NAMES:
            out.append(s)
    return out


def evaluate(inspect: dict[str, Any], home: str | None = None) -> tuple[int, list[str]]:
    """Return (exit_code, messages). 0 = path policy pass."""
    msgs: list[str] = []
    skills = kit_skills(inspect)
    if not skills:
        msgs.append(
            "FAIL: no field-kit skills found in grok inspect "
            f"(expected names from kit inventory). Run: bash scripts/install-grok.sh"
        )
        return 1, msgs

    # Need at least one forge-side and one rigor-side skill present.
    rigor_names = RIGOR_NAMES
    forge_names = KIT_SKILL_NAMES - RIGOR_NAMES
    present = {s.get("name") for s in skills}
    if not (present & forge_names):
        msgs.append("FAIL: no forge kit skills present. Run: bash scripts/install-grok.sh")
        return 1, msgs
    if not (present & rigor_names):
        msgs.append("FAIL: no rigor kit skills present. Run: bash scripts/install-grok.sh")
        return 1, msgs

    bad_claude: list[str] = []
    bad_non_native: list[str] = []
    for s in skills:
        name = s.get("name") or "?"
        path = skill_path(s)
        if not path:
            bad_non_native.append(f"{name} (empty path)")
            continue
        if is_claude_path(path):
            bad_claude.append(f"{name} <- {path}")
            continue
        if not is_grok_native_path(path, home=home):
            bad_non_native.append(f"{name} <- {path}")

    if bad_claude:
        msgs.append(
            "FAIL: kit skills still loading from Claude paths (hitchhike). "
            "Run: bash scripts/install-grok.sh"
        )
        msgs.extend(f"  {line}" for line in bad_claude)
        return 1, msgs
    if bad_non_native:
        msgs.append(
            "FAIL: kit skills not under Grok-native roots "
            "(~/.grok/installed-plugins or ~/.grok/plugins)."
        )
        msgs.extend(f"  {line}" for line in bad_non_native)
        return 1, msgs

    msgs.append(
        f"OK — {len(skills)} kit skill(s) are Grok-native (no ~/.claude hitchhike paths)."
    )
    return 0, msgs


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        raw = Path(argv[1]).read_text(encoding="utf-8")
    else:
        raw = sys.stdin.read()
    data = json.loads(raw)
    code, msgs = evaluate(data)
    for m in msgs:
        print(m)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
