"""Mechanical prose checks for Markdown: the parts of craft:unslop a script can do.

Fails on:   em or en dashes, curly quotes, emoji in headings.
Warns on:   words and phrases unslop lists as AI tells.
Skips:      fenced code blocks and inline code.

Default scope is the lines added on this branch since it left main, so older
files are judged only when someone edits them. Name paths to check whole files.

Usage: check-prose [--base REF] [--warn-only] [PATH ...]
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

DASH = re.compile("[–—]")
CURLY = re.compile("[‘’“”]")
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️]")
INLINE_CODE = re.compile(r"`[^`]*`")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
TELLS = (
    "additionally", "crucial", "delve", "enduring", "fostering", "garner", "interplay", "intricate",
    "pivotal", "showcase", "tapestry", "testament", "underscore", "vibrant", "utilize", "leverage",
    "facilitate", "seamless", "robust", "groundbreaking", "in order to", "it is important to note",
    "due to the fact that", "i hope this helps", "great question",
)
TELL = re.compile(r"\b(" + "|".join(re.escape(t) for t in TELLS) + r")\b", re.IGNORECASE)


@dataclass
class Finding:
    path: str
    line: int
    level: str  # "error" or "warn"
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.level}: {self.message}"


def check_text(path: str, text: str, only_lines: set[int] | None = None) -> list[Finding]:
    findings = []
    fence = ""  # the open fence: a run of ` or ~; closed by the same character, at least as long
    for number, line in enumerate(text.splitlines(), start=1):
        m = FENCE.match(line)
        if m:
            run = m.group(1)
            if not fence:
                fence = run
            elif run[0] == fence[0] and len(run) >= len(fence) and not line.strip()[len(run):]:
                fence = ""
            continue
        if fence or (only_lines is not None and number not in only_lines):
            continue
        prose = INLINE_CODE.sub("", line)
        if DASH.search(prose):
            findings.append(Finding(path, number, "error", "em or en dash; use a period, comma or 'to'"))
        if CURLY.search(prose):
            findings.append(Finding(path, number, "error", "curly quote; use a straight quote"))
        if prose.lstrip().startswith("#") and EMOJI.search(prose):
            findings.append(Finding(path, number, "error", "emoji in a heading"))
        for match in TELL.finditer(prose):
            findings.append(Finding(path, number, "warn", f"'{match.group(0)}' is an AI tell; see craft:unslop"))
    return findings


def _resolve_merge_base(base: str, root: Path) -> str | None:
    for ref in (base, f"origin/{base}", "HEAD~1"):
        res = subprocess.run(
            ["git", "-C", str(root), "merge-base", ref, "HEAD"],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    return None


def added_lines(base: str, root: Path) -> dict[str, set[int]]:
    """Markdown files changed since the merge base with `base`, and the line
    numbers each one added, including uncommitted edits and untracked files."""
    merge_base = _resolve_merge_base(base, root)
    lines: dict[str, set[int]] = {}
    if merge_base is not None:
        diff = subprocess.run(["git", "-C", str(root), "diff", "-U0", "--no-color", merge_base, "--", "*.md"],
                              capture_output=True, text=True, check=True).stdout
        current = None
        for row in diff.splitlines():
            if row.startswith("+++ "):
                current = None if row == "+++ /dev/null" else row[6:]
            elif row.startswith("@@") and current:
                m = re.search(r"\+(\d+)(?:,(\d+))?", row)
                start, count = int(m.group(1)), int(m.group(2) or 1)
                lines.setdefault(current, set()).update(range(start, start + count))
    untracked = subprocess.run(["git", "-C", str(root), "ls-files", "--others", "--exclude-standard", "--", "*.md"],
                               capture_output=True, text=True, check=True).stdout.split()
    for rel in untracked:
        count = len((root / rel).read_text(errors="replace").splitlines())
        lines[rel] = set(range(1, count + 1))
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--base", default="main", help="compare against this ref (default: main)")
    parser.add_argument("--warn-only", action="store_true", help="exit 0 even with errors")
    args = parser.parse_args(argv)
    root = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                               text=True).stdout.strip() or ".")

    findings: list[Finding] = []
    if args.paths:
        for path in args.paths:
            files = sorted(path.rglob("*.md")) if path.is_dir() else [path]
            for f in files:
                findings += check_text(str(f), f.read_text(errors="replace"))
    else:
        for rel, numbers in sorted(added_lines(args.base, root).items()):
            f = root / rel
            if f.exists():
                findings += check_text(rel, f.read_text(errors="replace"), numbers)

    for finding in findings:
        print(finding)
    errors = sum(f.level == "error" for f in findings)
    warns = len(findings) - errors
    print(f"check-prose: {errors} error(s), {warns} warning(s)")
    return 1 if errors and not args.warn_only else 0


if __name__ == "__main__":
    sys.exit(main())
