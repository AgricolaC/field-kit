#!/usr/bin/env python3
"""The one horizon: every dated obligation in the vault, from one collector.

horizon.py (14-day radar), life_hq.py (cockpit and Atlas block) and lint.py all
read deadlines and milestones through `collect`/`HorizonCollector`; none keeps a
private status list or date parser. The Atlas renders `.understory/horizon.json`
instead of re-implementing these rules.

Rules, in one place:
- Status vocabulary is STATUSES. Only `active` (or no status) is open. A legacy
  value (`stable`, `done`, `concluded`) is non-active and flagged; so is any
  unknown value. A PURSUIT.md without a status is read as active and flagged.
- Dates are ISO `YYYY-MM-DD` (or a date object). Anything else is a problem,
  never a silent drop.
- A target-date whose `sitting-status` is aspirational/unbooked is not a
  deadline. Dated milestones on that pursuit stay real commitments.
- The same milestone (date plus normalised event) in two files is a problem.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterator, List, NamedTuple, Optional

from frontmatter import parse_note_header

STATUSES = ('active', 'queued', 'paused', 'completed', 'archived')
OPEN_STATUS = 'active'
LEGACY_STATUSES = frozenset({'stable', 'done', 'concluded'})
PURSUIT_FILENAME = 'PURSUIT.md'
DATE_FIELDS = ('target-date', 'target_date', 'deadline', 'due')
GENERIC_TITLES = {'pursuit', 'status', 'untitled'}
SCAN_DIRS = ('30_Academic Operations', '50_Personal', '60_Projects', '40_Journal')
IGNORED_DIRS = {'.understory', '.obsidian', '.trash', '.git', 'node_modules', '.superpowers'}
HEAD_BYTES = 64 * 1024
ISO_DATE = re.compile(r'\d{4}-\d{2}-\d{2}')

# Problem kinds, as reported in `problems` and by lint.
PROBLEM_KINDS = ('unknown-status', 'legacy-status', 'missing-status', 'non-iso-date',
                 'missing-date', 'malformed-milestone', 'duplicate-milestone')


class Note(NamedTuple):
    path: Path
    rel_path: str
    text: str
    frontmatter: Dict[str, Any]


def parse_iso_date(value: Any) -> Optional[dt.date]:
    """A real date: a date object, or exactly `YYYY-MM-DD`. Nothing fuzzier."""
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        text = value.strip().strip('"').strip("'")
        if ISO_DATE.fullmatch(text):
            try:
                return dt.date.fromisoformat(text)
            except ValueError:
                return None
    return None


def normalize_event(text: Any) -> str:
    """Case, punctuation and spacing do not make a different milestone."""
    return ' '.join(re.sub(r'[^\w]+', ' ', str(text).lower()).split())


def resolve_note_title(content: str, fm: Dict[str, Any], path: Path) -> str:
    """Frontmatter title, then first H1, then parent folder (PURSUIT.md), then stem."""
    raw = fm.get('title')
    if raw and isinstance(raw, str) and raw.strip().lower() not in GENERIC_TITLES:
        return raw.strip()
    match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    if match:
        h1 = re.sub(r'^\*+|\*+$|^_+|_+$', '', match.group(1).strip()).strip()
        if h1 and h1.lower() not in GENERIC_TITLES:
            return h1
    if path.name.lower() == PURSUIT_FILENAME.lower():
        parent = path.parent.name.strip()
        if parent and parent.lower() not in GENERIC_TITLES:
            return parent
    return path.stem.strip()


def iter_notes(vault: Path, scan_all: bool = False, full: bool = False) -> Iterator[Note]:
    """Markdown notes with frontmatter, read once.

    `full` reads whole files (life_hq scans bodies for tasks); otherwise a head is
    read, extended to the closing delimiter so long frontmatter is never cut.
    """
    vault = Path(vault)
    files: List[Path] = []
    has_dirs = any((vault / d).is_dir() for d in SCAN_DIRS)
    if not scan_all and has_dirs:
        for d in SCAN_DIRS:
            base = vault / d
            if base.is_dir():
                for root, dirs, names in os.walk(base):
                    dirs[:] = sorted(x for x in dirs if not x.startswith('.'))
                    files.extend(Path(root) / n for n in sorted(names) if n.endswith('.md') and not n.startswith('.'))
        files.extend(sorted(f for f in vault.glob('*.md') if f.is_file() and not f.name.startswith('.')))
    else:
        for root, dirs, names in os.walk(vault):
            dirs[:] = sorted(x for x in dirs if x not in IGNORED_DIRS and not x.startswith('.'))
            files.extend(Path(root) / n for n in sorted(names) if n.endswith('.md') and not n.startswith('.'))
    for path in files:
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as handle:
                text = handle.read() if full else handle.read(HEAD_BYTES)
                if not full and text.startswith('---') and not re.search(r'^(---|\.\.\.)\s*$', text[3:], re.MULTILINE):
                    text += handle.read()
        except OSError:
            continue
        fm = parse_note_header(text).frontmatter
        try:
            rel = path.relative_to(vault).as_posix()
        except ValueError:
            rel = path.name
        yield Note(path, rel, text, fm or {})


class HorizonCollector:
    """Accumulates deadline/milestone items and problems across notes."""

    def __init__(self, ref_date: dt.date):
        self.ref_date = ref_date
        self.items: List[Dict[str, Any]] = []
        self.problems: List[Dict[str, Any]] = []
        self._milestones: Dict[tuple, List[str]] = {}

    def _problem(self, kind: str, file: str, field: str, value: Any, message: str) -> None:
        self.problems.append({'kind': kind, 'file': file, 'field': field,
                              'value': '' if value is None else str(value), 'message': message})

    def _status(self, note: Note, is_pursuit: bool) -> tuple[str, bool]:
        """(effective status, open?) plus status problems."""
        raw = note.frontmatter.get('status')
        status = str(raw).strip().lower() if raw not in (None, '') else None
        if status is None:
            if is_pursuit:
                self._problem('missing-status', note.rel_path, 'status', None,
                              f'No status; read as active. Use one of: {", ".join(STATUSES)}.')
            return OPEN_STATUS, True
        if status in STATUSES:
            return status, status == OPEN_STATUS
        if status in LEGACY_STATUSES:
            self._problem('legacy-status', note.rel_path, 'status', raw,
                          f'Legacy status "{status}" is non-active. Use completed or archived (or active).')
        else:
            self._problem('unknown-status', note.rel_path, 'status', raw,
                          f'Unknown status "{raw}" is non-active. Use one of: {", ".join(STATUSES)}.')
        return status, False

    def add(self, note: Note) -> None:
        fm = note.frontmatter
        is_pursuit = note.path.name == PURSUIT_FILENAME
        raw_target = next((fm[k] for k in DATE_FIELDS if fm.get(k)), None)
        target_field = next((k for k in DATE_FIELDS if fm.get(k)), 'target-date')
        raw_milestones = fm.get('milestones')
        if not (is_pursuit or raw_target or raw_milestones):
            return
        status, is_open = self._status(note, is_pursuit)
        title = resolve_note_title(note.text, fm, note.path)
        subject = fm.get('course') or fm.get('pursuit-id') or fm.get('domain') or note.path.parent.name
        pursuit_id = str(fm.get('pursuit-id') or subject)
        hard = str(fm.get('sitting-status', '')).strip().lower() not in ('aspirational', 'unbooked')
        common = {'pursuit_id': pursuit_id, 'subject': subject, 'pursuit': title, 'file': note.rel_path,
                  'domain': fm.get('domain', 'general'), 'status': status}

        if raw_target:
            target = parse_iso_date(raw_target)
            if target is None:
                self._problem('non-iso-date', note.rel_path, target_field, raw_target,
                              f'{target_field} "{raw_target}" is not YYYY-MM-DD; it is not on the horizon.')
            elif is_open and hard:
                bench = fm.get('target-benchmark')
                shown = title
                if bench and isinstance(bench, str) and bench.strip().lower() not in GENERIC_TITLES:
                    shown = f'Target Benchmark: {bench.strip()}'
                self.items.append({**common, 'kind': 'deadline', 'title': shown, 'event': None,
                                   'date': target.isoformat(), 'days': (target - self.ref_date).days,
                                   'done': False, 'aspirational': False})

        if isinstance(raw_milestones, list):
            for index, entry in enumerate(raw_milestones):
                field = f'milestones[{index}].date'
                if not isinstance(entry, dict):
                    self._problem('malformed-milestone', note.rel_path, f'milestones[{index}]', entry,
                                  'Milestone is not a mapping with date and event.')
                    continue
                raw_date = entry.get('date') or entry.get('target')
                event = entry.get('event') or entry.get('title') or entry.get('name') or 'Milestone'
                if not raw_date:
                    self._problem('missing-date', note.rel_path, field, event, f'Milestone "{event}" has no date.')
                    continue
                when = parse_iso_date(raw_date)
                if when is None:
                    self._problem('non-iso-date', note.rel_path, field, raw_date,
                                  f'Milestone "{event}" date "{raw_date}" is not YYYY-MM-DD; it is not on the horizon.')
                    continue
                files = self._milestones.setdefault((when.isoformat(), normalize_event(event)), [])
                if note.rel_path not in files:
                    files.append(note.rel_path)
                if is_open:
                    done = bool(entry.get('done') or entry.get('status') in ('done', 'completed'))
                    self.items.append({**common, 'kind': 'milestone', 'title': str(event), 'event': str(event),
                                       'date': when.isoformat(), 'days': (when - self.ref_date).days,
                                       'done': done, 'aspirational': not hard})

    def result(self) -> Dict[str, Any]:
        problems = list(self.problems)
        for (date, event), files in sorted(self._milestones.items()):
            if len(files) > 1:
                problems.append({'kind': 'duplicate-milestone', 'file': files[0], 'field': 'milestones',
                                 'value': f'{date} {event}',
                                 'message': f'Milestone "{event}" on {date} appears in {len(files)} pursuits: '
                                            + ', '.join(files) + '. Keep it in one.'})
        items = sorted(self.items, key=lambda i: (i['date'], i['kind'], i['file'], i['title']))
        problems.sort(key=lambda p: (p['file'], p['kind'], p['field'], p['value']))
        return {'items': items, 'problems': problems}


def collect(vault: Path, ref_date: dt.date, scan_all: bool = False) -> Dict[str, Any]:
    """Every deadline and milestone item, plus every metadata problem."""
    collector = HorizonCollector(ref_date)
    scanned = 0
    for note in iter_notes(vault, scan_all=scan_all):
        scanned += 1
        collector.add(note)
    out = collector.result()
    out['scanned_files'] = scanned
    return out


def horizon_document(vault: Path, ref_date: dt.date, now: Optional[dt.datetime] = None) -> Dict[str, Any]:
    data = collect(vault, ref_date)
    items = [{'kind': i['kind'], 'pursuit_id': i['pursuit_id'], 'title': i['title'], 'date': i['date'],
              'days': i['days'], 'done': i['done'], 'file': i['file']} for i in data['items']]
    stamp = (now or dt.datetime.now()).replace(microsecond=0).isoformat()
    return {'generated_at': stamp, 'reference_date': ref_date.isoformat(), 'items': items, 'problems': data['problems']}


def write_horizon_json(vault: Path, ref_date: dt.date, now: Optional[dt.datetime] = None) -> str:
    """Write `.understory/horizon.json`; 'unchanged' when only generated_at differs."""
    document = horizon_document(vault, ref_date, now)
    path = Path(vault) / '.understory' / 'horizon.json'
    try:
        current = json.loads(path.read_text(encoding='utf-8'))
        if all(current.get(k) == document[k] for k in ('reference_date', 'items', 'problems')):
            return 'unchanged'
    except (OSError, ValueError):
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, prefix='.horizon.', suffix='.tmp', delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(json.dumps(document, ensure_ascii=False, indent=2) + '\n')
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return 'written'


def format_problems(problems: List[Dict[str, Any]]) -> List[str]:
    return [f"- ⚠️ `{p['file']}` {p['kind']}: {p['message']}" for p in problems]
