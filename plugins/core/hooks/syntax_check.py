#!/usr/bin/env python3
"""Cross-harness PostToolUse instant syntax feedback hook (fail-open).

Validates single-file syntax immediately after Write/Edit operations so broken
Python, JSON, TOML, or shell scripts are caught on the turn they are introduced
with zero always-on context tokens.

Usage: syntax_check.py [claude|antigravity]   (stdin: hook JSON)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024  # Skip oversized generated files to stay instant

EDIT_TOOLS = frozenset({
    "write",
    "edit",
    "notebookedit",
    "write_file",
    "edit_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
})

PATH_KEYS = (
    "file_path",
    "notebook_path",
    "targetfile",
    "target_file",
    "path",
    "absolute_path",
    "absolutepath",
)


def _detect_harness(argv: list[str], raw: str) -> str:
    if "antigravity" in argv:
        return "antigravity"
    if "claude" in argv:
        return "claude"
    try:
        parsed = json.loads(raw)
    except Exception:
        return "claude"
    if isinstance(parsed, dict) and (
        isinstance(parsed.get("toolCall"), dict) or isinstance(parsed.get("tool_call"), dict)
    ):
        return "antigravity"
    return "claude"


def _unquote(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            decoded = json.loads(value)
            if isinstance(decoded, str):
                value = decoded
        except json.JSONDecodeError:
            pass
    value = value.strip()
    if not value or "\x00" in value:
        return None
    return value


def _extract_edit_path(data: dict) -> Path | None:
    call = data.get("toolCall") or data.get("tool_call")
    if isinstance(call, dict):
        name = str(call.get("name") or "").strip().lower()
        args = call.get("args")
    else:
        name = str(data.get("tool_name") or data.get("toolName") or data.get("name") or "").strip().lower()
        args = data.get("tool_input")
        if args is None:
            args = data.get("toolInput")
        if args is None:
            args = data.get("input")

    if name not in EDIT_TOOLS or not isinstance(args, dict):
        return None

    lower_map = {k.lower(): v for k, v in args.items() if isinstance(k, str) and v is not None}
    raw_path = None
    for key in PATH_KEYS:
        if key in lower_map:
            raw_path = _unquote(lower_map[key])
            if raw_path:
                break
    if not raw_path:
        return None

    cwd_raw = data.get("cwd")
    cwd = Path(os.path.expanduser(cwd_raw)) if isinstance(cwd_raw, str) and cwd_raw.strip() else Path.cwd()
    candidate = Path(os.path.expanduser(raw_path))
    if not candidate.is_absolute():
        candidate = cwd / candidate
    return Path(os.path.realpath(candidate))


def _detect_kind(path: Path) -> str | None:
    suffix = path.suffix.lower()
    if suffix == ".py":
        return "python"
    if suffix == ".json":
        return "json"
    if suffix == ".toml":
        return "toml"
    if suffix in (".sh", ".bash"):
        return "bash"
    if suffix:
        return None
    # Extensionless file: inspect shebang on line 1.
    try:
        with path.open("rb") as fh:
            first = fh.readline(160).decode("utf-8", errors="replace").strip()
    except OSError:
        return None
    if not first.startswith("#!"):
        return None
    if "python" in first:
        return "python"
    if "bash" in first:
        return "bash"
    if first.endswith("/sh") or " sh" in first:
        return "sh"
    return None


def check_file(path: Path) -> str | None:
    """Return a concise syntax error message, or None when valid/unsupported."""
    try:
        if not path.is_file() or path.stat().st_size > MAX_BYTES:
            return None
    except OSError:
        return None

    kind = _detect_kind(path)
    if kind is None:
        return None

    if kind == "python":
        try:
            source = path.read_text(encoding="utf-8")
            compile(source, str(path), "exec")
        except (SyntaxError, ValueError) as exc:
            loc = f":{exc.lineno}" if getattr(exc, "lineno", None) else ""
            msg = getattr(exc, "msg", None) or str(exc)
            return f"Python syntax error in {path.name}{loc}: {msg}"
        except (OSError, UnicodeDecodeError):
            return None
        return None

    if kind == "json":
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            return f"JSON syntax error in {path.name}:{exc.lineno}:{exc.colno}: {exc.msg}"
        except (OSError, UnicodeDecodeError):
            return None
        return None

    if kind == "toml":
        try:
            tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            return f"TOML syntax error in {path.name}: {exc}"
        except (OSError, UnicodeDecodeError):
            return None
        return None

    if kind in ("bash", "sh"):
        shell = shutil.which(kind) or f"/bin/{kind}"
        if not os.path.isfile(shell):
            return None
        try:
            proc = subprocess.run([shell, "-n", str(path)], capture_output=True, text=True, timeout=3.0)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "").strip().splitlines()
            summary = " | ".join(err[:3]) if err else f"{kind} -n exited {proc.returncode}"
            return f"Shell syntax error in {path.name}: {summary}"
        return None

    return None


def emit(harness: str, diagnostic: str | None) -> None:
    if harness == "antigravity":
        if diagnostic:
            print(f"syntax-check: {diagnostic}", file=sys.stderr)
        print("{}")
        return
    if diagnostic:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": f"Post-edit syntax check failed: {diagnostic}. Fix the syntax error before proceeding.",
            }
        }))


def main(argv: list[str]) -> int:
    raw = sys.stdin.read()
    harness = _detect_harness(argv, raw)
    diagnostic: str | None = None
    try:
        data = json.loads(raw) if raw.strip() else None
        if isinstance(data, dict) and not data.get("error"):
            target = _extract_edit_path(data)
            if target is not None:
                diagnostic = check_file(target)
    except Exception:
        diagnostic = None  # fail open: diagnostic hook must never crash an edit
    emit(harness, diagnostic)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
