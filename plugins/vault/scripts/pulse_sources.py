"""macOS and browser adapters. No window, title, keyboard, or full URL logs."""
from __future__ import annotations

import bisect
import contextlib
import datetime as dt
import plistlib
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlsplit

import pulse_store as store

BROWSERS = {'firefox': ('moz_historyvisits v JOIN moz_places p ON v.place_id=p.id', 'p.url', 'v.visit_date', 1000000, 0),
            'chrome': ('visits v JOIN urls p ON v.url=p.id', 'p.url', 'v.visit_time', 1000000, 11644473600),
            'safari': ('history_visits v JOIN history_items p ON v.history_item=p.id', 'p.url', 'v.visit_time', 1, 978307200)}
BUNDLES = {'firefox': {'org.mozilla.firefox', 'org.mozilla.firefoxdeveloperedition'},
           'chrome': {'com.google.Chrome'}, 'safari': {'com.apple.Safari'}}


_PMSET_LINE = re.compile(r'^(?P<ts>\d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4})\s+(?P<kind>DarkWake|Wake|Sleep)\s+(?P<message>.*)$')
# The message of a real power-state transition restates the transition. A
# `Wake Requests` row is a scheduled future wake (`wakeAt=`), never a wake.
_PMSET_MESSAGE = {
    # A real user wake restates itself, including "DarkWake to FullWake ... due to
    # UserActivity" (lid/keyboard woke a dark-waking Mac). `Wake Requests` rows
    # are schedules (`wakeAt=`), never wakes.
    'Wake': re.compile(r'^(?:Wake\b|DarkWake to FullWake\b)'),
    'DarkWake': re.compile(r'^DarkWake\b'),
    # Closing the lid (`Clamshell Sleep`) ends a session even when macOS first
    # "Enters DarkWake state"; maintenance DarkWakes are not operator sleep.
    'Sleep': re.compile(r"^(?:Entering Sleep\b|Sleep\b|Entering DarkWake state due to 'Clamshell Sleep')")}


def parse_pmset(text):
    events = []
    for line in text.splitlines():
        match = _PMSET_LINE.match(line)
        if not match or not _PMSET_MESSAGE[match['kind']].match(match['message']):
            continue
        ts = int(dt.datetime.strptime(match['ts'], '%Y-%m-%d %H:%M:%S %z').timestamp())
        events.append({'event_ts':ts, 'event_type':'UserWake' if match['kind'] == 'Wake' else match['kind'], 'source_line':line})
    return events


def attribute_browser(vault, browser, history):
    """Read an immediately discarded copy INCLUDING committed WAL pages.

    A file copy is a best-effort snapshot; browsers may rotate WAL during copying.
    SQLite errors are surfaced to the daemon as unavailable attribution, never
    fabricated domains. Stored evidence is domain-only and always inferred.

    Cost is bounded: only spans that ended after a per-history watermark are read
    (indexed range query), and visits are matched to spans by bisect, not by
    comparing every visit with every span. The watermark trails the newest span
    by an hour so spans still open at the last run are revisited; inserts are
    idempotent.
    """
    table, url, timestamp, scale, offset = BROWSERS[browser]
    history = Path(history)
    watermark_key = f'browser_attr:{browser}:{history}'
    watermark = int(store.state(vault, watermark_key) or 0)
    marks = ','.join('?' for _ in BUNDLES[browser])
    with store.existing(store.db_path(vault)) as db:
        if db is None:
            return 0
        spans = db.execute(f'SELECT id,started_ts,ended_ts FROM heartbeat_spans WHERE bundle_id IN ({marks}) AND ended_ts>=? ORDER BY started_ts',
                           (*sorted(BUNDLES[browser]), watermark)).fetchall()
    if not spans:
        return 0
    with tempfile.TemporaryDirectory(prefix='pulse-history-') as tmp:
        target = Path(tmp) / history.name
        for suffix in ('', '-wal', '-shm'):
            source = Path(str(history)+suffix)
            if source.exists():
                shutil.copyfile(source, Path(str(target)+suffix))
        # Open the COPY read/write so SQLite can recover the copied WAL.
        with contextlib.closing(sqlite3.connect(target)) as db:
            earliest = spans[0][1]-60
            latest = max(s[2] for s in spans)
            raw_start = (earliest-offset if browser == 'safari' else earliest+offset)*scale
            raw_end = (latest-offset if browser == 'safari' else latest+offset)*scale
            visits = db.execute(f'SELECT {url},{timestamp} FROM {table} WHERE {timestamp} BETWEEN ? AND ?', (raw_start, raw_end)).fetchall()
    starts = [s[1] for s in spans]
    running, newest = [], 0
    for span in spans:
        newest = max(newest, span[2])
        running.append(newest)
    domains = {}
    rows = []
    for raw_url, raw_ts in visits:
        ts = int(raw_ts/scale + offset if browser == 'safari' else raw_ts/scale-offset)
        if raw_url not in domains:
            try:
                # Drop userinfo; never persist a path, query, credentials, or title.
                domains[raw_url] = (urlsplit(raw_url).hostname or '').lower()
            except ValueError:
                domains[raw_url] = ''
        domain = domains[raw_url]
        if not domain:
            continue
        index = bisect.bisect_right(starts, ts+60)-1
        while index >= 0 and running[index] >= ts:
            if starts[index]-60 <= ts <= spans[index][2]:
                rows.append((spans[index][0], browser, domain, ts))
            index -= 1
    with store.writer(vault) as db:
        before = db.total_changes
        db.executemany('INSERT OR IGNORE INTO inferred_domains(span_id,browser,domain,visit_ts,confidence) VALUES(?,?,?,?,\'inferred\')', rows)
        count = db.total_changes-before
        db.execute('INSERT INTO pulse_state VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (watermark_key, str(max(0, newest-3600))))
    return count


def browser_paths(home=None):
    home = Path.home() if home is None else Path(home)
    library = home/'Library'
    return [('firefox', p) for p in (library/'Application Support/Firefox/Profiles').glob('*/places.sqlite')] + [
        ('chrome', p) for p in (library/'Application Support/Google/Chrome').glob('*/History')] + [
        ('safari', library/'Safari/History.db')]


LOBBY_BUNDLES = ('leagueclientux', 'leagueclient', 'riotclientservices')
# ADR-0028: most Deep study happens in AI threads (T3 Code, Claude). They are
# Deep by default and become Build only when repo/tool edits overlap the span.
AI_DEEP_BUNDLES = {
    'com.anthropic.claudefordesktop',
    'com.openai.codex',
    'com.openai.chat',
    'com.google.antigravity',
    'com.google.antigravity-ide',
}
BUILD_BUNDLES = {'com.microsoft.VSCode', 'com.todesktop.230313mzl4w4u92',
                 'com.apple.Terminal', 'com.googlecode.iterm2', 'com.mitchellh.ghostty', 'dev.warp.Warp-Stable',
                 'dev.zed.Zed', 'com.apple.dt.Xcode'}


def is_game(bundle_id, app_name, category, process_paths, config):
    # Lobby clients do not prove active play. Judge the bundle id first: on
    # macOS LeagueClientUx reports app_name == "League of Legends".
    if any(k in bundle_id.lower() for k in LOBBY_BUNDLES) or 'leagueclientux' in app_name.lower():
        return False
    identities = (bundle_id+' '+app_name).lower()
    configured = config.get('game_bundles', [])
    return (category == 'public.app-category.games' or bundle_id in configured
            or any(k in identities for k in ('leagueoflegends', 'riotclient', 'riot client', 'epicgameslauncher', 'epic games launcher', 'com.valvesoftware.steam', 'steam.app', 'com.boosteroid.macclient', 'boosteroid'))
            or any(any(k in p.lower() for k in ('steamapps/', '/steam.app/', '/epic games/', '/epic games launcher.app/', '/leagueoflegends', 'boosteroid')) for p in process_paths))


def classify(bundle_id, game, config):
    """Inferred container label: configured > game > browser > ai_deep > build > learning_adjacent > comms."""
    configured = config.get('bundle_categories', {}).get(bundle_id)
    if configured is not None:
        return configured
    if game:
        return 'game'
    if any(bundle_id in bundles for bundles in BUNDLES.values()):
        return 'browser'
    if bundle_id in AI_DEEP_BUNDLES or bundle_id.startswith('com.t3tools.'):
        return 'ai_deep'
    if bundle_id in BUILD_BUNDLES or bundle_id.startswith('com.jetbrains.'):
        return 'build'
    if bundle_id == 'md.obsidian':
        return 'learning_adjacent'
    lower = bundle_id.lower()
    return 'comms' if ('telegram' in lower or 'whatsapp' in lower) else 'other'


def command(args):
    return subprocess.run(args, capture_output=True, text=True, check=True, timeout=20).stdout


def hid_idle_seconds():
    """Seconds since the last HID event. Absolute path: launchd's PATH lacks /usr/sbin."""
    match = re.search(r'"HIDIdleTime"\s*=\s*(\d+)', command(['/usr/sbin/ioreg', '-c', 'IOHIDSystem']))
    if not match:
        raise RuntimeError('HIDIdleTime unavailable; refusing to count unknown idle as activity')
    return int(match[1])/1e9


def process_table():
    """pid -> (ppid, command) from ps; `/bin/ps` so a minimal launchd PATH is enough."""
    processes = {}
    for line in command(['/bin/ps', '-axo', 'pid=,ppid=,comm=']).splitlines():
        parts = line.strip().split(None, 2)
        if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
            processes[int(parts[0])] = (int(parts[1]), parts[2])
    return processes


try:
    import objc as _objc  # noqa: F401 - register PyObjC once outside patch.dict(sys.modules)
except ImportError:
    _objc = None


def _autorelease_pool():
    if 'objc' in sys.modules:
        mod = sys.modules['objc']
        return contextlib.nullcontext() if mod is None else getattr(mod, 'autorelease_pool', contextlib.nullcontext)()
    try:
        import objc
    except ImportError:
        return contextlib.nullcontext()
    return getattr(objc, 'autorelease_pool', contextlib.nullcontext)()


# NSWorkspace.frontmostApplication() is a cached property. AppKit refreshes it
# only when the calling thread's run loop delivers workspace activation events.
# A daemon sleeping in threading.Event.wait never runs one, so it reported the
# app frontmost at launch for the life of the process (2026-11-14: 14.5 h of
# Spotify over T3 Code and Obsidian). Run the loop briefly before every read.
RUN_LOOP_PUMP_SECONDS = 0.05


def sample(config):
    """Frontmost metadata and idle duration only. ps is used for process ancestry.

    Call from the main thread: activation events reach the main run loop.
    """
    if threading.current_thread() is not threading.main_thread():
        raise RuntimeError('frontmost sampling must run on the main thread')
    # AppKit is optional (macOS-only); no model/package installation happens in this adapter.
    try:
        from AppKit import NSDate, NSRunLoop, NSWorkspace
    except ImportError:
        raise
    with _autorelease_pool():
        NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(RUN_LOOP_PUMP_SECONDS))
        app = NSWorkspace.sharedWorkspace().frontmostApplication()
        bundle = str(app.bundleIdentifier() or '')
        name = str(app.localizedName() or bundle)
        url = app.bundleURL()
        category = ''
        if url:
            info = Path(str(url.path()))/'Contents/Info.plist'
            if info.is_file():
                with info.open('rb') as handle:
                    category = plistlib.load(handle).get('LSApplicationCategoryType', '')
        pid = int(app.processIdentifier())
    idle = hid_idle_seconds()
    # Follow foreground process ancestors, not every unrelated background game.
    processes = process_table()
    paths = []
    seen = set()
    while pid in processes and pid not in seen:
        seen.add(pid)
        pid, path = processes[pid]
        paths.append(path)
    game = is_game(bundle, name, category, paths, config)
    kind = classify(bundle, game, config)
    return {'bundle_id':bundle, 'app_name':name, 'hid_idle_seconds':idle, 'category':kind, 'is_game':game}
