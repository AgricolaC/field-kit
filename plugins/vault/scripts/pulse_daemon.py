#!/usr/bin/env python3
"""Pulse writer/runtime and explicit GUI LaunchAgent tooling. Never blocks apps.

init and run are schema writers. plist merely renders; install writes a plist
but does not bootstrap it. No command contacts Keychain/Telegram except run.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import logging
import logging.handlers
import os
import plistlib
import shutil
import signal
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path

import pulse_sources as sources
import pulse_store as store
import vault_root

DEFAULTS = {'first_nudge_minutes':90, 'repeat_nudge_minutes':45, 'game_break_seconds':600,
            'idle_seconds':300, 'chat_ids':[], 'bundle_categories':{}, 'game_bundles':[]}


class Sampler:
    def __init__(self, vault, idle_seconds=300):
        self.vault = Path(vault)
        self.idle_seconds = int(idle_seconds)
        self.current = None
        self.last_tick = None
        self._day_cache = None
        # A restarted daemon must not count time since its last heartbeat.
        with store.writer(vault) as db:
            db.execute("UPDATE heartbeat_spans SET closed_reason='shutdown' WHERE closed_reason='open'")

    def close(self, reason='shutdown', end_ts=None):
        if self.current is not None:
            with store.writer(self.vault) as db:
                if end_ts is not None:
                    db.execute('UPDATE heartbeat_spans SET ended_ts=MAX(started_ts,MIN(ended_ts,?)),active_seconds=MIN(active_seconds,MAX(0,?-started_ts)) WHERE id=?',(end_ts,end_ts,self.current))
                db.execute('UPDATE heartbeat_spans SET closed_reason=? WHERE id=?',(reason,self.current))
        self.current = None

    def _waking_day(self, timestamp):
        """Cache the active Waking Day; new wake events or a minute of age refresh it.

        The refresh interval lets a UserWake that qualifies only after activity
        accumulates (first 10 minutes) take effect without a per-tick query.
        """
        stamp = store.boundary_stamp(self.vault)
        cache = self._day_cache
        if cache and cache['stamp'] == stamp and cache['ts'] <= timestamp < cache['ts']+60:
            return cache['day']
        day = store.waking_day(self.vault,timestamp)
        self._day_cache = {'stamp':stamp,'ts':timestamp,'day':day}
        return day

    def tick(self, timestamp, bundle_id, app_name, hid_idle_seconds, category='other', is_game=False):
        if self.last_tick is not None and (timestamp-self.last_tick > 90 or timestamp < self.last_tick):
            self.close('sleep')
        self.last_tick = timestamp
        if hid_idle_seconds > self.idle_seconds:
            self.close('idle', int(timestamp-hid_idle_seconds))
            return
        day = self._waking_day(timestamp)
        with store.existing(store.db_path(self.vault)) as db:
            row = db.execute('SELECT * FROM heartbeat_spans WHERE id=?',(self.current,)).fetchone() if self.current else None
        if row and (row['bundle_id'] != bundle_id or row['waking_day'] != day or row['is_game'] != bool(is_game)):
            # Attribute the interval since the last tick to the previous app.
            with store.writer(self.vault) as db:
                db.execute('UPDATE heartbeat_spans SET active_seconds=active_seconds+?,ended_ts=? WHERE id=?',(max(0,timestamp-row['ended_ts']),timestamp,self.current))
            self.close('app_switch')
            row = None
        with store.writer(self.vault) as db:
            if row:
                db.execute('UPDATE heartbeat_spans SET active_seconds=active_seconds+?,ended_ts=? WHERE id=?',(max(0,timestamp-row['ended_ts']),timestamp,self.current))
            else:
                self.current = db.execute('INSERT INTO heartbeat_spans(bundle_id,app_name,category,is_game,started_ts,ended_ts,active_seconds,waking_day,closed_reason) VALUES(?,?,?,?,?,?,0,?,\'open\')',
                                          (bundle_id,app_name,category,int(is_game),timestamp,timestamp,day)).lastrowid


def notify(text):
    script = 'on run argv\ndisplay notification (item 1 of argv) with title "Pulse"\nend run'
    subprocess.run(['osascript','-e',script,text], capture_output=True, timeout=10, check=False)


def _academic(item):
    domain = str(item.get('domain', '')).lower()
    return item.get('rel_path', '').startswith('30_Academic Operations/') or 'academic' in domain or 'standardized-testing' in domain


def horizon_line(items):
    """One line naming the item that matters most: pursuit, event, date.

    Academic/exam items (GRE seat, ECAI delivery, ...) outrank personal chores;
    within a tier the most overdue, then the nearest, item wins. Never a tie
    broken by whichever pursuit happened to be scanned first.
    """
    if not items:
        return 'No booked horizon item.'
    item = min(items, key=lambda i: (0 if _academic(i) else 1, i['days_remaining'], i.get('title', ''), i.get('event', '')))
    flag = ', overdue' if item.get('is_overdue') else ''
    if item.get('event'):
        return f"{item['title']}: {item['event']} ({item['date']}{flag})"
    return f"{item['title']}: {item['target_date']}{' (overdue)' if item.get('is_overdue') else ''}"


def nudge(vault, timestamp, deliver, config=None):
    """Bounded per-tick queries on today's rows only; never a table reload."""
    config = {**DEFAULTS, **(config or {})}
    day = store.waking_day(vault,timestamp)
    with store.existing(store.db_path(vault)) as db:
        if db is None:
            return False
        games = [dict(r) for r in db.execute('SELECT started_ts,ended_ts,active_seconds,bundle_id FROM heartbeat_spans WHERE waking_day=? AND is_game=1 AND started_ts<=? ORDER BY started_ts',(day,timestamp))]
        session = []
        for s in games:
            if session and s['started_ts']-session[-1]['ended_ts'] >= config['game_break_seconds']:
                session = []
            session.append(s)
        if not session or timestamp-session[-1]['ended_ts'] >= config['game_break_seconds']:
            return False
        prior = [r[0] for r in db.execute('SELECT game_session_minutes FROM nudge_events WHERE waking_day=? AND nudge_ts>=? AND nudge_ts<=?',(day,session[0]['started_ts'],timestamp))]
        rest = db.execute("SELECT 1 FROM point_events WHERE waking_day=? AND event_kind='rest_declared' LIMIT 1",(day,)).fetchone() is not None
    seconds = sum(min(s['active_seconds'],max(0,min(s['ended_ts'],timestamp)-s['started_ts'])) for s in session)
    minutes = seconds // 60
    threshold = config['first_nudge_minutes'] if not prior else max(prior)+config['repeat_nudge_minutes']
    if minutes < threshold:
        return False
    if not rest:
        from horizon import scan_horizon
        horizon = scan_horizon(Path(vault),reference_date=dt.datetime.fromtimestamp(timestamp).date())
        deliver(f"Active play: {minutes} minutes.\n{horizon_line(horizon['deadlines']+horizon['milestones'])}")
    with store.writer(vault) as db:
        db.execute('INSERT INTO nudge_events(nudge_ts,waking_day,game_session_minutes,matched_process,suppressed_reason) VALUES(?,?,?,?,?)',
                   (timestamp,day,minutes,session[-1]['bundle_id'],'rest_declaration' if rest else None))
    return not rest


def refresh_horizon(vault, day):
    """Rewrite horizon.json and the Atlas block for Waking Day `day`; idempotent.

    Only the text between the LIFE_HQ markers can change, written under the
    journal lock with a compare-before-replace; nothing is written when the
    rendered result is identical.
    """
    import day_boundary
    import pursuit_horizon
    reference = dt.date.fromisoformat(day)
    result = {'horizon_json': pursuit_horizon.write_horizon_json(Path(vault), reference)}
    atlas = Path(vault)/'00_Life_Atlas.md'
    if not atlas.is_file():
        result['atlas'] = 'skipped'
        return result
    block = day_boundary.DayBoundaryEngine.render_atlas_block(Path(vault), reference)['block']
    outcome = []
    def transform(text):
        spliced = day_boundary.DayBoundaryEngine.splice_atlas_block(text, block)
        outcome.append('warning' if spliced is None else ('unchanged' if spliced == text else 'synced'))
        return spliced
    store.update_note(vault, atlas, transform)
    result['atlas'] = outcome[-1]
    return result


class HorizonRefresher:
    """Refreshes the horizon once per Waking Day; a failure retries, never raises."""

    def __init__(self, vault, run=None, retry_seconds=600):
        self.vault = vault
        self.run = run or (lambda day: refresh_horizon(vault, day))
        self.retry_seconds = retry_seconds
        self._last_attempt = None

    def tick(self, day, now):
        if store.state(self.vault, 'horizon_day') == day:
            return None
        if self._last_attempt is not None and now-self._last_attempt < self.retry_seconds:
            return None
        self._last_attempt = now
        try:
            result = self.run(day)
        except Exception as error:
            print('Pulse horizon refresh unavailable: '+type(error).__name__,file=sys.stderr)
            return None
        if result.get('atlas') == 'warning':
            print('Pulse: Atlas LIFE_HQ markers missing, inverted, or duplicate; block untouched.',file=sys.stderr)
        store.state(self.vault, 'horizon_day', day)
        self._last_attempt = None
        return result


def catch_up(vault, config, bot):
    """Startup/wake jobs. External failures are explicit; no automatic repairs."""
    report = {'limitations':[]}
    try:
        proc = subprocess.run(['pmset','-g','log'], capture_output=True, text=True, timeout=30, check=True)
        store.power(vault, sources.parse_pmset(proc.stdout))
    except (OSError,subprocess.SubprocessError) as error:
        report['limitations'].append('pmset unavailable: '+type(error).__name__)
    if bot:
        try:
            bot.poll()
        except Exception as error:
            # Network exception text may include the bot token: never log it.
            report['limitations'].append('Telegram unavailable: '+type(error).__name__)
    for browser,path in sources.browser_paths():
        if path.is_file():
            try:
                sources.attribute_browser(vault,browser,path)
            except (OSError,sqlite3.Error):
                report['limitations'].append(f'{browser} history unavailable')
    env = {**os.environ,'VAULT_ROOT':str(vault)}
    commands = {'telemetry':[sys.executable,str(Path(__file__).with_name('telemetry_sync.py')),'--sync','--vault',str(vault)]}
    kit = config.get('field_kit_root')
    if not kit:
        registry = Path.home()/'.codex/field-kit.json'
        if registry.is_file():
            kit = json.loads(registry.read_text()).get('root')
        elif (Path(__file__).resolve().parents[3]/'bin/sync-vault-scripts').is_file():
            kit = str(Path(__file__).resolve().parents[3])
    if kit:
        commands['parity'] = [str(Path(kit)/'bin/sync-vault-scripts'),'--check']
    else:
        report['limitations'].append('field_kit_root required for on-wake projection parity check')
    for name, command in commands.items():
        try:
            result = subprocess.run(command,env=env,capture_output=True,text=True,timeout=120,check=False)
            report[name] = result.returncode
            if name == 'parity' and result.returncode:
                notify('Vault script parity drift detected; run sync-vault-scripts --check.')
        except (OSError,subprocess.SubprocessError) as error:
            report['limitations'].append(name+' unavailable: '+type(error).__name__)
    store.state(vault,'last_catch_up',json.dumps(report))
    return report


class RotatingStream:
    """File-like stderr/stdout replacement writing to a size-bounded rotating log."""
    encoding = 'utf-8'

    def __init__(self, path, max_bytes=2*1024*1024, backups=2):
        self._handler = logging.handlers.RotatingFileHandler(path, maxBytes=max_bytes, backupCount=backups, encoding='utf-8')
        # Local time on every line, or errors cannot be matched to sleep/wake.
        self._handler.setFormatter(logging.Formatter('%(asctime)s %(message)s', '%Y-%m-%d %H:%M:%S'))
        self._buffer = ''
        self._lock = threading.Lock()

    def _emit(self, line):
        self._handler.emit(logging.makeLogRecord({'msg': line}))

    def write(self, text):
        with self._lock:
            self._buffer += text
            while '\n' in self._buffer:
                line, self._buffer = self._buffer.split('\n', 1)
                self._emit(line)
        return len(text)

    def flush(self):
        with self._lock:
            if self._buffer:
                self._emit(self._buffer)
                self._buffer = ''
            self._handler.flush()

    def isatty(self):
        return False

    def close(self):
        self.flush()
        self._handler.close()


def install_logging(vault, max_bytes=2*1024*1024):
    """Route diagnostics to `.understory/logs/pulse.log` (2 MB x 2 backups)."""
    logs = Path(vault)/'.understory/logs'
    logs.mkdir(parents=True, exist_ok=True)
    stream = RotatingStream(logs/'pulse.log', max_bytes=max_bytes)
    sys.stdout = sys.stderr = stream
    return stream


def rotate_launchd_logs(vault, max_bytes=2*1024*1024):
    """launchd keeps its redirect files open and never rotates them: copy aside, truncate."""
    logs = Path(vault)/'.understory/logs'
    for name in ('pulse.out.log', 'pulse.err.log'):
        path = logs/name
        try:
            if path.is_file() and path.stat().st_size > max_bytes:
                older = logs/(name+'.2')
                newer = logs/(name+'.1')
                if newer.exists():
                    shutil.copyfile(newer, older)
                shutil.copyfile(path, newer)
                with path.open('r+b') as handle:
                    handle.truncate(0)
        except OSError:
            pass  # rotation is best effort; never stop the sampler


def launchagent(vault, python=sys.executable, *, config=None):
    args = [str(python), str(Path(vault)/'.understory/scripts/pulse_daemon.py'),'run','--vault',str(Path(vault).resolve())]
    if config:
        args += ['--config',str(Path(config).resolve())]
    template = Path(__file__).parent/'templates/com.berkcalisir.fieldkit.pulse.plist'
    payload = plistlib.loads(template.read_bytes())
    payload['ProgramArguments'] = args
    logs = Path(vault).resolve()/'.understory/logs'
    payload['StandardOutPath'] = str(logs/'pulse.out.log')
    payload['StandardErrorPath'] = str(logs/'pulse.err.log')
    return plistlib.dumps(payload)



def retry_delay(error, failures):
    """Seconds to wait after `failures` consecutive maintenance errors.

    A network error (timeout, reset, 5xx, 429) retries after 2 s, doubling to
    30 s, so a long poll killed by sleep or a dropped connection costs seconds,
    not a fixed 30 s on top of the 40 s read timeout. Other errors wait 30 s.
    """
    from pulse_telegram import is_transient
    return min(30, 2**failures) if is_transient(error) else 30


def maintenance(vault, config, bot, stop, wake):
    """Catch-up after start or wake, otherwise the Telegram long poll."""
    if bot:
        try:
            bot.controls()
        except Exception:
            print('Pulse: Telegram controls unavailable; retry on restart.',file=sys.stderr)
    failures = 0
    while not stop.is_set():
        try:
            if wake.is_set():
                wake.clear()
                catch_up(vault,config,bot)
            elif bot:
                bot.poll()
            else:
                stop.wait(30)
            failures = 0
        except Exception as error:
            failures += 1
            delay = retry_delay(error, failures)
            print(f'Pulse maintenance unavailable: {type(error).__name__}; retry in {delay}s',file=sys.stderr)
            stop.wait(delay)


def run(vault, config):
    """One process lock; heartbeat never waits on HTTP, Whisper, or catch-up jobs."""
    from pulse_telegram import Telegram, HTTPTransport, keychain_token
    store.initialize(vault)
    (Path(vault)/'.understory/logs').mkdir(parents=True, exist_ok=True)
    rotate_launchd_logs(vault)
    original_streams = (sys.stdout, sys.stderr)
    log_stream = install_logging(vault)
    try:
        _run(vault, config, Telegram, HTTPTransport, keychain_token)
    finally:
        sys.stdout, sys.stderr = original_streams
        log_stream.close()


def _run(vault, config, Telegram, HTTPTransport, keychain_token):
    with (Path(vault)/'.understory/pulse.lock').open('w') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('Pulse is already running')
        sampler = Sampler(vault, idle_seconds=config.get('idle_seconds', 300))
        stop = threading.Event()
        wake = threading.Event()
        wake.set()
        token = keychain_token() if config['chat_ids'] else None
        bot = Telegram(vault,config['chat_ids'],HTTPTransport(token)) if token else None
        if config['chat_ids'] and not token:
            print('Pulse: Keychain token absent; Telegram disabled.',file=sys.stderr)
        worker = threading.Thread(target=maintenance,args=(vault,config,bot,stop,wake),daemon=True)
        worker.start()
        def shutdown(*_): stop.set()
        for sig in (signal.SIGINT,signal.SIGTERM):
            signal.signal(sig,shutdown)
        last = None
        last_rotation = time.time()
        refresher = HorizonRefresher(vault)
        def deliver(text):
            try:
                notify(text)
            except (OSError,subprocess.SubprocessError):
                print('Pulse: local notification unavailable',file=sys.stderr)
            if bot:
                # Notification HTTP is bounded but must not delay heartbeats.
                threading.Thread(target=send, args=(text,),daemon=True).start()
        def send(text):
            try:
                bot.send(text)
            except Exception:
                print('Pulse: Telegram nudge unavailable',file=sys.stderr)
        try:
            while not stop.is_set():
                started = time.monotonic()
                now = int(time.time())
                if last is not None and now-last > 120:
                    wake.set()
                last = now
                if now-last_rotation > 3600:
                    rotate_launchd_logs(vault)
                    last_rotation = now
                try:
                    sampler.tick(now,**sources.sample(config))
                    nudge(vault,now,deliver,config)
                    refresher.tick(sampler._waking_day(now),now)
                except (ImportError,OSError,RuntimeError,subprocess.SubprocessError) as error:
                    sampler.close('shutdown')
                    print('Pulse sampling unavailable: '+type(error).__name__,file=sys.stderr)
                stop.wait(max(0,30-(time.monotonic()-started)))
        finally:
            sampler.close('shutdown')
            stop.set()
            worker.join(timeout=2)


def relabel_report(vault, *, apply=False, sample=5):
    """Recompute stored Waking Days; dry run unless `apply`. Counts plus samples."""
    changes = store.relabel_waking_days(vault, apply=apply)
    return {'dry_run': not apply,
            'changes': {table: len(rows) for table, rows in changes.items()},
            'samples': {table: [{'id': i, 'from': old, 'to': new} for i, old, new in rows[:sample]] for table, rows in changes.items() if rows}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('init','run','plist','install','uninstall','status','relabel'))
    parser.add_argument('--vault',required=True)
    parser.add_argument('--config',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--python',default=sys.executable)
    parser.add_argument('--apply',action='store_true',help='relabel: write the changes (default is a dry run)')
    parser.add_argument('--json',action='store_true')
    args = parser.parse_args(argv)
    vault = vault_root.require(explicit=args.vault)
    if args.command == 'init':
        store.initialize(vault)
        (vault/'.understory/logs').mkdir(parents=True, exist_ok=True)  # launchd will not create it
    elif args.command == 'run':
        path = args.config or vault/'.understory/pulse_config.json'
        config = {**DEFAULTS,**(json.loads(path.read_text()) if path.is_file() else {})}
        if config['first_nudge_minutes'] <= 0 or config['repeat_nudge_minutes'] <= 0 or config['idle_seconds'] <= 0:
            raise ValueError('Nudge and idle intervals must be positive')
        run(vault,config)
    elif args.command in ('plist','install'):
        data = launchagent(vault,args.python,config=args.config)
        output = args.output
        if args.command == 'install' and output is None:
            output = Path.home()/'Library/LaunchAgents/com.berkcalisir.fieldkit.pulse.plist'
        if output:
            output.parent.mkdir(parents=True,exist_ok=True)
            output.write_bytes(data)
            print(str(output))
        else:
            print(data.decode(),end='')
    elif args.command == 'relabel':
        report = relabel_report(vault, apply=args.apply)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(('Applied' if args.apply else 'Dry run: would change')+' '+', '.join(f'{table} {count}' for table, count in report['changes'].items()))
            for table, rows in report['samples'].items():
                for row in rows:
                    print(f"  {table}#{row['id']}: {row['from']} -> {row['to']}")
            if not args.apply and any(report['changes'].values()):
                print('Re-run with --apply to write.')
    elif args.command == 'uninstall':
        # Caller must bootout a running agent explicitly; never touch launchctl here.
        (args.output or Path.home()/'Library/LaunchAgents/com.berkcalisir.fieldkit.pulse.plist').unlink(missing_ok=True)
    else:
        print(json.dumps({'store_exists':store.db_path(vault).is_file(),'last_catch_up':store.state(vault,'last_catch_up')},ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
