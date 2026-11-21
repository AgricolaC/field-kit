"""Explicit Pulse/debrief writer and read-only activity snapshots (ADR-0036–38).

All times are Unix UTC seconds. Dates use the Mac's local timezone. Importing,
reading, and constructing helpers never initializes or migrates a store.
"""
from __future__ import annotations

import bisect
import contextlib
import datetime as dt
import fcntl
import json
import os
import re
import sqlite3
import stat
import tempfile
from pathlib import Path

# A wake boundary older than this no longer owns later timestamps. A missed
# Awake tap or missing sleep log must roll the Waking Day over to the calendar
# date instead of pulling every later day into the last confirmed wake.
MAX_WAKE_CARRY_SECONDS = 24 * 3600
# Past 24 h a boundary still owns a CONTINUOUS session: the day rolls over at the
# first inactivity gap of this length, or unconditionally at the hard cap.
SESSION_GAP_SECONDS = 1800
MAX_SESSION_SECONDS = 30 * 3600
# With no Sleep/UserWake/Awake evidence, a gap this long between non-trivial
# activity spans (the Mac stayed awake, the operator did not) starts a new day.
MIN_SLEEP_SECONDS = 4 * 3600
GAP_CLOSE_REASONS = ('idle', 'sleep')  # a daemon outage ('shutdown') is not operator sleep

TABLES = ('heartbeat_spans', 'inferred_domains', 'power_events', 'point_events',
          'voice_dumps', 'text_notes', 'nudge_events', 'rationalization_ledger', 'question_bank', 'debrief_metrics',
          'voice_sessions')
SCHEMA = """
CREATE TABLE IF NOT EXISTS heartbeat_spans (
 id INTEGER PRIMARY KEY, bundle_id TEXT NOT NULL, app_name TEXT NOT NULL,
 category TEXT, is_game INTEGER NOT NULL DEFAULT 0, started_ts INTEGER NOT NULL,
 ended_ts INTEGER NOT NULL, active_seconds INTEGER NOT NULL, waking_day TEXT NOT NULL,
 closed_reason TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_spans_day ON heartbeat_spans(waking_day,started_ts);
CREATE INDEX IF NOT EXISTS idx_spans_started ON heartbeat_spans(started_ts);
CREATE INDEX IF NOT EXISTS idx_spans_ended ON heartbeat_spans(ended_ts);
CREATE TABLE IF NOT EXISTS inferred_domains (
 id INTEGER PRIMARY KEY, span_id INTEGER NOT NULL REFERENCES heartbeat_spans(id) ON DELETE CASCADE,
 browser TEXT NOT NULL, domain TEXT NOT NULL, visit_ts INTEGER NOT NULL,
 confidence TEXT NOT NULL DEFAULT 'inferred' CHECK(confidence='inferred'),
 UNIQUE(span_id,browser,domain,visit_ts));
CREATE INDEX IF NOT EXISTS idx_domains_span ON inferred_domains(span_id);
CREATE TABLE IF NOT EXISTS power_events (
 id INTEGER PRIMARY KEY, event_ts INTEGER NOT NULL, event_type TEXT NOT NULL,
 source_line TEXT NOT NULL, UNIQUE(event_ts,event_type));
CREATE TABLE IF NOT EXISTS point_events (
 id INTEGER PRIMARY KEY, event_ts INTEGER NOT NULL, source TEXT NOT NULL,
 event_kind TEXT NOT NULL, waking_day TEXT NOT NULL, payload_json TEXT, external_key TEXT UNIQUE);
CREATE INDEX IF NOT EXISTS idx_point_events_day ON point_events(waking_day,event_ts);
CREATE INDEX IF NOT EXISTS idx_point_events_kind ON point_events(event_kind,event_ts);
CREATE TABLE IF NOT EXISTS voice_dumps (
 id INTEGER PRIMARY KEY, telegram_message_id INTEGER UNIQUE NOT NULL,
 message_ts INTEGER NOT NULL, waking_day TEXT NOT NULL, audio_path TEXT NOT NULL,
 language TEXT, transcript TEXT NOT NULL, appended_to_note INTEGER NOT NULL DEFAULT 0,
 confirmed_at INTEGER, audio_deleted_at INTEGER);
CREATE TABLE IF NOT EXISTS text_notes (
 id INTEGER PRIMARY KEY, telegram_message_id INTEGER UNIQUE NOT NULL,
 message_ts INTEGER NOT NULL, waking_day TEXT NOT NULL, text TEXT NOT NULL,
 appended_to_note INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_power_type ON power_events(event_type,event_ts);
CREATE TABLE IF NOT EXISTS nudge_events (
 id INTEGER PRIMARY KEY, nudge_ts INTEGER NOT NULL, waking_day TEXT NOT NULL,
 game_session_minutes INTEGER NOT NULL, matched_process TEXT NOT NULL, suppressed_reason TEXT);
CREATE TABLE IF NOT EXISTS rationalization_ledger (
 id INTEGER PRIMARY KEY, pattern TEXT NOT NULL, counter_evidence TEXT NOT NULL,
 first_seen_day TEXT NOT NULL, last_seen_day TEXT NOT NULL, occurrences INTEGER NOT NULL DEFAULT 1,
 confirmed_by_operator INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS question_bank (
 id INTEGER PRIMARY KEY, waking_day TEXT NOT NULL, volunteered_fact TEXT NOT NULL,
 missing_signal TEXT NOT NULL, resolved INTEGER NOT NULL DEFAULT 0, created_ts INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS debrief_metrics (
 waking_day TEXT PRIMARY KEY, passes_to_freeze INTEGER NOT NULL, duration_seconds INTEGER,
 contradictions_surfaced INTEGER NOT NULL, frozen_ts INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS voice_sessions (
 id INTEGER PRIMARY KEY, waking_day TEXT NOT NULL, surface TEXT NOT NULL,
 voice TEXT NOT NULL, peak_level INTEGER NOT NULL, fun INTEGER,
 flags INTEGER NOT NULL DEFAULT 0, praise INTEGER NOT NULL DEFAULT 0,
 cast_offered TEXT, cast_rank INTEGER, created_ts INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS pulse_state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def db_path(vault):
    return Path(vault) / '.understory/activity.sqlite'


@contextlib.contextmanager
def existing(path):
    """Open an existing store read-only. Missing stays missing; close WAL readers."""
    path = Path(path)
    if not path.is_file():
        yield None
        return
    db = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    try:
        yield db
    finally:
        db.close()


@contextlib.contextmanager
def writer(vault):
    """Explicit mutation seam; requires a previously initialized schema."""
    db = sqlite3.connect(db_path(vault).resolve().as_uri() + '?mode=rw', uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize(vault):
    """Only init/run writer commands call this idempotent schema migration."""
    path = db_path(vault)
    path.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.closing(sqlite3.connect(path)) as db:
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version > 2:
            raise ValueError(f'Unsupported activity schema version: {version}')
        db.execute('PRAGMA journal_mode=WAL')
        db.execute('PRAGMA foreign_keys=ON')
        db.executescript(SCHEMA)
        db.execute('PRAGMA user_version=2')
        db.commit()
    path.chmod(0o600)


def snapshot(vault):
    result = {name: [] for name in TABLES}
    with existing(db_path(vault)) as db:
        if db is None:
            return result
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for name in TABLES:
            if name in tables:
                result[name] = [dict(r) for r in db.execute(f'SELECT * FROM {name}')]
    return result


def inferred_resumes(spans):
    """(gap_start, resume) pairs where the operator was away >=4h with the Mac awake.

    `spans` are (started, ended, active_seconds, closed_reason) ordered by start.
    Only gaps after an idle/sleep close count; trivial (<30 s) spans are ignored.
    """
    running, reason = None, None
    for started, ended, active, why in spans:
        if active < 30:
            continue
        if running is not None and started-running >= MIN_SLEEP_SECONDS and reason in GAP_CLOSE_REASONS:
            yield running, started
        if running is None or ended > running:
            running, reason = ended, why


def boundaries(data, virtual=None):
    """Confirmed Awake, or UserWake after >=4h sleep with >=30s activity.

    DarkWake never starts a day. A short Mac sleep is not operator sleep.
    A first UserWake without preceding sleep or activity remains unknown.
    Inactivity gaps are an inferred fallback, not proof of human sleep: when the
    Mac never slept (no Sleep/UserWake), the first active span after a >=4h idle
    gap starts a day unless an Awake tap or qualifying UserWake sits in that
    window. O(n log n): span lookups are bisected, never rescanned per wake.

    `virtual` is a query timestamp whose own span does not exist yet (the first
    tick of a resumed session): it is treated as a trivial span ending the gap, so
    that tick lands on the new day instead of the previous one.
    """
    out = {r['event_ts'] for r in data['point_events'] if r['event_kind'] == 'awake'}
    spans = data['heartbeat_spans']
    active_starts = sorted(s['started_ts'] for s in spans if s['active_seconds'] >= 30)
    ends = sorted(s['ended_ts'] for s in spans)
    asleep = None
    for event in sorted(data['power_events'], key=lambda r: r['event_ts']):
        ts = event['event_ts']
        if event['event_type'] == 'Sleep':
            if asleep is None:
                asleep = ts
        elif event['event_type'] == 'UserWake':
            first = bisect.bisect_left(active_starts, ts)
            active = first < len(active_starts) and active_starts[first] < ts + 600
            before = bisect.bisect_left(ends, ts)
            previous_end = ends[before - 1] if before else None
            inactive_since = asleep if asleep is not None else previous_end
            if inactive_since is not None and ts - inactive_since >= 14400 and active:
                out.add(ts)
            asleep = None
    explicit = sorted(out)
    ordered = sorted(((s['started_ts'], s['ended_ts'], s['active_seconds'], s.get('closed_reason')) for s in spans if virtual is None or s['started_ts'] <= virtual))
    if virtual is not None:
        ordered.append((virtual, virtual, 30, None))
    for gap_start, resume in inferred_resumes(ordered):
        near = bisect.bisect_left(explicit, gap_start)
        if not (near < len(explicit) and explicit[near] <= resume + 600):
            out.add(resume)
    return sorted(out)


def _userwake_qualifies(db, wake):
    """Indexed equivalent of the boundaries() UserWake rule for one event."""
    previous = db.execute("SELECT MAX(event_ts) FROM power_events WHERE event_type='UserWake' AND event_ts<?", (wake,)).fetchone()[0]
    asleep = db.execute("SELECT MIN(event_ts) FROM power_events WHERE event_type='Sleep' AND event_ts<? AND event_ts>?",
                        (wake, previous if previous is not None else -(1 << 62))).fetchone()[0]
    if asleep is None:
        asleep = db.execute('SELECT MAX(ended_ts) FROM heartbeat_spans WHERE ended_ts<?', (wake,)).fetchone()[0]
    if asleep is None or wake - asleep < 14400:
        return False
    return db.execute('SELECT 1 FROM heartbeat_spans WHERE started_ts>=? AND started_ts<? AND active_seconds>=30 LIMIT 1', (wake, wake + 600)).fetchone() is not None


def _explicit_near(db, low, high):
    """An Awake tap, or a qualifying UserWake, inside [low, high]."""
    if db.execute("SELECT 1 FROM point_events WHERE event_kind='awake' AND event_ts BETWEEN ? AND ? LIMIT 1", (low, high)).fetchone():
        return True
    return any(_userwake_qualifies(db, wake) for (wake,) in db.execute("SELECT event_ts FROM power_events WHERE event_type='UserWake' AND event_ts BETWEEN ? AND ?", (low, high)))


def _latest_boundary(db, timestamp):
    """Latest wake boundary <= timestamp within the carry cap, via range queries."""
    floor = timestamp - MAX_SESSION_SECONDS
    best = db.execute("SELECT MAX(event_ts) FROM point_events WHERE event_kind='awake' AND event_ts<=? AND event_ts>=?",
                      (timestamp, floor)).fetchone()[0]
    for (wake,) in db.execute("SELECT event_ts FROM power_events WHERE event_type='UserWake' AND event_ts<=? AND event_ts>=? ORDER BY event_ts DESC", (timestamp, floor)):
        if best is not None and wake <= best:
            break
        if _userwake_qualifies(db, wake):
            best = wake
            break
    # Weakest evidence: a >=4h idle gap with the Mac awake. Only gaps that start
    # after the best explicit boundary can matter (an explicit one inside the gap
    # window overrides it, and an older gap cannot beat it).
    lo = best if best is not None else floor
    rows = db.execute('SELECT started_ts,ended_ts,active_seconds,closed_reason FROM heartbeat_spans WHERE ended_ts>=? AND started_ts<=? ORDER BY started_ts', (lo, timestamp)).fetchall()
    if best is None:
        previous = db.execute('SELECT started_ts,ended_ts,active_seconds,closed_reason FROM heartbeat_spans WHERE ended_ts<? AND active_seconds>=30 ORDER BY ended_ts DESC LIMIT 1', (lo,)).fetchone()
        if previous:
            rows = [previous] + rows
    rows = list(rows) + [(timestamp, timestamp, 30, None)]  # the query moment may itself resume a session
    for gap_start, resume in reversed(list(inferred_resumes(rows))):
        if resume > timestamp or (best is not None and resume <= best):
            continue
        if not _explicit_near(db, gap_start, resume + 600):
            best = resume
            break
    return best


def _rolled_over(boundary, timestamp, spans):
    """True when `boundary` no longer owns `timestamp`.

    Within 24 h it always does. Between 24 h and 30 h it keeps a continuous
    session (spans with no gap >= 30 min after the 24 h mark) and releases it at
    the first such gap. Beyond 30 h it never does. `spans` are (start, end) pairs
    ordered by start that may overlap [boundary+24h, timestamp].
    """
    age = timestamp-boundary
    if age <= MAX_WAKE_CARRY_SECONDS:
        return False
    if age > MAX_SESSION_SECONDS:
        return True
    cursor = boundary+MAX_WAKE_CARRY_SECONDS
    for started, ended in spans:
        if started-cursor >= SESSION_GAP_SECONDS:
            return True
        cursor = max(cursor, ended)
    return timestamp-cursor >= SESSION_GAP_SECONDS


def _waking_day_db(db, timestamp):
    """Indexed Waking Day resolver on an open connection (read-only or writer)."""
    boundary = _latest_boundary(db, timestamp)
    if boundary is not None and timestamp-boundary > MAX_WAKE_CARRY_SECONDS:
        cursor = boundary+MAX_WAKE_CARRY_SECONDS
        spans = db.execute('SELECT started_ts,ended_ts FROM heartbeat_spans WHERE ended_ts>=? AND started_ts<=? ORDER BY started_ts', (cursor, timestamp)).fetchall()
        if _rolled_over(boundary, timestamp, spans):
            boundary = None
    return dt.datetime.fromtimestamp(timestamp if boundary is None else boundary).date().isoformat()


def waking_day(vault, timestamp, data=None):
    """Waking Day owning `timestamp`.

    Without `data` this runs bounded indexed queries (milliseconds at 90 days of
    spans). With `data` it resolves from the supplied snapshot, identically.
    Without an observed anchor, or once the carry limit releases it, the fallback
    is explicit calendar assignment; consumers must not infer a measured wake.
    """
    if data is not None:
        candidates = [t for t in boundaries(data, timestamp) if t <= timestamp]
        boundary = max(candidates) if candidates else None
        if boundary is not None and timestamp-boundary > MAX_WAKE_CARRY_SECONDS:
            cursor = boundary+MAX_WAKE_CARRY_SECONDS
            spans = sorted((s['started_ts'], s['ended_ts']) for s in data['heartbeat_spans'] if s['ended_ts'] >= cursor and s['started_ts'] <= timestamp)
            if _rolled_over(boundary, timestamp, spans):
                boundary = None
    else:
        with existing(db_path(vault)) as db:
            return dt.date.fromtimestamp(timestamp).isoformat() if db is None else _waking_day_db(db, timestamp)
    return dt.datetime.fromtimestamp(timestamp if boundary is None else boundary).date().isoformat()


# (table, timestamp column) of every row that carries a stored Waking Day and is
# owned by a timestamp. debrief_metrics/question_bank/rationalization_ledger are
# keyed by a day the operator already confirmed; they are never rewritten here.
LABELLED = (('heartbeat_spans', 'started_ts'), ('point_events', 'event_ts'),
            ('nudge_events', 'nudge_ts'), ('voice_dumps', 'message_ts'))
# A new boundary can only change rows from just before it (an explicit wake
# cancels an inferred resume up to 600 s earlier) to the end of the longest
# session it can own. Everything outside that window resolves identically.
RELABEL_LEAD_SECONDS = 600


def _relabel_db(db, low=None, high=None, apply=True):
    """Recompute stored Waking Days in [low, high]; returns {table: [(id, old, new)]}.

    The label is a pure function of timestamps and boundary evidence, never of
    other labels, so every new value is computed before any row is written and
    the result does not depend on insert order.
    """
    low = -(1 << 62) if low is None else low
    high = 1 << 62 if high is None else high
    changes = {}
    for table, column in LABELLED:
        rows = db.execute(f'SELECT id,{column},waking_day FROM {table} WHERE {column}>=? AND {column}<=? ORDER BY {column}', (low, high)).fetchall()
        changed = []
        for row_id, stamp, old in rows:
            new = _waking_day_db(db, stamp)
            if new != old:
                changed.append((row_id, old, new))
        if apply:
            db.executemany(f'UPDATE {table} SET waking_day=? WHERE id=?', [(new, row_id) for row_id, _, new in changed])
        changes[table] = changed
    return changes


def relabel_window(db, timestamps):
    """Relabel rows a newly stored boundary at each of `timestamps` can affect."""
    if not timestamps:
        return {}
    return _relabel_db(db, min(timestamps)-RELABEL_LEAD_SECONDS, max(timestamps)+MAX_SESSION_SECONDS+RELABEL_LEAD_SECONDS)


def relabel_waking_days(vault, *, apply=False, low=None, high=None):
    """Maintenance: recompute every stored Waking Day. Dry run unless `apply`."""
    if not apply:
        with existing(db_path(vault)) as db:
            return {} if db is None else _relabel_db(db, low, high, apply=False)
    with writer(vault) as db:
        return _relabel_db(db, low, high, apply=True)


@contextlib.contextmanager
def day_resolver(vault):
    """`timestamp -> Waking Day` over one read-only connection, for batch attribution."""
    with existing(db_path(vault)) as db:
        if db is None:
            yield lambda timestamp: dt.date.fromtimestamp(timestamp).isoformat()
        else:
            yield lambda timestamp: _waking_day_db(db, timestamp)


def boundary_stamp(vault):
    """Cheap fingerprint that changes whenever a wake-relevant event is added."""
    with existing(db_path(vault)) as db:
        if db is None:
            return (0, 0)
        return (db.execute('SELECT COALESCE(MAX(id),0) FROM point_events').fetchone()[0],
                db.execute('SELECT COALESCE(MAX(id),0) FROM power_events').fetchone()[0])


@contextlib.contextmanager
def journal_lock(vault):
    """Advisory lock serializing Pulse writers of daily notes (not Obsidian)."""
    path = Path(vault) / '.understory/journal.lock'
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def rewrite_note(path, transform, attempts=4):
    """Atomic same-directory rewrite; the caller must hold `journal_lock`.

    `transform(text)` returns the new text, or None/unchanged text for no write.
    Obsidian ignores advisory locks, so the bytes read are compared again just
    before replacement; a concurrent save restarts from the new content.
    """
    path = Path(path)
    for _ in range(attempts):
        original = path.read_bytes()
        result = transform(original.decode('utf-8'))
        if result is None or result.encode('utf-8') == original:
            return False
        mode = stat.S_IMODE(path.stat().st_mode)
        with tempfile.NamedTemporaryFile('wb', dir=path.parent, prefix=f'.{path.name}.', suffix='.tmp', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(result.encode('utf-8'))
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.chmod(temporary, mode)
            if path.read_bytes() != original:
                continue
            os.replace(temporary, path)
            return True
        finally:
            temporary.unlink(missing_ok=True)
    raise ValueError(f'{path.name} kept changing during the write; retry against current content')


def update_note(vault, path, transform, attempts=4):
    """flock + same-directory temp + os.replace for one daily-note rewrite."""
    with journal_lock(vault):
        return rewrite_note(path, transform, attempts)


POINT_KINDS = ('awake', 'sleep', 'hard_work_start', 'off_the_rails', 'done', 'joint', 'voice_dump', 'text_note', 'rest_declared', 'ready_tomorrow')
# Count taps: one tap is one fixed unit (pulse_telegram HELP_TEXT); no tap is unknown, never zero.
COUNT_KINDS = ('water', 'supplements', 'brush', 'skin_care', 'pushup_set', 'squat_set')
POINT_KINDS += COUNT_KINDS
# Food taps: positive evidence only; no tap is unknown, never zero.
FOOD_KINDS = ('meal', 'snack')
POINT_KINDS += FOOD_KINDS
# Sources /undo may remove. Voice receipts and CLI/debrief writes are never undone from Telegram.
UNDOABLE_SOURCES = ('telegram_button', 'telegram_backfill')


def point(vault, timestamp, kind, source='cli', payload=None, external_key=None):
    if kind not in POINT_KINDS:
        raise ValueError('Unknown Point Event kind')
    day = dt.datetime.fromtimestamp(timestamp).date().isoformat() if kind == 'awake' else waking_day(vault, timestamp)
    with writer(vault) as db:
        stored = db.execute('INSERT OR IGNORE INTO point_events(event_ts,source,event_kind,waking_day,payload_json,external_key) VALUES(?,?,?,?,?,?)',
                            (timestamp, source, kind, day, json.dumps(payload) if payload is not None else None, external_key)).rowcount
        if stored and kind == 'awake':
            # A backfilled Awake owns the session that already ran: relabel it in
            # the same transaction so no reader sees a half-moved day.
            relabel_window(db, [timestamp])
    return day


def undo_last(vault, token, is_frozen=None):
    """Delete the newest Telegram-logged Point Event; a backfilled span or night goes as one.

    Idempotent per `token` (the /undo update): a retried /undo returns its first
    result instead of deleting a second event. Returns the removed rows oldest
    first, or [] when nothing is left. Raises ValueError, writing nothing, when
    the event belongs to a day whose note `is_frozen(day)` reports frozen.
    """
    key = 'undo:' + token
    with writer(vault) as db:
        seen = db.execute('SELECT value FROM pulse_state WHERE key=?', (key,)).fetchone()
        if seen:
            return json.loads(seen[0])
        marks = ','.join('?' * len(UNDOABLE_SOURCES))
        last = db.execute(f"SELECT external_key FROM point_events WHERE source IN ({marks}) AND external_key LIKE 'telegram:%' "
                          'ORDER BY id DESC LIMIT 1', UNDOABLE_SOURCES).fetchone()
        removed = []
        if last:
            # One message is one group: `telegram:<uid>` or its `:start`/`:end`/`:sleep`/`:wake` halves.
            group = 'telegram:' + last[0].split(':')[1]
            rows = db.execute('SELECT id,event_ts,event_kind,waking_day FROM point_events WHERE external_key=? OR external_key LIKE ? ORDER BY event_ts',
                              (group, group + ':%')).fetchall()
            removed = [dict(r) for r in rows]
            frozen = sorted({r['waking_day'] for r in removed if is_frozen and is_frozen(r['waking_day'])})
            if frozen:
                raise ValueError(f"the last event belongs to frozen day {', '.join(frozen)}; correct it in the debrief")
            db.executemany('DELETE FROM point_events WHERE id=?', [(r['id'],) for r in removed])
            # A removed Awake was a wake boundary: the session it owned moves back.
            relabel_window(db, [r['event_ts'] for r in removed if r['event_kind'] == 'awake'])
        db.execute('INSERT INTO pulse_state(key,value) VALUES(?,?)', (key, json.dumps(removed)))
    return removed


def power(vault, events):
    with writer(vault) as db:
        added = []
        for e in events:
            if db.execute('INSERT OR IGNORE INTO power_events(event_ts,event_type,source_line) VALUES(?,?,?)',
                          (e['event_ts'], e['event_type'], e['source_line'])).rowcount and e['event_type'] in ('Sleep', 'UserWake'):
                added.append(e)
        # A Sleep matters at the UserWake it can qualify, which may be hours later.
        stamps = []
        for e in added:
            stamp = e['event_ts']
            if e['event_type'] == 'Sleep':
                later = db.execute("SELECT MIN(event_ts) FROM power_events WHERE event_type='UserWake' AND event_ts>?", (stamp,)).fetchone()[0]
                stamp = stamp if later is None else later
            stamps.append(stamp)
        relabel_window(db, stamps)


def declare_rest(vault, day, timestamp, *, phase):
    data = snapshot(vault)
    wakes = [t for t in boundaries(data) if dt.datetime.fromtimestamp(t).date().isoformat() == day and t <= timestamp]
    if (phase != 'wake' or not wakes or waking_day(vault, timestamp, data) != day
            or timestamp-max(wakes) > 14400
            or any(s['is_game'] and s['waking_day'] == day and s['started_ts'] <= timestamp for s in data['heartbeat_spans'])):
        raise ValueError('Rest Declaration requires a wake interview before any play in this Waking Day')
    return point(vault, timestamp, 'rest_declared', payload={'phase':'wake'})


def state(vault, key, value=None):
    if value is not None:
        with writer(vault) as db:
            db.execute('INSERT INTO pulse_state VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, str(value)))
        return str(value)
    with existing(db_path(vault)) as db:
        if db is None:
            return None
        row = db.execute('SELECT value FROM pulse_state WHERE key=?', (key,)).fetchone()
        return row[0] if row else None


def state_rows(vault, prefix):
    """(key, value) rows of pulse_state whose key starts with `prefix`; read-only."""
    with existing(db_path(vault)) as db:
        if db is None:
            return []
        escaped = prefix.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
        return [(r[0], r[1]) for r in db.execute("SELECT key,value FROM pulse_state WHERE key LIKE ? ESCAPE '\\' ORDER BY key", (escaped+'%',))]


def parse_timestamp(raw, *, default_date=None, allow_unix=True):
    """Parse HH:MM, YYYY-MM-DD HH:MM, YYYY-MM-DDTHH:MM, or optional Unix seconds."""
    text = str(raw or '').strip()
    if not text:
        raise ValueError('Empty timestamp')
    if allow_unix and re.fullmatch(r'-?\d+', text):
        ts = int(text)
        if ts < 0:
            raise ValueError(f'Negative Unix timestamp: {text}')
        return ts
    m = re.fullmatch(r'(\d{1,2}):(\d{2})', text)
    if m:
        base_date = default_date if default_date is not None else dt.date.today()
        t = dt.time(int(m.group(1)), int(m.group(2)))
        return int(dt.datetime.combine(base_date, t).timestamp())
    m = re.fullmatch(r'(\d{4}-\d{2}-\d{2})[Tt\s]+(\d{1,2}):(\d{2})', text)
    if m:
        d = dt.date.fromisoformat(m.group(1))
        t = dt.time(int(m.group(2)), int(m.group(3)))
        return int(dt.datetime.combine(d, t).timestamp())
    raise ValueError(f'Invalid time {text!r}; use HH:MM or YYYY-MM-DD HH:MM')


def validate_span(vault, start_ts, end_ts, *, max_ts=None):
    """Validate a paired off-PC span so off_pc_spans() can credit it cleanly.

    Returns the shared waking_day, or raises ValueError without writing anything.
    """
    if max_ts is not None and (start_ts > max_ts or end_ts > max_ts):
        raise ValueError('Future timestamps cannot be logged')
    if end_ts <= start_ts:
        raise ValueError('Span end must be strictly after start')
    start_day = waking_day(vault, start_ts)
    end_day = waking_day(vault, end_ts)
    if start_day != end_day:
        raise ValueError(f'Span crosses waking days ({start_day} to {end_day})')
    for event in snapshot(vault)['point_events']:
        if event['event_kind'] in ('awake', 'sleep', 'off_the_rails') and start_ts < event['event_ts'] < end_ts:
            stamp = dt.datetime.fromtimestamp(event['event_ts']).strftime('%H:%M')
            raise ValueError(f"Span crosses existing {event['event_kind']} event at {stamp}")
    return start_day
