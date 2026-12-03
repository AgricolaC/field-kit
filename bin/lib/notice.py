#!/usr/bin/env python3
"""Keeps NOTICE, the upstream license ledger and provenance lines in step.

check-notice fails when:
  (a) a ledger upstream has no NOTICE section;
  (b) a file under plugins/ carries a `Grafted from`, `Vendored from` or `Adapted from`
      line whose upstream has no NOTICE section;
  (c) a ledger section is marked `status: BLOCKED`.
With --ledger-only it validates the ledger fields and reads nothing else.

NOTICE upstreams are the unindented names that follow a blank line and are followed by
an indented block (`Copyright`, `Source`). Ledger sections are `## <upstream>` headings
with `key: value` fields; a `- ` bullet before a key is optional, and lines after a key
continue its value.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LEDGER = ROOT / "docs" / "research" / "2026-11-19-upstream-licenses.md"
REQUIRED_FIELDS = ("repo", "license", "read_at", "copyright", "requires", "files", "source")
SPDX_RE = re.compile(r"^[A-Za-z0-9.+()-]+(?: (?:AND|OR|WITH) [A-Za-z0-9.+()-]+)*$")
HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
FIELD_RE = re.compile(r"^(?:[-*]\s+)?([a-z_]+):\s*(.*)$")
BULLET_RE = re.compile(r"^[-*]\s+")
PROVENANCE_RE = re.compile(r"\b(?:Grafted|Vendored|Adapted|grafted) from\b(.*)$")
OWNER_REPO_RE = re.compile(r"^\s*`([\w.-]+/[\w.-]+)`")
UPSTREAM_END_RE = re.compile(r"\s*(?:`|\(|,|;|:|\.(?:\s|$)|\s+v\d|\s+—|\s+-\s|$)")


def ledger_sections(text):
    """Return (upstream, heading line, fields) for each `## ` section, in file order."""
    sections = []
    fields = None
    key = None
    for number, raw in enumerate(text.splitlines(), 1):
        heading = HEADING_RE.match(raw)
        if heading:
            fields, key = {}, None
            sections.append((heading.group(1), number, fields))
            continue
        line = raw.strip()
        if fields is None or not line:
            continue
        field = FIELD_RE.match(line)
        if field:
            key = field.group(1)
            fields[key] = field.group(2).strip()
        elif key:
            fields[key] = f"{fields[key]}\n{BULLET_RE.sub('', line)}".strip()
    return sections


def parse_ledger(text):
    """Map each upstream to its fields. Raises ValueError on a duplicate section."""
    sections = {}
    for name, _, fields in ledger_sections(text):
        if name in sections:
            raise ValueError(f"duplicate ledger section {name!r}")
        sections[name] = fields
    return sections


def notice_upstreams(text):
    lines = text.splitlines()
    names = set()
    for i in range(1, len(lines) - 1):
        line = lines[i]
        if not line.strip() or line[0].isspace() or line.startswith("="):
            continue
        if lines[i - 1].strip() or not lines[i + 1].startswith("  "):
            continue
        names.add(line.strip())
    return names


def _upstream(rest):
    quoted = OWNER_REPO_RE.match(rest)
    if quoted and not quoted.group(1).startswith("plugins/"):
        return quoted.group(1)
    end = UPSTREAM_END_RE.search(rest)
    return rest[: end.start()].strip()


def provenance_lines(root):
    """Return (path relative to root, line, upstream) for each provenance line under plugins/, guards/, and bin/."""
    found = []
    for subdir in ("plugins", "guards", "bin"):
        base = root / subdir
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(root)
            if "target" in rel.parts or "__pycache__" in rel.parts:
                continue
            if subdir == "bin" and len(rel.parts) > 2:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            lines = text.splitlines()
            for number, line in enumerate(lines, 1):
                match = PROVENANCE_RE.search(line)
                if match:
                    rest = match.group(1)
                    if not rest.strip() and number < len(lines):
                        rest = lines[number]  # the name wrapped onto the next line
                    found.append((rel, number, _upstream(rest)))
    return found


def _ledger_problems(fields):
    problems = [f"missing or empty field '{key}'" for key in REQUIRED_FIELDS if not fields.get(key)]
    license_id = fields.get("license", "")
    if license_id and not SPDX_RE.match(license_id):
        problems.append(f"license {license_id!r} is not an SPDX identifier or expression")
    return problems


def _blocked(fields):
    return re.match(r"BLOCKED\b", fields.get("status", "")) is not None


def _display(path, root):
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def check(root, ledger, ledger_only=False):
    """Return one message per failure, each naming file:line. An empty list passes."""
    failures = []
    shown = _display(ledger, root)
    sections = []
    if not ledger.is_file():
        failures.append(f"{shown}: ledger not found")
    else:
        sections = ledger_sections(ledger.read_text(encoding="utf-8"))
        if not sections:
            failures.append(f"{shown}: ledger has no upstream sections (## <upstream>)")
        seen = set()
        for name, line, fields in sections:
            if name in seen:
                failures.append(f"{shown}:{line}: duplicate ledger section {name!r}")
            seen.add(name)
            for problem in _ledger_problems(fields):
                failures.append(f"{shown}:{line}: {name}: {problem}")
    if ledger_only:
        return failures

    notice = root / "NOTICE"
    if notice.is_file():
        upstreams = notice_upstreams(notice.read_text(encoding="utf-8"))
    else:
        failures.append(f"{_display(notice, root)}: NOTICE not found")
        upstreams = set()

    for name, line, fields in sections:
        if name not in upstreams:
            failures.append(f"{shown}:{line}: {name}: no NOTICE section")
        if _blocked(fields):
            failures.append(f"{shown}:{line}: {name}: {fields['status']}")

    for path, line, upstream in provenance_lines(root):
        if not upstream:
            failures.append(f"{path}:{line}: provenance line names no upstream")
        elif upstream not in upstreams:
            failures.append(f"{path}:{line}: upstream {upstream!r} has no NOTICE section")
    return failures


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="check-notice",
        description="Keep NOTICE, the upstream license ledger and provenance lines in step.",
    )
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER, help="license ledger to check")
    parser.add_argument("--ledger-only", action="store_true", help="validate the ledger fields only")
    args = parser.parse_args(argv)

    failures = check(ROOT, args.ledger, ledger_only=args.ledger_only)
    for failure in failures:
        print(f"check-notice: {failure}", file=sys.stderr)
    if failures:
        return 1
    if args.ledger_only:
        print("check-notice: ledger fields valid")
    else:
        print("check-notice: ledger, NOTICE and provenance lines agree")
    return 0
