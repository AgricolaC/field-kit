"""Link field-kit's global rules and Antigravity plugin into a user's home.

Every installed file is a symlink back into the clone, so each file has one
copy and nothing can drift. The installer never replaces a file it did not
make: a regular file, or a symlink that points outside the clone, is reported
and left alone for a human to resolve.

Installed:
  ~/.claude/CLAUDE.md                      -> rules/global.md
  ~/.gemini/config/plugins/field-kit/<f>   -> harness/antigravity/<f>, per file

The Antigravity plugin directory is a real directory holding file links, so
plugin discovery never has to follow a directory symlink.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

CODEX_IDLE_DAYS = 30
PLUGIN_SOURCE = Path("harness") / "antigravity"
PLUGIN_TARGET = Path(".gemini") / "config" / "plugins" / "field-kit"


@dataclass
class Link:
    target: Path
    source: Path


@dataclass
class Report:
    problems: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)


def clone_root(start: Path) -> Path:
    """The main clone, even when run from a worktree.

    Links must point at the clone that stays put. A link into a worktree
    dangles the moment the worktree is removed."""
    try:
        common = subprocess.run(
            ["git", "-C", str(start), "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        return Path(common).parent
    except (OSError, subprocess.CalledProcessError):
        return start


def links(root: Path, home: Path) -> list[Link]:
    specs = [Link(home / ".claude" / "CLAUDE.md", root / "rules" / "global.md")]
    source_dir = root / PLUGIN_SOURCE
    if source_dir.is_dir():
        for path in sorted(source_dir.rglob("*")):
            if path.is_dir() and not path.is_symlink():
                continue
            specs.append(Link(home / PLUGIN_TARGET / path.relative_to(source_dir), path))
    return specs


def _ours(link_text: str, root: Path) -> bool:
    return link_text == str(root) or link_text.startswith(str(root) + os.sep)


def _state(link: Link, root: Path) -> str:
    if link.target.is_symlink():
        text = os.readlink(link.target)
        if text == str(link.source):
            return "ok"
        return "stale" if _ours(text, root) else "foreign"
    if link.target.exists():
        return "foreign"
    return "missing"


def _stale_extras(root: Path, home: Path, wanted: set[Path]) -> list[Path]:
    """Links in the plugin directory that point into the clone at a file
    that no longer exists there."""
    plugin_dir = home / PLUGIN_TARGET
    if not plugin_dir.is_dir():
        return []
    extras = []
    for path in plugin_dir.rglob("*"):
        if path in wanted or not path.is_symlink():
            continue
        if _ours(os.readlink(path), root):
            extras.append(path)
    return extras


def check(root: Path, home: Path) -> Report:
    report = Report()
    specs = links(root, home)
    for link in specs:
        if not (link.source.exists() or link.source.is_symlink()):
            report.problems.append(f"{link.source}: source is missing from the clone")
            continue
        state = _state(link, root)
        if state == "missing":
            report.problems.append(f"{link.target}: missing; run bin/setup-global")
        elif state == "stale":
            report.problems.append(f"{link.target}: points at an old path; run bin/setup-global")
        elif state == "foreign":
            report.problems.append(f"{link.target}: exists but is not a field-kit link; move it aside by hand")
    for extra in _stale_extras(root, home, {link.target for link in specs}):
        report.problems.append(f"{extra}: stale link; run bin/setup-global")
    return report


def install(root: Path, home: Path) -> Report:
    report = Report()
    specs = links(root, home)
    missing_sources = [l for l in specs if not (l.source.exists() or l.source.is_symlink())]
    for link in missing_sources:
        report.problems.append(f"{link.source}: source is missing from the clone; nothing installed")
    if missing_sources:
        return report
    for link in specs:
        state = _state(link, root)
        if state == "ok":
            continue
        if state == "foreign":
            report.problems.append(f"{link.target}: exists but is not a field-kit link; left alone")
            continue
        link.target.parent.mkdir(parents=True, exist_ok=True)
        if state == "stale":
            link.target.unlink()
        link.target.symlink_to(link.source)
        report.actions.append(f"linked {link.target} -> {link.source}")
    for extra in _stale_extras(root, home, {link.target for link in specs}):
        extra.unlink()
        report.actions.append(f"removed stale {extra}")
    return report


def codex_idle_days(home: Path) -> int | None:
    """Whole days since the newest Codex session file, or None without any."""
    sessions = home / ".codex" / "sessions"
    newest = None
    if sessions.is_dir():
        for path in sessions.rglob("*"):
            if path.is_file():
                mtime = path.stat().st_mtime
                newest = mtime if newest is None else max(newest, mtime)
    if newest is None:
        return None
    return int((time.time() - newest) // 86400)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report without changing anything")
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--root", type=Path, help="clone to link to (default: the main clone)")
    args = parser.parse_args(argv)
    root = args.root or clone_root(Path(__file__).resolve().parents[4])
    report = check(root, args.home) if args.check else install(root, args.home)
    for action in report.actions:
        print(f"setup-global: {action}")
    for problem in report.problems:
        print(f"setup-global: {problem}", file=sys.stderr)
    if not report.problems and not report.actions:
        print("setup-global: all global links in place")
    return 1 if report.problems else 0


if __name__ == "__main__":
    sys.exit(main())
