"""Link field-kit's global rules and Antigravity plugin into a user's home.

Every installed file is a symlink back into the clone, so each file has one
copy and nothing can drift. The installer never replaces a file it did not
make: a regular file, or a symlink that points outside the clone, is reported
and left alone for a human to resolve.

Installed:
  ~/.claude/CLAUDE.md                      -> rules/global.md
  ~/.gemini/config/plugins/field-kit/<f>   -> harness/antigravity/<f>, per file
  <T3 Antigravity home>/config/plugins/field-kit/<f>, the same files

T3 Code runs Antigravity with its own home under
~/.t3/userdata/providers/antigravity/<hash>/, which links only skills back to
~/.gemini/config. Without its own plugin links, sessions started from T3 run
with no global rules and no guards.

The Antigravity plugin directory is a real directory holding file links, so
plugin discovery never has to follow a directory symlink.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

CODEX_IDLE_DAYS = 30
PLUGIN_SOURCE = Path("harness") / "antigravity"
PLUGIN_TARGET = Path(".gemini") / "config" / "plugins" / "field-kit"
AGY_SKILLS_DIR = Path(".gemini") / "config" / "skills"
STALE_AGY_PLUGINS_JSON = Path(".gemini") / "config" / "field-kit-plugins.json"
T3_ANTIGRAVITY_HOMES = Path(".t3") / "userdata" / "providers" / "antigravity"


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


def plugin_dirs(home: Path) -> list[Path]:
    """Every Antigravity home's field-kit plugin directory: the standard one,
    plus one per T3 Code Antigravity home that already exists."""
    dirs = [home / PLUGIN_TARGET]
    t3 = home / T3_ANTIGRAVITY_HOMES
    if t3.is_dir():
        for agy_home in sorted(t3.iterdir()):
            if agy_home.is_dir() and (agy_home / "config").is_dir():
                dirs.append(agy_home / "config" / "plugins" / "field-kit")
    return dirs


def _antigravity_skill_links(root: Path, home: Path) -> list[Link]:
    """Non-deferred skills from all non-shelf plugins linked into ~/.gemini/config/skills.

    Independent of Claude Code's ~/.claude/settings.json so disabling a plugin
    in Claude Code never prunes skills from Antigravity (ADR-0040 Q6).
    """
    manifest = root / ".claude-plugin" / "marketplace.json"
    if not manifest.is_file():
        return []
    lib_dir = str(Path(__file__).resolve().parent)
    if lib_dir not in sys.path:
        sys.path.insert(0, lib_dir)
    import marketplace

    mp = marketplace.Marketplace.discover(root=root, home=home)
    skills_target = home / AGY_SKILLS_DIR
    specs: list[Link] = []
    seen_names: set[str] = set()
    for plugin in mp.plugins():
        if plugin.name == "shelf":
            continue
        for skill in plugin.skills:
            if skill.deferred or skill.name in seen_names:
                continue
            seen_names.add(skill.name)
            specs.append(Link(skills_target / skill.name, skill.path.parent))
    return specs


def _fk_guard_problem(root: Path) -> str | None:
    """Warn if guards/fk-guard exists in the clone but bin/fk-guard is missing or stale."""
    cargo_toml = root / "guards" / "fk-guard" / "Cargo.toml"
    if not cargo_toml.is_file():
        return None
    binary = root / "bin" / "fk-guard"
    if not binary.is_file() or not os.access(binary, os.X_OK):
        return f"{binary}: missing compiled fk-guard binary; run bin/build-fk-guard"
    bin_mtime = binary.stat().st_mtime
    sources = [cargo_toml]
    cargo_lock = root / "guards" / "fk-guard" / "Cargo.lock"
    if cargo_lock.is_file():
        sources.append(cargo_lock)
    src_dir = root / "guards" / "fk-guard" / "src"
    if src_dir.is_dir():
        sources.extend(src_dir.rglob("*.rs"))
    newest = max(p.stat().st_mtime for p in sources)
    if newest > bin_mtime:
        return f"{binary}: older than guards/fk-guard/src; run bin/build-fk-guard"
    return None


def links(root: Path, home: Path) -> list[Link]:
    specs = [Link(home / ".claude" / "CLAUDE.md", root / "rules" / "global.md")]
    fk_run = root / "bin" / "fk-run"
    if fk_run.is_file():
        specs.append(Link(home / ".local" / "bin" / "fk-run", fk_run))
    source_dir = root / PLUGIN_SOURCE
    if source_dir.is_dir():
        files = [p for p in sorted(source_dir.rglob("*")) if p.is_symlink() or not p.is_dir()]
        for plugin_dir in plugin_dirs(home):
            specs.extend(Link(plugin_dir / p.relative_to(source_dir), p) for p in files)
    specs.extend(_antigravity_skill_links(root, home))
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
    """Links in plugin or Antigravity skills directories that point into the
    clone at a file/skill that no longer exists or is no longer active."""
    extras = []
    for plugin_dir in plugin_dirs(home):
        if not plugin_dir.is_dir():
            continue
        for path in plugin_dir.rglob("*"):
            if path in wanted or not path.is_symlink():
                continue
            if _ours(os.readlink(path), root):
                extras.append(path)
    skills_dir = home / AGY_SKILLS_DIR
    if skills_dir.is_dir():
        for path in sorted(skills_dir.iterdir()):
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
    stale_json = home / STALE_AGY_PLUGINS_JSON
    if stale_json.is_file():
        report.problems.append(f"{stale_json}: retired legacy config; run bin/setup-global to remove")
    guard_problem = _fk_guard_problem(root)
    if guard_problem:
        report.problems.append(guard_problem)
    return report


GUARD_PLUGIN = "core@field-kit"


def claude_guard_plugin(home: Path) -> list[str]:
    """The sub-agent gate reaches Claude Code only through the core plugin.
    Repo files can be perfect while the plugin is not installed, which is
    how the gate once went missing without any check noticing."""
    settings = home / ".claude" / "settings.json"
    try:
        enabled = json.loads(settings.read_text()).get("enabledPlugins", {})
    except (OSError, ValueError, AttributeError):
        enabled = {}
    if enabled.get(GUARD_PLUGIN) is not True:
        return [f"{GUARD_PLUGIN} is not enabled in {settings}, so Claude Code runs no sub-agent gate; "
                f"run: claude plugin marketplace add <clone> && claude plugin install {GUARD_PLUGIN}"]
    return []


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
    stale_json = home / STALE_AGY_PLUGINS_JSON
    if stale_json.is_file():
        stale_json.unlink()
        report.actions.append(f"removed retired {stale_json}")
    guard_problem = _fk_guard_problem(root)
    if guard_problem:
        report.problems.append(guard_problem)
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
