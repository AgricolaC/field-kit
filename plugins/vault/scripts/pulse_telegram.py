"""Allowlisted Telegram ingest with durable retries and local-only transcription."""
from __future__ import annotations

import datetime as dt
import http.client
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPSHandler, Request, build_opener

import pulse_store as store

MAX_ATTEMPTS = 3            # non-transient failures per update before quarantine
MAX_TRANSIENT_ATTEMPTS = 100  # network/5xx/429/timeouts: explicit safety cap, separate budget
CONNECT_TIMEOUT = 5         # per address; a TCP handshake to api.telegram.org takes ~0.05 s
READ_TIMEOUT = 40           # getUpdates holds the request open for up to 25 s


class TelegramError(RuntimeError):
    """Telegram API failure. 4xx (except 429) is a permanent client error."""

    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code

    @property
    def permanent(self):
        return self.code is not None and 400 <= self.code < 500 and self.code != 429


def is_transient(error):
    """Network drops, timeouts, 5xx and 429 say nothing about the update itself."""
    if isinstance(error, TelegramError):
        return error.code is None or error.code >= 500 or error.code == 429
    return isinstance(error, (OSError, TimeoutError, subprocess.TimeoutExpired))


class TranscriptionUnavailable(RuntimeError):
    """Local Whisper tooling is not installed; retried only after a restart."""


# Keyboard rows: day boundaries and work first, then food and count taps.
KEYBOARD = (('Awake', 'Sleep'), ('Hard work start', 'Done'), ('Off the rails', 'Joint'),
            ('Meal', 'Snack'), ('Water', 'Supplements', 'Brush'), ('Skin care', 'Push-ups', 'Squats'), ('Ready tomorrow',))
KIND_LABELS = {'awake': 'Awake', 'sleep': 'Sleep', 'hard_work_start': 'Hard work start', 'off_the_rails': 'Off the rails',
               'done': 'Done', 'joint': 'Joint', 'meal': 'Meal', 'snack': 'Snack', 'water': 'Water', 'supplements': 'Supplements', 'brush': 'Brush',
               'skin_care': 'Skin care', 'pushup_set': 'Push-ups', 'squat_set': 'Squats', 'ready_tomorrow': 'Ready tomorrow'}
BUTTONS = {label: kind for kind, label in KIND_LABELS.items()}
assert sorted(BUTTONS) == sorted(label for row in KEYBOARD for label in row)
HELP_TEXT = (
    "Buttons: Awake, Sleep, Hard work start, Done, Off the rails, Joint,\n"
    "Meal, Snack, Water, Supplements, Brush, Skin care, Push-ups, Squats, Ready tomorrow\n"
    "Sleep means phone down, lights out. Awake means out of bed.\n"
    "Meal = real food (health Axis 2: protein plus a whole carbohydrate or vegetables); Snack = anything else eaten.\n"
    "One tap: Water = 500 mL, Brush = 2 min, Skin care = one AM or PM routine,\n"
    "Supplements = the full daily stack, Push-ups = 10 reps, Squats = 15 reps.\n"
    "Retroactive commands (HH:MM or YYYY-MM-DD HH:MM):\n"
    "• slept 02:40 woke 10:15 (the night in one message)\n"
    "• sleep 23:50 | slept 02:40 (a time later than now means last night)\n"
    "• awake 08:15 | woke 08:15 | /awake 08:15\n"
    "• hard work start 09:00 | work start 09:00\n"
    "• done 11:30 | /done 11:30\n"
    "• off the rails 14:00 | /off_the_rails 14:00\n"
    "• joint 22:15 | /joint 22:15\n"
    "• meal 13:10 | snack 16:30 | /meal 13:10 | /snack 16:30\n"
    "• ready tomorrow 21:40 | /ready_tomorrow 21:40\n"
    "• water 14:00 | brush 23:10 | skin care 08:40 | supplements 13:00 | push-ups 18:00 | squats 18:05\n"
    "• work 09:00-11:30 | /work 2026-11-13 09:00-11:30 | hard work 09:00 to 11:30\n"
    "• /undo removes the last event you logged here\n"
    "Any other text is saved as a note on today's journal. /undo does not remove notes."
)
_DATE_RE = r'\d{4}-\d{2}-\d{2}'
_TIME_RE = r'\d{1,2}:\d{2}'
_TS_RE = rf'(?:{_DATE_RE}[Tt\s]+)?{_TIME_RE}'
_SINGLE_CMDS = (
    (re.compile(r'^hard[\s_-]+work[\s_-]+start(?:\s+(.*))?$', re.IGNORECASE), 'hard_work_start'),
    (re.compile(r'^work[\s_-]+start(?:\s+(.*))?$', re.IGNORECASE), 'hard_work_start'),
    (re.compile(r'^off[\s_-]+the[\s_-]+rails(?:\s+(.*))?$', re.IGNORECASE), 'off_the_rails'),
    (re.compile(r'^(?:awake|woke(?:[\s_-]+up)?)(?:\s+(.*))?$', re.IGNORECASE), 'awake'),
    (re.compile(r'^(?:sleep|slept|asleep)(?:\s+(.*))?$', re.IGNORECASE), 'sleep'),
    (re.compile(r'^done(?:\s+(.*))?$', re.IGNORECASE), 'done'),
    (re.compile(r'^joint(?:\s+(.*))?$', re.IGNORECASE), 'joint'),
    (re.compile(r'^meal(?:\s+(.*))?$', re.IGNORECASE), 'meal'),
    (re.compile(r'^snack(?:\s+(.*))?$', re.IGNORECASE), 'snack'),
    (re.compile(r'^ready[\s_-]+tomorrow(?:\s+(.*))?$', re.IGNORECASE), 'ready_tomorrow'),
    (re.compile(r'^water(?:\s+(.*))?$', re.IGNORECASE), 'water'),
    (re.compile(r'^supplements?(?:\s+(.*))?$', re.IGNORECASE), 'supplements'),
    (re.compile(r'^brush(?:ed)?(?:\s+(.*))?$', re.IGNORECASE), 'brush'),
    (re.compile(r'^skin[\s_-]*care(?:\s+(.*))?$', re.IGNORECASE), 'skin_care'),
    (re.compile(r'^push[\s_-]*ups?(?:\s+(.*))?$', re.IGNORECASE), 'pushup_set'),
    (re.compile(r'^squats?(?:\s+(.*))?$', re.IGNORECASE), 'squat_set'),
)
_SPAN_CMD = re.compile(r'^(?:hard[\s_-]+work|work)(?:\s+(.*))?$', re.IGNORECASE)
_SPAN_ARG = re.compile(rf'^({_TS_RE})\s*(?:[-–—]|\s+to\s+|\s+)\s*({_TS_RE})$', re.IGNORECASE)
_NIGHT_CMD = re.compile(rf'^(?:slept|sleep)\s+(?:at\s+)?({_TS_RE})\s*(?:,|;|and)?\s*(?:woke|wake|awake)(?:\s+up)?\s+(?:at\s+)?({_TS_RE})$',
                        re.IGNORECASE)
MAX_NIGHT_SECONDS = 18 * 3600


def _sleep_ts(arg, default_date, before):
    """A clock-only Sleep later than `before` means the evening of the previous day."""
    ts = store.parse_timestamp(arg, default_date=default_date, allow_unix=False)
    if ts >= before and not re.match(_DATE_RE, arg):
        ts = store.parse_timestamp(arg, default_date=default_date - dt.timedelta(days=1), allow_unix=False)
    return ts


def parse_retro_command(text, message_ts):
    """Parse explicit retroactive point/span text or /help /start commands.

    Returns ('help', None), ('undo', None), ('point', (kind, ts)),
    ('span', (start_ts, end_ts)), ('night', (sleep_ts, wake_ts)), or None for
    non-command prose. Raises ValueError on malformed recognized commands.
    """
    raw = str(text or '').strip()
    if not raw:
        return None
    had_slash = raw.startswith('/')
    body = raw[1:].strip() if had_slash else raw
    if had_slash and body:
        parts = body.split(None, 1)
        cmd = parts[0].split('@', 1)[0]
        body = cmd if len(parts) == 1 else f'{cmd} {parts[1]}'
        if cmd.lower() in ('help', 'start'):
            return ('help', None)
    if body.lower() == 'undo':
        return ('undo', None)
    msg_date = dt.datetime.fromtimestamp(message_ts).date()
    m = _NIGHT_CMD.fullmatch(body)
    if m:
        wake_ts = store.parse_timestamp(m.group(2), default_date=msg_date, allow_unix=False)
        if wake_ts > message_ts + 60:
            raise ValueError('Future timestamps cannot be logged')
        sleep_ts = _sleep_ts(m.group(1), dt.datetime.fromtimestamp(wake_ts).date(), wake_ts)
        if not 0 < wake_ts - sleep_ts <= MAX_NIGHT_SECONDS:
            raise ValueError('Sleep must fall within 18 h before waking; log each separately')
        return ('night', (sleep_ts, wake_ts))
    for pattern, kind in _SINGLE_CMDS:
        m = pattern.fullmatch(body)
        if m:
            arg = re.sub(r'^at\s+', '', (m.group(1) or '').strip(), flags=re.IGNORECASE)
            if not had_slash and (not arg or not any(ch.isdigit() for ch in arg)):
                return None
            if not arg:
                raise ValueError(f'Missing time for {KIND_LABELS[kind]} (use HH:MM or YYYY-MM-DD HH:MM)')
            if kind == 'sleep':
                ts = _sleep_ts(arg, msg_date, message_ts + 61)
            else:
                ts = store.parse_timestamp(arg, default_date=msg_date, allow_unix=False)
            if ts > message_ts + 60:
                raise ValueError('Future timestamps cannot be logged')
            return ('point', (kind, ts))
    m = _SPAN_CMD.fullmatch(body)
    if m:
        arg = (m.group(1) or '').strip()
        if not had_slash and (not arg or not any(ch.isdigit() for ch in arg)):
            return None
        if not arg:
            raise ValueError('Missing time range (use e.g. work 09:00-11:30)')
        sm = _SPAN_ARG.fullmatch(arg)
        if not sm:
            raise ValueError('Invalid time range (use e.g. work 09:00-11:30 or work 2026-11-13 09:00-11:30)')
        start_ts = store.parse_timestamp(sm.group(1), default_date=msg_date, allow_unix=False)
        end_default = dt.datetime.fromtimestamp(start_ts).date()
        end_ts = store.parse_timestamp(sm.group(2), default_date=end_default, allow_unix=False)
        if start_ts > message_ts + 60 or end_ts > message_ts + 60:
            raise ValueError('Future timestamps cannot be logged')
        return ('span', (start_ts, end_ts))
    return None


def keychain_token():
    try:
        proc = subprocess.run(['security','find-generic-password','-s','fieldkit-telegram-bot','-w'], capture_output=True, text=True, timeout=10)
        return proc.stdout.strip() if proc.returncode == 0 and proc.stdout.strip() else None
    except (OSError, subprocess.SubprocessError):
        return None


def connect_ipv4_first(address, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, source_address=None):
    """socket.create_connection, but IPv4 first and CONNECT_TIMEOUT per address.

    Measured 2026-11-15 on the home network: 4/40 (curl) and 7/24 (Python) IPv6
    connections to api.telegram.org never completed, against 0/64 over IPv4.
    create_connection tries IPv6 first and waits the full read timeout before
    falling back, so about one poll in ten stalled 40 s without any log line.
    IPv6 stays as the fallback for IPv6-only networks. The socket keeps
    `timeout` for the TLS handshake and the long-poll read.
    """
    host, port = address
    candidates = sorted(socket.getaddrinfo(host, port, 0, socket.SOCK_STREAM), key=lambda info: info[0] != socket.AF_INET)
    error = None
    for family, kind, proto, _, sockaddr in candidates:
        sock = socket.socket(family, kind, proto)
        try:
            sock.settimeout(CONNECT_TIMEOUT)
            if source_address:
                sock.bind(source_address)
            sock.connect(sockaddr)
        except OSError as exc:
            sock.close()
            error = exc
            continue
        sock.settimeout(socket.getdefaulttimeout() if timeout is socket._GLOBAL_DEFAULT_TIMEOUT else timeout)
        return sock
    raise error if error is not None else OSError(f'no address for {host}')


class IPv4FirstHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # CPython's own seam for replacing socket.create_connection.
        self._create_connection = connect_ipv4_first


class IPv4FirstHTTPSHandler(HTTPSHandler):
    def https_open(self, req):
        return self.do_open(IPv4FirstHTTPSConnection, req, context=self._context)


# A subclass of HTTPSHandler replaces build_opener's default HTTPS handler.
OPENER = build_opener(IPv4FirstHTTPSHandler)


class HTTPTransport:
    def __init__(self, token):
        self._token = token

    def call(self, method, payload):
        request = Request(f'https://api.telegram.org/bot{self._token}/{method}', data=json.dumps(payload).encode(), headers={'Content-Type':'application/json'})
        try:
            with OPENER.open(request, timeout=READ_TIMEOUT) as response:
                data = json.load(response)
        except HTTPError as error:
            # Never chain: urllib messages for other failures may carry the URL.
            try:
                detail = json.load(error).get('description')
            except (ValueError, OSError):
                detail = None
            raise TelegramError(str(detail or f'HTTP {error.code}')[:200], error.code) from None
        if not data.get('ok'):
            raise TelegramError(str(data.get('description') or 'Telegram request failed')[:200], data.get('error_code'))
        return data['result']

    def download(self, path):
        with OPENER.open(f'https://api.telegram.org/file/bot{self._token}/{path}', timeout=READ_TIMEOUT) as response:
            return response.read()


_MLX_WORKER = (
    'import json, pathlib, sys, mlx_whisper; '
    "r = mlx_whisper.transcribe(sys.argv[1], path_or_hf_repo='mlx-community/whisper-large-v3-turbo', language=None); "
    "pathlib.Path(sys.argv[2]).write_text(json.dumps({'text': r['text'], 'language': r.get('language')}), encoding='utf-8')"
)


def transcribe_local(path):
    """large-v3-turbo, automatic language detection; never sends audio to an API."""
    if importlib.util.find_spec('mlx_whisper'):
        # Run in a one-shot child process so mlx_whisper's ~1.5 GB model cache
        # is freed by the OS as soon as the clip finishes transcribing.
        with tempfile.TemporaryDirectory(prefix='pulse-mlx-') as tmp:
            output = Path(tmp)/'transcript.json'
            subprocess.run([sys.executable, '-c', _MLX_WORKER, str(path), str(output)],
                           capture_output=True, text=True, check=True, timeout=600)
            result = json.loads(output.read_text(encoding='utf-8'))
            return result['text'].strip(), result.get('language')
    binary = shutil.which('whisper-cli')
    model = os.environ.get('FIELDKIT_WHISPER_MODEL')
    if binary and model and Path(model).is_file() and shutil.which('ffmpeg'):
        with tempfile.TemporaryDirectory(prefix='pulse-whisper-') as tmp:
            wav = Path(tmp)/'audio.wav'
            subprocess.run(['ffmpeg','-v','error','-i',str(path),'-ar','16000','-ac','1',str(wav)], capture_output=True, text=True, check=True, timeout=120)
            output = Path(tmp)/'transcript'
            subprocess.run([binary,'-m',model,'-f',str(wav),'-l','auto','-oj','-of',str(output)], capture_output=True, text=True, check=True, timeout=600)
            result = json.loads(output.with_suffix('.json').read_text())
            return ' '.join(r['text'] for r in result['transcription']).strip(), result.get('result',{}).get('language')
    missing = [name for name, found in (('mlx-whisper', False), ('whisper-cli', binary), ('ffmpeg', shutil.which('ffmpeg')),
                                         ('FIELDKIT_WHISPER_MODEL file', model and Path(model).is_file())) if not found]
    raise TranscriptionUnavailable('Local Whisper unavailable (missing '+', '.join(missing)+'); install mlx-whisper, or whisper-cli + ffmpeg with FIELDKIT_WHISPER_MODEL set to large-v3-turbo')


def audio_file(vault, relative):
    path = (Path(vault)/relative).resolve()
    root = (Path(vault)/'.understory/voice').resolve()
    if not path.is_relative_to(root) or path == root:
        raise ValueError('Audio must stay inside .understory/voice')
    return path


def log(message):
    # Diagnostics only: types, codes, and fixed reasons. Never a token or URL.
    print('Pulse: '+message, file=sys.stderr)


def _controls_signature():
    return '|'.join(','.join(row) for row in KEYBOARD)


def keyboard_rows():
    return [[{'text': label} for label in row] for row in KEYBOARD]


def _controls_markup():
    return {
        'keyboard': keyboard_rows(),
        'resize_keyboard': True,
        'is_persistent': True,
    }


class Telegram:
    def __init__(self, vault, chat_ids, transport, transcribe=transcribe_local):
        self.vault = Path(vault)
        self.chat_ids = {int(c) for c in chat_ids}
        self.transport = transport
        self.transcribe = transcribe
        self._unavailable = False  # per process: do not hammer a missing tool

    def controls(self, force=False):
        if self.transport is None:
            return
        sig = _controls_signature()
        markup = _controls_markup()
        for chat_id in sorted(self.chat_ids):
            key = f'controls_sent:{chat_id}'
            if not force and store.state(self.vault, key) == sig:
                continue
            self.transport.call('sendMessage', {'chat_id': chat_id, 'text': 'Point Events', 'reply_markup': markup})
            store.state(self.vault, key, sig)

    def send(self, text):
        for chat_id in self.chat_ids:
            self.transport.call('sendMessage', {'chat_id':chat_id, 'text':text})

    def poll(self):
        offset = int(store.state(self.vault,'telegram_offset') or 0)
        updates = self.transport.call('getUpdates', {'offset':offset, 'timeout':25, 'allowed_updates':['message']})
        return self.drain(updates, int(time.time()))

    def drain(self, updates, drained_ts):
        # Store every update in a durable inbox BEFORE processing chronological
        # events; an error/restart cannot acknowledge an unpersisted voice dump.
        with store.writer(self.vault) as db:
            for update in updates:
                uid = int(update['update_id'])
                db.execute('INSERT OR IGNORE INTO pulse_state(key,value) VALUES(?,?)', (f'inbox:{uid}', json.dumps(update)))
            if updates:
                offset = max(int(store.state(self.vault,'telegram_offset') or 0), max(int(u['update_id']) for u in updates)+1)
                db.execute("INSERT INTO pulse_state VALUES('telegram_offset',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(offset),))
        with store.existing(store.db_path(self.vault)) as db:
            pending = [(r[0],json.loads(r[1])) for r in db.execute("SELECT key,value FROM pulse_state WHERE key LIKE 'inbox:%'")]
        pending.sort(key=lambda pair: (pair[1].get('message',{}).get('date',drained_ts),pair[1]['update_id']))
        for key, update in pending:
            try:
                self._handle(update, drained_ts)
            except Exception as error:  # one bad update must never stall later taps and dumps
                if not self._failed(key, update, error):
                    continue
            uid = key.split(':',1)[1]
            with store.writer(self.vault) as db:
                db.execute('DELETE FROM pulse_state WHERE key IN (?,?,?)',(key,'inbox_failures:'+uid,'inbox_transient:'+uid))
        self.retry_voice()
        self.retry_notes()
        return len(pending)

    def _reply(self, chat_id, text, reply_markup=None):
        if self.transport is None:
            return False
        payload = {'chat_id': chat_id, 'text': text}
        if reply_markup is not None:
            payload['reply_markup'] = reply_markup
        self.transport.call('sendMessage', payload)
        return True

    def _handle(self, update, drained_ts):
        message = update.get('message') or {}
        chat_id = message.get('chat', {}).get('id')
        if type(chat_id) is not int or chat_id not in self.chat_ids:
            return
        label = message.get('text')
        if label in BUTTONS:
            kind, ts = BUTTONS[label], int(message['date'])
            day = store.point(self.vault, ts, kind, 'telegram_button', external_key=f"telegram:{update['update_id']}")
            if kind == 'ready_tomorrow':  # a deliberate gesture: confirm it landed
                self._reply(chat_id, f'Logged {KIND_LABELS[kind]} at {dt.datetime.fromtimestamp(ts).strftime("%H:%M")} (waking day {day}).')
        elif isinstance(label, str) and label.strip():
            msg_ts = int(message['date'])
            msg_date = dt.datetime.fromtimestamp(msg_ts).date()
            uid = update['update_id']
            try:
                parsed = parse_retro_command(label, msg_ts)
                if parsed is None:
                    self._note(message)
                else:
                    action, data = parsed
                    if action == 'help':
                        if self._reply(chat_id, HELP_TEXT, reply_markup=_controls_markup()):
                            store.state(self.vault, f'controls_sent:{chat_id}', _controls_signature())
                    elif action == 'undo':
                        removed = store.undo_last(self.vault, f'telegram:{uid}', self._frozen)
                        if removed:
                            stamps = ', '.join(f"{KIND_LABELS.get(r['event_kind'], r['event_kind'])} {self._stamp(r['event_ts'], msg_date)}" for r in removed)
                            self._reply(chat_id, f"Undid {stamps} (waking day {removed[0]['waking_day']}).")
                        else:
                            self._reply(chat_id, 'Nothing to undo.')
                    elif action == 'night':
                        sleep_ts, wake_ts = data
                        store.point(self.vault, sleep_ts, 'sleep', 'telegram_backfill', external_key=f'telegram:{uid}:sleep')
                        store.point(self.vault, wake_ts, 'awake', 'telegram_backfill', external_key=f'telegram:{uid}:wake')
                        hours = (wake_ts - sleep_ts) / 3600
                        self._reply(chat_id, f'Logged Sleep {self._stamp(sleep_ts, msg_date)} → Awake {self._stamp(wake_ts, msg_date)} ({hours:.1f} h).')
                    elif action == 'point':
                        kind, ts = data
                        day = store.point(self.vault, ts, kind, 'telegram_backfill', external_key=f'telegram:{uid}')
                        local = dt.datetime.fromtimestamp(ts)
                        stamp = local.strftime('%H:%M' if local.date() == msg_date else '%Y-%m-%d %H:%M')
                        self._reply(chat_id, f'Logged {KIND_LABELS[kind]} at {stamp} (waking day {day}).')
                    elif action == 'span':
                        start_ts, end_ts = data
                        day = store.validate_span(self.vault, start_ts, end_ts, max_ts=msg_ts + 60)
                        store.point(self.vault, start_ts, 'hard_work_start', 'telegram_backfill', external_key=f'telegram:{uid}:start')
                        store.point(self.vault, end_ts, 'done', 'telegram_backfill', external_key=f'telegram:{uid}:end')
                        s_local, e_local = dt.datetime.fromtimestamp(start_ts), dt.datetime.fromtimestamp(end_ts)
                        s_fmt = '%H:%M' if s_local.date() == msg_date else '%Y-%m-%d %H:%M'
                        e_fmt = '%H:%M' if e_local.date() == s_local.date() else '%Y-%m-%d %H:%M'
                        mins = (end_ts - start_ts) // 60
                        self._reply(chat_id, f'Logged off-PC work {s_local.strftime(s_fmt)}–{e_local.strftime(e_fmt)} ({mins} min, waking day {day}).')
            except ValueError as error:
                self._reply(chat_id, f'Could not log event: {error}')
        if message.get('voice'):
            self._voice(message, drained_ts)

    @staticmethod
    def _stamp(ts, msg_date):
        local = dt.datetime.fromtimestamp(ts)
        return local.strftime('%H:%M' if local.date() == msg_date else '%Y-%m-%d %H:%M')

    def _frozen(self, day):
        from frontmatter import parse_note_header
        note = self.vault/'40_Journal'/f'{day}.md'
        return note.is_file() and parse_note_header(note.read_text(encoding='utf-8')).frontmatter.get('status') == 'frozen'

    def _failed(self, key, update, error):
        """Record a failed update. True once quarantined (offset already past it).

        Transient errors (network, 5xx, 429, timeouts) count against their own
        generous cap and never burn the 3-attempt budget of non-transient ones.
        """
        uid = key.split(':',1)[1]
        transient = is_transient(error)
        counter = ('inbox_transient:' if transient else 'inbox_failures:')+uid
        limit = MAX_TRANSIENT_ATTEMPTS if transient else MAX_ATTEMPTS
        failures = int(store.state(self.vault,counter) or 0)+1
        reason = type(error).__name__ + (f': {error}' if isinstance(error, TelegramError) else '')
        if transient:
            reason += ' (transient)'
        if (isinstance(error, TelegramError) and error.permanent) or failures >= limit:
            if failures >= limit and transient:
                reason = f'transient failures exceeded {limit} attempts: '+reason
            store.state(self.vault,'quarantine:'+uid,json.dumps({'reason':reason,'attempts':failures,'ts':int(time.time()),'update':update}))
            log(f'update {uid} quarantined after {failures} attempt(s): {reason}. Ask the sender to re-send it.')
            return True
        store.state(self.vault,counter,failures)
        log(f'update {uid} failed (attempt {failures}/{limit}): {reason}')
        return False

    def _voice(self, message, drained_ts):
        mid = int(message['message_id'])
        if any(v['telegram_message_id'] == mid for v in store.snapshot(self.vault)['voice_dumps']):
            return
        ts = int(message['date'])
        day = store.waking_day(self.vault, ts)
        info = self.transport.call('getFile', {'file_id':message['voice']['file_id']})
        audio = self.transport.download(info['file_path'])  # fetch first: a failure leaves no empty file
        relative = f'.understory/voice/{day}_{mid}.ogg'
        path = audio_file(self.vault, relative)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Write audio first; retries may overwrite an uncommitted orphan safely.
        with path.open('wb') as handle:
            os.chmod(path,0o600)
            handle.write(audio)
        with store.writer(self.vault) as db:
            db.execute('INSERT OR IGNORE INTO voice_dumps(telegram_message_id,message_ts,waking_day,audio_path,transcript) VALUES(?,?,?,?,\'\')', (mid, ts, day, relative))
        store.point(self.vault, ts, 'voice_dump', 'telegram_voice', {'queue_delay_seconds':max(0,drained_ts-ts), 'queue_risk':drained_ts-ts>23*3600}, f'voice:{mid}')

    def _voice_failed(self, row, reason):
        store.state(self.vault,f"voice_failed:{row['telegram_message_id']}",json.dumps({'reason':reason,'ts':int(time.time())}))
        log(f"voice {row['telegram_message_id']} transcription failed permanently ({reason}); audio retained, no further retries")

    def retry_voice(self):
        for row in store.snapshot(self.vault)['voice_dumps']:
            if row['confirmed_at']:
                if not row['audio_deleted_at']:
                    self.confirm_voice(row['id'], row['confirmed_at'])
                continue
            text = row['transcript']
            mid = row['telegram_message_id']
            if not text:
                if self._unavailable or store.state(self.vault,f'voice_failed:{mid}') or store.state(self.vault,f'voice_empty:{mid}'):
                    continue
                try:
                    text, language = self.transcribe(audio_file(self.vault,row['audio_path']))
                except TranscriptionUnavailable as error:
                    self._unavailable = True
                    store.state(self.vault,'transcription_unavailable',json.dumps({'reason':str(error)[:300],'ts':int(time.time())}))
                    log(f'transcription unavailable: {error}. Audio retained; retried once after the next restart.')
                    continue
                except subprocess.CalledProcessError as error:
                    detail = (str(error.stderr or '').strip().splitlines() or [''])[0][:160]
                    self._voice_failed(row, 'invalid media: '+(detail or f'{error.cmd[0]} exited {error.returncode}'))
                    continue
                except (FileNotFoundError, ValueError):
                    self._voice_failed(row, 'audio file missing or outside .understory/voice')
                    continue
                except (ImportError, OSError, RuntimeError, subprocess.SubprocessError) as error:
                    attempts = int(store.state(self.vault,f'voice_attempts:{mid}') or 0)+1
                    store.state(self.vault,f'voice_attempts:{mid}',attempts)
                    log(f'voice {mid} transcription attempt {attempts}/{MAX_ATTEMPTS} failed: {type(error).__name__}')
                    if attempts >= MAX_ATTEMPTS:
                        self._voice_failed(row, f'{type(error).__name__} after {attempts} attempts')
                    continue
                if not text.strip():
                    # Silence is a result, not a failure: record it once so the clip is
                    # never re-run, and release the audio (there is nothing to confirm).
                    store.state(self.vault,f'voice_empty:{mid}',json.dumps({'ts':int(time.time()),'language':language}))
                    audio_file(self.vault,row['audio_path']).unlink(missing_ok=True)
                    log(f'voice {mid} transcribed to nothing (silent or empty clip); marked, not retried')
                    continue
                with store.writer(self.vault) as db:
                    db.execute('UPDATE voice_dumps SET transcript=?,language=? WHERE id=?',(text,language,row['id']))
                    db.execute("DELETE FROM pulse_state WHERE key='transcription_unavailable'")
                row.update(transcript=text,language=language)
            if not row['appended_to_note']:
                try:
                    self._append(row)
                except Exception as error:  # the transcript is safe in the store; do not stall the others
                    log(f"voice {mid} could not be appended to its daily note: {type(error).__name__}")

    def _note(self, message) -> None:
        mid = int(message['message_id'])
        ts = int(message['date'])
        text = str(message.get('text') or '').strip()
        chat_id = message['chat']['id']
        day = store.waking_day(self.vault, ts)
        with store.writer(self.vault) as db:
            db.execute(
                'INSERT OR IGNORE INTO text_notes(telegram_message_id,message_ts,waking_day,text) VALUES(?,?,?,?)',
                (mid, ts, day, text),
            )
        store.point(self.vault, ts, 'text_note', 'telegram_text', external_key=f'text:{mid}')
        marker = f'<!-- text:{mid} -->'
        stamp = dt.datetime.fromtimestamp(ts).strftime('%H:%M')
        entry = f'[{stamp} · text] {text} {marker}'
        if self._append_entry(day, marker, entry):
            with store.writer(self.vault) as db:
                db.execute('UPDATE text_notes SET appended_to_note=1 WHERE telegram_message_id=?', (mid,))
            self._reply(chat_id, f'Noted at {stamp} (waking day {day}).')
        else:
            self._reply(chat_id, f'Waking day {day} is frozen. Note kept in activity.sqlite, not in the journal.')

    def retry_notes(self):
        for row in store.snapshot(self.vault)['text_notes']:
            if row['appended_to_note']:
                continue
            mid = row['telegram_message_id']
            marker = f'<!-- text:{mid} -->'
            stamp = dt.datetime.fromtimestamp(row['message_ts']).strftime('%H:%M')
            entry = f"[{stamp} · text] {row['text']} {marker}"
            try:
                if self._append_entry(row['waking_day'], marker, entry):
                    with store.writer(self.vault) as db:
                        db.execute('UPDATE text_notes SET appended_to_note=1 WHERE id=?', (row['id'],))
            except Exception as error:
                log(f"text note {mid} could not be appended to its daily note: {type(error).__name__}")

    def _append_entry(self, day: str, marker: str, entry: str) -> bool:
        """Append one entry under `## Voice dump` only. Never touches frontmatter."""
        from frontmatter import parse_note_header
        note = self.vault/'40_Journal'/f'{day}.md'
        if not note.exists():
            from day_boundary import DayBoundaryEngine
            from wake_debrief import null_scaffold_defaults
            with store.journal_lock(self.vault):
                if not note.exists():
                    DayBoundaryEngine.scaffold_today(vault=self.vault,target_date=day)
                    # The template's 08:30 wake and `false` habits are defaults, not
                    # observations; leave them unknown for the wake prefill to fill.
                    store.rewrite_note(note, null_scaffold_defaults)
        outcome = {}

        def transform(content):
            # Frozen notes require an explicit correction; leave entry in DB.
            if parse_note_header(content).frontmatter.get('status') == 'frozen':
                outcome['frozen'] = True
                return None
            if marker in content:
                return None
            section = '## Voice dump'
            block = f'\n{entry.strip()}\n'
            if section not in content:
                content += '\n'+section+'\n'
            # Append inside its section, ahead of a following peer heading.
            start = content.index(section)+len(section)
            end = content.find('\n## ',start)
            end = len(content) if end == -1 else end
            return content[:end].rstrip()+'\n'+block+content[end:]
        store.update_note(self.vault, note, transform)
        return not outcome.get('frozen')

    def _append(self, row):
        """Append under `## Voice dump` only. Never touches frontmatter."""
        marker = f"<!-- voice:{row['telegram_message_id']} -->"
        stamp = dt.datetime.fromtimestamp(row['message_ts']).strftime('%H:%M')
        entry = f"[{stamp} · {row['language'] or 'auto'}] {row['transcript']} {marker}"
        if not self._append_entry(row['waking_day'], marker, entry):
            return
        with store.writer(self.vault) as db:
            db.execute('UPDATE voice_dumps SET appended_to_note=1 WHERE id=?',(row['id'],))

    def confirm_voice(self, voice_id, confirmed_ts, corrected_text=None):
        row = next((v for v in store.snapshot(self.vault)['voice_dumps'] if v['id'] == voice_id),None)
        if row is None or not row['transcript']:
            raise ValueError('No transcribed voice dump to confirm')
        path = audio_file(self.vault,row['audio_path'])
        # Commit confirmation first. Interrupted unlink retries are safe.
        with store.writer(self.vault) as db:
            db.execute('UPDATE voice_dumps SET confirmed_at=COALESCE(confirmed_at,?),transcript=? WHERE id=?', (confirmed_ts,corrected_text if corrected_text is not None else row['transcript'],voice_id))
        path.unlink(missing_ok=True)
        with store.writer(self.vault) as db:
            db.execute('UPDATE voice_dumps SET audio_deleted_at=COALESCE(audio_deleted_at,?) WHERE id=?',(confirmed_ts,voice_id))
