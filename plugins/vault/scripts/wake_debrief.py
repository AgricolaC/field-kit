"""Deterministic wake prefill and explicit, operator-governed memory writes."""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import yaml

from day_evidence import band_sleep, compile_evidence, done_twice, note_data, off_pc_spans, operator_sleep, union_seconds
import pulse_store as store

# (frontmatter path, prefill key). Elapsed study telemetry lives in `gear-5:`
# (as in 40_Journal/2026-11-10.md); it is never duplicated at the top level.
PREFILL_SLOTS = (
    (('biometrics', 'wake-time'), 'wake-time'),
    (('biometrics', 'sleep-time'), 'sleep-time'),
    (('biometrics', 'sleep-duration-hours'), 'sleep-duration-hours'),
    (('habits', 'deep-focus'), 'deep-focus'),
    (('habits', 'sleep-anchor'), 'sleep-anchor'),
    (('gear-5', 'study-minutes'), 'study-minutes'),
    (('gear-5', 'fsrs-cards'), 'fsrs-cards'),
    (('gear-5', 'cannabis-doses'), 'cannabis-doses'),
    (('habits', 'oral-hygiene'), 'oral-hygiene'),
    (('habits', 'supplements'), 'supplements'),
    (('habits', 'skin-care'), 'skin-care'),
    (('gear-5', 'water-ml'), 'water-ml'),
    (('gear-5', 'brushings'), 'brushings'),
    (('gear-5', 'pushup-sets'), 'pushup-sets'),
    (('gear-5', 'squat-sets'), 'squat-sets'),
)
WATER_ML_PER_TAP = 500
_ENTRY = re.compile(r'^(?P<lead> *)(?P<key>[^\s:#][^:#\r\n]*?):(?P<gap>[ \t]*)'
                    r'(?P<val>"(?:[^"\\\r\n]|\\.)*"|\'[^\'\r\n]*\'|[^#\s][^#\r\n]*?)?'
                    r'(?P<tail>[ \t]*(?:#[^\r\n]*)?)(?P<nl>\r?\n?)$')
_NULLS = {'null', '~'}
# The stale phrase in a comment that says "not filled yet". Only the phrase is
# removed; trailing context such as "(23:46 CET çalışma bloğu)" is kept.
_PLACEHOLDER = re.compile(r'^#\s*(?:(?:henüz|henuz)\s+\w+|not yet(?:\s+\w+)?|yet to\s+\w+|tbd|todo|unknown|pending|bilinmiyor|belirsiz|girilmedi|doldurulmadı)(?=[\s:;,.\-]|$)[\s:;,.\-]*', re.IGNORECASE)


def prefill(vault, day, deep_threshold_minutes=180):
    dt.date.fromisoformat(day)
    evidence = compile_evidence(vault,day,day)
    data = store.snapshot(vault)
    # Wake and sleep come from Awake/Sleep taps or band night_sleep fallback; a Mac
    # sleep, wake or idle gap is never the operator's bedtime or wake time.
    # Taps own clock boundaries when present; band measured sleep duration wins
    # over tap-to-tap time-in-bed when available.
    night = operator_sleep(data['point_events'], day)
    band = band_sleep(vault, day, tap_wake=night['wake'])
    wake = night['wake'] if night['wake'] is not None else (band['wake'] if band else None)
    sleep = night['sleep'] if night['sleep'] is not None else (band['sleep'] if band else None)
    sleep_hours = band['sleep_hours'] if (band and band['sleep_hours'] is not None) else night['sleep_hours']
    points = [p for p in data['point_events'] if p['waking_day'] == day]
    joints = sum(p['event_kind'] == 'joint' for p in points)
    taps = lambda kind: [p['event_ts'] for p in points if p['event_kind'] == kind]
    deep = union_seconds([(s['start'],s['end']) for s in off_pc_spans(points)])/60
    fm,_ = note_data(Path(vault)/f'40_Journal/{day}.md')
    confirmed = fm.get('actuals') or {}
    if fm.get('actuals-confirmed') is True and isinstance(confirmed.get('deep'),(int,float)):
        deep = max(deep,float(confirmed['deep']))
    retrieval = evidence['retrieval']['effective_minutes']
    # A missing signal does not turn into an invented zero or false habit.
    observed_deep = deep > 0 or fm.get('actuals-confirmed') is True
    study = round(deep+(retrieval or 0),1) if observed_deep or retrieval is not None else None
    target = None
    for path in sorted(Path(vault).glob('**/PURSUIT.md')):
        if any(part.startswith('.') for part in path.relative_to(vault).parts):
            continue
        pursuit,_ = note_data(path)
        if pursuit.get('domain') == 'domain/biogenic/health':
            # The current walkback step, not the end-state benchmark, is today's target.
            target = pursuit.get('wake-step-target') or pursuit.get('wake-target')
            if not target:
                match = re.search(r'(\d\d:\d\d)\s+wake anchor',str(pursuit.get('target-benchmark','')),re.I)
                target = match[1] if match else None
            break
    sleep_anchor = None
    if wake is not None and target:
        clock = dt.time.fromisoformat(str(target))
        local = dt.datetime.fromtimestamp(wake)
        minutes = local.hour*60+local.minute
        delta = abs(minutes-(clock.hour*60+clock.minute))
        sleep_anchor = min(delta,1440-delta)<=30
    return {'wake-time':dt.datetime.fromtimestamp(wake).strftime('%H:%M') if wake is not None else None,
            'sleep-time':dt.datetime.fromtimestamp(sleep).strftime('%H:%M') if sleep is not None else None,
            'sleep-duration-hours':sleep_hours,
            # No tap is not proof of zero joints: only a tapped count is written.
            'cannabis-doses':joints or None,
            # Care flags are written only as true: two Brush or Skin care taps
            # >= 4 h apart, one Supplements tap. Fewer taps leave the flag for the debrief.
            'oral-hygiene':True if done_twice(taps('brush')) else None,
            'supplements':True if taps('supplements') else None,
            'skin-care':True if done_twice(taps('skin_care')) else None,
            'water-ml':len(taps('water'))*WATER_ML_PER_TAP or None,
            'brushings':len(taps('brush')) or None,
            'pushup-sets':len(taps('pushup_set')) or None,
            'squat-sets':len(taps('squat_set')) or None,
            'study-minutes':study, 'fsrs-cards':evidence['retrieval']['reviews'] if retrieval is not None else None,
            'deep-focus':deep>=deep_threshold_minutes if observed_deep else None,
            'sleep-anchor':sleep_anchor}


def _render(value):
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, (int, float)):
        number = float(value)
        return str(int(number)) if number.is_integer() else repr(round(number, 1))
    return json.dumps(str(value), ensure_ascii=False)


def _is_content(line):
    stripped = line.strip()
    return bool(stripped) and not stripped.startswith('#')


def _indent(line):
    return len(line) - len(line.lstrip(' '))


def _block_end(lines, parent):
    """Index after the last content line owned by the mapping at `parent`."""
    owner, last = _indent(lines[parent]), parent
    for index in range(parent + 1, len(lines)):
        if _is_content(lines[index]):
            if _indent(lines[index]) <= owner:
                break
            last = index
    return last + 1


def _find(lines, low, high, indent, key):
    for index in range(low, high):
        match = _ENTRY.match(lines[index]) if _is_content(lines[index]) else None
        if match and len(match['lead']) == indent and match['key'].strip() == key:
            return index, match
    return None, None


def _fill(lines, slot, rendered, newline, dropped=None):
    """Fill one empty scalar slot in place. True only when a line changed.

    A leading placeholder phrase in the trailing comment (`# Henüz uyunmadı ...`)
    is stripped (the original comment is reported in `dropped`); any context after
    it, and every other comment, is kept.
    """
    parent, child = slot
    index, match = _find(lines, 0, len(lines), 0, parent)
    if index is None:
        content = [i for i, line in enumerate(lines) if _is_content(line)]
        at = content[-1] + 1 if content else 0
        lines[at:at] = [f'{parent}:{newline}', f'  {child}: {rendered}{newline}']
        return True
    value = (match['val'] or '').strip()
    if value == '{}':
        lines[index] = f"{parent}:{' ' if match['tail'].startswith('#') else ''}{match['tail']}{match['nl'] or newline}"
    elif value:
        return False  # inline scalar/flow value: never reinterpret authored text
    end = _block_end(lines, index)
    inner = next((_indent(line) for line in lines[index + 1:end] if _is_content(line)), 2)
    at, entry = _find(lines, index + 1, end, inner, child)
    if at is None:
        lines[end:end] = [f"{' ' * inner}{child}: {rendered}{newline}"]
        return True
    current = (entry['val'] or '').strip()
    if current and current.lower() not in _NULLS:
        return False  # confirmed value; never overwritten
    if not current and any(_is_content(line) and _indent(line) > inner for line in lines[at + 1:at + 2]):
        return False  # a nested mapping, not an empty scalar
    gap = entry['gap'] or ' '
    tail = entry['tail']
    stale = _PLACEHOLDER.match(tail.strip()) if tail.strip() else None
    if stale:
        if dropped is not None:
            dropped.append(tail.strip())
        rest = tail.strip()[stale.end():].strip()
        tail = '# ' + rest if rest else ''
    tail = ' ' + tail if tail.startswith('#') else tail
    lines[at] = f"{entry['lead']}{entry['key']}:{gap}{rendered}{tail}{entry['nl']}"
    return True


def _leaves(value, prefix=()):
    if isinstance(value, dict) and value:
        for key, item in value.items():
            yield from _leaves(item, prefix + (key,))
    else:
        yield prefix, value


def _verify(before, after, written, dropped=()):
    """Only the written slots may differ; every authored comment must survive."""
    old, new = dict(_leaves(yaml.safe_load(before) or {})), dict(_leaves(yaml.safe_load(after) or {}))
    for path, value in old.items():
        exempt = value in (None, {}) and any(w[:len(path)] == path and len(w) > len(path) for w in written)
        if not exempt and new.get(path) != value and not (path in written and value is None):
            raise ValueError(f'Surgical prefill would alter {".".join(map(str, path))}')
    for path in new:
        if path not in old and path not in written:
            raise ValueError(f'Surgical prefill would add {".".join(map(str, path))}')
    comment = re.compile(r'(?:^|[ \t])(#[^\r\n]*)$', re.M)
    missing = [c for c in comment.findall(before) if c not in comment.findall(after) and c not in dropped]
    if missing:
        raise ValueError('Surgical prefill would drop frontmatter comments')


def apply_prefill(text, values):
    """Return `text` with only empty/null prefill slots filled, line-preserving."""
    opening = re.match(r'---[ \t]*\r?\n', text)
    closing = re.search(r'^---[ \t]*\r?$', text[opening.end():], re.M) if opening else None
    if not opening or not closing:
        raise ValueError('Daily note has no frontmatter to prefill')
    head, tail = text[:opening.end()], text[opening.end() + closing.start():]
    block = text[opening.end():opening.end() + closing.start()]
    newline = '\r\n' if '\r\n' in block else '\n'
    lines = block.splitlines(keepends=True)
    written, dropped = [], []
    for slot, key in PREFILL_SLOTS:
        if values.get(key) is None:
            continue  # unobserved stays unknown; never guessed or reset
        if slot[1] in ('study-minutes', 'fsrs-cards') and any(
                _is_content(line) and _indent(line) == 0 and line.startswith(slot[1] + ':') for line in lines):
            continue  # legacy top-level field: do not create a second copy
        if _fill(lines, slot, _render(values[key]), newline, dropped):
            written.append(slot)
    result = head + ''.join(lines) + tail
    if written:
        _verify(block, ''.join(lines), set(written), dropped)
    return result


# The scaffold template's invented values (day_boundary.scaffold_today defaults).
_DEFAULT_FRONTMATTER = {('biometrics', 'wake-time'): {'"08:30"'}, ('vitality-pulse', 'physical'): {'4.0'}, ('vitality-pulse', 'mental'): {'3.0'}}
_DEFAULT_BODY = (
    (re.compile(r'(\*\*Waking Time\*\*: )08:30'), r'\1—'),
    (re.compile(r'(\*\*Vitality Rating\*\*: )4\.0/5 physical, 3\.0/5 mental\.'), r'\1— physical, — mental.'),
    (re.compile(r'(\*\*Nutrition Plan\*\*: )Clean whole-food breakfast planned\.'), r'\1—'),
    (re.compile(r'(\*\*Transit & Whereabouts \(Next 2h\)\*\*: )Home desk focus block\.'), r'\1—'),
    (re.compile(r'(\*\*Mid-Day Focus Target\*\*: )Morning core focus sprint\.'), r'\1—'),
    (re.compile(r'(- \[ \] )Morning core focus sprint\.'), r'\1'),
)


def null_scaffold_defaults(text):
    """Blank a freshly scaffolded note's invented defaults, frontmatter and body.

    The template writes `wake-time: "08:30"`, `vitality-pulse: 4.0 / 3.0`, `false`
    for every habit and sprint, and matching body lines (`Waking Time: 08:30`,
    `Vitality Rating: 4.0/5 ...`, a made-up nutrition/transit/focus plan). None of
    those is an observation, and the wake prefill never overwrites non-null values,
    so they would otherwise stay forever. Only the exact template defaults are
    touched; a real value is never changed. Call it on a note the voice path just
    created.
    """
    opening = re.match(r'---[ \t]*\r?\n', text)
    closing = re.search(r'^---[ \t]*\r?$', text[opening.end():], re.M) if opening else None
    if not opening or not closing:
        return text
    head, tail = text[:opening.end()], text[opening.end() + closing.start():]
    lines = text[opening.end():opening.end() + closing.start()].splitlines(keepends=True)

    def null(parent, is_default):
        index, _ = _find(lines, 0, len(lines), 0, parent)
        if index is None:
            return
        for at in range(index + 1, _block_end(lines, index)):
            entry = _ENTRY.match(lines[at]) if _is_content(lines[at]) else None
            if not entry or not entry['lead'] or not entry['val'] or not is_default(entry['key'].strip(), entry['val'].strip()):
                continue
            tail_text = entry['tail']
            tail_text = ' ' + tail_text if tail_text.startswith('#') else tail_text
            lines[at] = f"{entry['lead']}{entry['key']}:{entry['gap'] or ' '}null{tail_text}{entry['nl']}"
    for parent in ('biometrics', 'vitality-pulse'):
        null(parent, lambda key, value, parent=parent: value in _DEFAULT_FRONTMATTER.get((parent, key), ()))
    for parent in ('habits', 'pursuit-sprints'):
        null(parent, lambda key, value: value.lower() == 'false')
    for pattern, replacement in _DEFAULT_BODY:
        tail = pattern.sub(replacement, tail)
    return head + ''.join(lines) + tail


def write_prefill(vault, day):
    path = Path(vault)/f'40_Journal/{dt.date.fromisoformat(day).isoformat()}.md'
    if not path.is_file():
        raise ValueError('Scaffold an active daily note explicitly before prefill')
    fm,_ = note_data(path)
    if fm.get('status') == 'frozen':
        raise ValueError('Frozen daily notes are immutable; explicit correction required')
    values = prefill(vault,day)

    def transform(text):
        from frontmatter import parse_note_header
        if parse_note_header(text).frontmatter.get('status') == 'frozen':
            raise ValueError('Frozen daily notes are immutable; explicit correction required')
        return apply_prefill(text, values)
    store.update_note(vault, path, transform)
    return values


def rationalization(vault, pattern, counter_evidence, day):
    dt.date.fromisoformat(day)
    if not pattern.strip() or not counter_evidence.strip():
        raise ValueError('Pattern and concrete counter-evidence are required')
    with store.writer(vault) as db:
        row = db.execute('SELECT id FROM rationalization_ledger WHERE pattern=?',(pattern,)).fetchone()
        if row:
            db.execute('UPDATE rationalization_ledger SET last_seen_day=?,occurrences=occurrences+1,confirmed_by_operator=CASE WHEN counter_evidence=? THEN confirmed_by_operator ELSE 0 END,counter_evidence=? WHERE id=?',(day,counter_evidence,counter_evidence,row['id']))
            return row['id']
        return db.execute('INSERT INTO rationalization_ledger(pattern,counter_evidence,first_seen_day,last_seen_day) VALUES(?,?,?,?)',(pattern,counter_evidence,day,day)).lastrowid


def confirm_rationalization(vault, entry_id):
    """Call only after explicit operator confirmation; proposals are not facts."""
    with store.writer(vault) as db:
        if db.execute('UPDATE rationalization_ledger SET confirmed_by_operator=1 WHERE id=?',(entry_id,)).rowcount != 1:
            raise ValueError('Rationalization entry not found')


def question(vault, day, fact, missing_signal, timestamp):
    dt.date.fromisoformat(day)
    if not fact.strip() or not missing_signal.strip():
        raise ValueError('Volunteered fact and missing signal are required')
    with store.writer(vault) as db:
        return db.execute('INSERT INTO question_bank(waking_day,volunteered_fact,missing_signal,created_ts) VALUES(?,?,?,?)',(day,fact,missing_signal,timestamp)).lastrowid


def resolve_question(vault, entry_id):
    with store.writer(vault) as db:
        if db.execute('UPDATE question_bank SET resolved=1 WHERE id=?',(entry_id,)).rowcount != 1:
            raise ValueError('Question Bank entry not found')


def freeze_metric(vault, day, passes, duration_seconds, contradictions, timestamp):
    dt.date.fromisoformat(day)
    if passes < 1 or contradictions < 0 or (duration_seconds is not None and duration_seconds < 0):
        raise ValueError('Invalid debrief metrics')
    with store.writer(vault) as db:
        db.execute('INSERT INTO debrief_metrics VALUES(?,?,?,?,?) ON CONFLICT(waking_day) DO UPDATE SET passes_to_freeze=excluded.passes_to_freeze,duration_seconds=excluded.duration_seconds,contradictions_surfaced=excluded.contradictions_surfaced,frozen_ts=excluded.frozen_ts',
                   (day,passes,duration_seconds,contradictions,timestamp))


VOICE_SURFACES = ('wake', 'weekly', 'reentry', 'summon')
VOICE_SLUG = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')   # e.g. abi, future-berk, plain
VOICE_MIN_SESSIONS = 5   # uncalibrated default; free parameter (spec §8)


def _valid_slug(value):
    return isinstance(value, str) and bool(VOICE_SLUG.fullmatch(value))


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def voice_session(vault, day, surface, voice, peak_level, fun, flags, praise,
                  cast_offered, cast_rank, timestamp) -> int:
    dt.date.fromisoformat(day)
    if surface not in VOICE_SURFACES:
        raise ValueError(f'Unknown voice surface: {surface}')
    if not _valid_slug(voice):
        raise ValueError(f'Invalid voice slug: {voice!r}')
    if not _is_int(peak_level) or not (0 <= peak_level <= 3):
        raise ValueError(f'peak_level must be in 0..3, got {peak_level!r}')
    if voice == 'plain' and peak_level != 0:
        raise ValueError('plain sessions require peak_level == 0')
    if fun is not None and (not _is_int(fun) or not (1 <= fun <= 5)):
        raise ValueError(f'fun must be None or in 1..5, got {fun!r}')
    if not _is_int(flags) or flags < 0:
        raise ValueError(f'flags must be >= 0, got {flags!r}')
    if surface == 'summon':
        if cast_offered is not None or cast_rank is not None:
            raise ValueError('summon sessions require cast_offered and cast_rank to be None')
        cast_json = None
    elif voice == 'plain' and cast_offered is None and cast_rank is None:
        cast_json = None
    else:
        if cast_offered is None or cast_rank is None:
            raise ValueError(f'{surface} sessions require both cast_offered and cast_rank')
        if (not isinstance(cast_offered, (list, tuple)) or not (1 <= len(cast_offered) <= 3)
                or not all(_valid_slug(s) and s != 'plain' for s in cast_offered)
                or len(set(cast_offered)) != len(cast_offered)):
            raise ValueError('cast_offered must be 1 to 3 distinct voice slugs, never plain')
        if not _is_int(cast_rank) or not (0 <= cast_rank <= len(cast_offered)):
            raise ValueError(f'cast_rank must be in 0..{len(cast_offered)}, got {cast_rank!r}')
        if cast_rank == 0 and voice in cast_offered:
            raise ValueError('cast_rank 0 requires voice not in cast_offered')
        if 1 <= cast_rank <= len(cast_offered) and cast_offered[cast_rank - 1] != voice:
            raise ValueError(f'cast_rank {cast_rank} requires cast_offered[{cast_rank - 1}] == {voice!r}')
        cast_json = json.dumps(list(cast_offered))
    calibrated = _calibrated_voices(vault)
    if voice != 'plain' and voice not in calibrated:
        raise ValueError(f'Voice {voice!r} is not a calibrated persona in 90_Meta/Voices/')
    uncalibrated = [s for s in (cast_offered or []) if s not in calibrated]
    if uncalibrated:
        raise ValueError(f'cast_offered holds voices that are not calibrated: {uncalibrated}')
    praise_val = 1 if praise else 0
    with store.writer(vault) as db:
        return db.execute(
            'INSERT INTO voice_sessions(waking_day,surface,voice,peak_level,fun,flags,praise,cast_offered,cast_rank,created_ts) '
            'VALUES(?,?,?,?,?,?,?,?,?,?)',
            (day, surface, voice, peak_level, fun, flags, praise_val, cast_json, cast_rank, timestamp),
        ).lastrowid


def _read_cast(vault):
    from frontmatter import parse_note_header
    voices_dir = Path(vault) / '90_Meta' / 'Voices'
    if not voices_dir.is_dir():
        return [], []
    cast = []
    cast_errors = []
    for path in sorted(voices_dir.glob('*.md')):
        try:
            hdr = parse_note_header(path)
        except OSError as exc:
            cast_errors.append({'file': path.name, 'error': str(exc)})
            continue
        if hdr.body_offset == 0 or not hdr.raw_frontmatter.strip():
            cast_errors.append({'file': path.name, 'error': 'missing or unclosed frontmatter'})
            continue
        try:
            fm = yaml.safe_load(hdr.raw_frontmatter)
        except yaml.YAMLError as exc:
            cast_errors.append({'file': path.name, 'error': f'malformed YAML frontmatter: {exc}'})
            continue
        if not isinstance(fm, dict):
            cast_errors.append({'file': path.name, 'error': 'frontmatter must be a mapping'})
            continue
        voice = fm.get('voice')
        status = fm.get('status')
        surfaces = fm.get('surfaces')
        if not _valid_slug(voice) or voice == 'plain':
            cast_errors.append({'file': path.name, 'error': f'invalid or missing voice slug: {voice!r}'})
            continue
        if not isinstance(status, str) or not status.strip():
            cast_errors.append({'file': path.name, 'error': f'invalid or missing status: {status!r}'})
            continue
        if surfaces is None:
            surfaces_list = []
        elif isinstance(surfaces, list) and all(isinstance(s, str) for s in surfaces):
            surfaces_list = surfaces
        else:
            cast_errors.append({'file': path.name, 'error': 'surfaces must be a list of strings'})
            continue
        fit = fm.get('fit')
        if fit is not None and (not isinstance(fit, str) or '\n' in fit.strip()):
            cast_errors.append({'file': path.name, 'error': 'fit must be a one-line string'})
            continue
        cast.append({'voice': voice, 'status': status, 'surfaces': surfaces_list,
                     'fit': fit.strip() if isinstance(fit, str) else None})
    cast.sort(key=lambda entry: entry['voice'])
    return cast, cast_errors


def _calibrated_voices(vault):
    cast, _ = _read_cast(vault)
    return {entry['voice'] for entry in cast if entry['status'] == 'calibrated'}


def voice_summary(vault, min_sessions=VOICE_MIN_SESSIONS) -> dict:
    if not _is_int(min_sessions) or min_sessions < 1:
        raise ValueError(f'min_sessions must be >= 1, got {min_sessions!r}')
    data = store.snapshot(vault)
    rows = data['voice_sessions']
    passes_by_day = {r['waking_day']: r['passes_to_freeze'] for r in data['debrief_metrics']}
    cast_rank = {str(i): 0 for i in range(4)}
    grouped = {}
    for r in rows:
        if r['cast_rank'] is not None:
            key = str(r['cast_rank'])
            if key in cast_rank:
                cast_rank[key] += 1
        grouped.setdefault(r['voice'], []).append(r)
    voices = {}
    for voice in sorted(grouped):
        vrows = grouped[voice]
        sessions = len(vrows)
        funs = [r['fun'] for r in vrows if r['fun'] is not None]
        passes = [passes_by_day[r['waking_day']] for r in vrows
                  if r['surface'] == 'wake' and r['waking_day'] in passes_by_day]
        flags_total = sum(r['flags'] for r in vrows)
        flagged_sessions = sum(1 for r in vrows if r['flags'] > 0)
        if sessions < min_sessions:
            voices[voice] = {
                'sessions': sessions,
                'fun_n': len(funs),
                'mean_fun': None,
                'passes_n': len(passes),
                'mean_passes_to_freeze': None,
                'flags': flags_total,
                'flag_rate': None,
                'reason': 'too few sessions',
            }
        else:
            voices[voice] = {
                'sessions': sessions,
                'fun_n': len(funs),
                'mean_fun': round(sum(funs) / len(funs), 2) if funs else None,
                'passes_n': len(passes),
                'mean_passes_to_freeze': round(sum(passes) / len(passes), 2) if passes else None,
                'flags': flags_total,
                'flag_rate': round(flagged_sessions / sessions, 2),
                'reason': None,
            }
    cast, cast_errors = _read_cast(vault)
    return {'min_sessions': min_sessions, 'voices': voices, 'cast_rank': cast_rank,
            'cast': cast, 'cast_errors': cast_errors}


VOICE_ISSUE_KINDS = ('quarantined_update', 'voice_failed', 'voice_empty', 'transcription_unavailable')


def ack_voice_issues(vault, timestamp, kind=None, issue_id=None):
    """Mark current voice issues as seen/re-sent so they leave later packets.

    Audit rows (`quarantine:*`, `voice_failed:*`, `voice_empty:*`) are kept. A
    later failure of the same item (newer timestamp) is reported again.
    """
    from day_evidence import voice_issues
    if kind is not None and kind not in VOICE_ISSUE_KINDS:
        raise ValueError('Unknown voice issue kind: '+kind)
    selected = [i for i in voice_issues(vault) if (kind is None or i['kind'] == kind) and (issue_id is None or i['id'] == str(issue_id))]
    with store.writer(vault) as db:
        for issue in selected:
            db.execute('INSERT INTO pulse_state VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                       (f"voice_issue_ack:{issue['kind']}:{issue['id']}", str(timestamp)))
    return len(selected)


def add_arguments(parser):
    parser.add_argument('action',choices=('prefill','prefill-write','rest','confirm-voice','rationalize','confirm-rationalization','question','resolve-question','freeze-metric','memory','ack-voice-issues','voice-session','voices'))
    parser.add_argument('--date',default=dt.date.today().isoformat())
    parser.add_argument('--at',type=int,help='Unix timestamp, default now')
    parser.add_argument('--id',type=int)
    parser.add_argument('--confirmed',action='store_true',help='Operator explicitly confirmed this entry/transcript')
    parser.add_argument('--text',help='Confirmed transcript correction')
    parser.add_argument('--kind',help='Voice issue kind for ack-voice-issues: '+', '.join(VOICE_ISSUE_KINDS))
    parser.add_argument('--pattern')
    parser.add_argument('--counter-evidence')
    parser.add_argument('--fact')
    parser.add_argument('--missing-signal')
    parser.add_argument('--passes',type=int)
    parser.add_argument('--duration-seconds',type=int)
    parser.add_argument('--contradictions',type=int,default=0)
    parser.add_argument('--phase',choices=('wake','midday'),default='wake')
    parser.add_argument('--surface',help='Voice surface: '+', '.join(VOICE_SURFACES))
    parser.add_argument('--voice')
    parser.add_argument('--peak-level',type=int)
    parser.add_argument('--fun',type=int)
    parser.add_argument('--flags',type=int,default=0)
    parser.add_argument('--praise',action='store_true')
    parser.add_argument('--cast-offered',help='Comma-separated list of 1 to 3 offered voice slugs')
    parser.add_argument('--cast-rank',type=int)
    parser.add_argument('--min-sessions',type=int,default=VOICE_MIN_SESSIONS)


def command(vault, args):
    timestamp = args.at if args.at is not None else int(dt.datetime.now().timestamp())
    day = dt.date.fromisoformat(args.date).isoformat()
    action = args.action
    result = {'status':'pass'}
    if action in ('prefill','prefill-write'):
        result['prefill'] = prefill(vault,day) if action == 'prefill' else write_prefill(vault,day)
    elif action == 'rest':
        result['waking_day'] = store.declare_rest(vault,day,timestamp,phase=args.phase)
    elif action == 'confirm-voice':
        if not args.confirmed or args.id is None:
            raise ValueError('Transcript confirmation requires --id and --confirmed after operator correction')
        from pulse_telegram import Telegram
        Telegram(vault,set(),None).confirm_voice(args.id,timestamp,args.text)
    elif action == 'rationalize':
        result['id'] = rationalization(vault,args.pattern or '',args.counter_evidence or '',day)
    elif action == 'confirm-rationalization':
        if not args.confirmed or args.id is None:
            raise ValueError('Ledger confirmation requires --id and --confirmed from the operator')
        confirm_rationalization(vault,args.id)
    elif action == 'ack-voice-issues':
        if not args.confirmed:
            raise ValueError('Acknowledging voice issues requires --confirmed after the operator re-sent or dismissed them')
        result['acknowledged'] = ack_voice_issues(vault,timestamp,args.kind,args.id)
    elif action == 'question':
        result['id'] = question(vault,day,args.fact or '',args.missing_signal or '',timestamp)
    elif action == 'resolve-question':
        if args.id is None:
            raise ValueError('Question id required')
        resolve_question(vault,args.id)
    elif action == 'freeze-metric':
        if args.passes is None:
            raise ValueError('Passes to freeze required')
        freeze_metric(vault,day,args.passes,args.duration_seconds,args.contradictions,timestamp)
    elif action == 'voice-session':
        if args.surface is None or args.voice is None or args.peak_level is None:
            raise ValueError('voice-session requires --surface, --voice and --peak-level')
        cast_offered = None if args.cast_offered is None else [s.strip() for s in args.cast_offered.split(',')]
        result['id'] = voice_session(vault,day,args.surface,args.voice,args.peak_level,args.fun,args.flags,args.praise,cast_offered,args.cast_rank,timestamp)
    elif action == 'voices':
        result['voices'] = voice_summary(vault,min_sessions=args.min_sessions)
    else:
        data = store.snapshot(vault)
        result['memory'] = {key:data[key] for key in ('rationalization_ledger','question_bank','debrief_metrics','voice_sessions')}
    return result
