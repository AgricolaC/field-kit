"""One read-only, bounded evidence compiler for wake, weekly, and reentry.

Sensor observations, inferred classifications, authored intent and missing
coverage stay separate. No reader initializes stores or commits pending grades.
"""
from __future__ import annotations

import bisect
import contextlib
import datetime as dt
import json
import os
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from frontmatter import parse_note_header
from horizon import scan_horizon
import biometrics_nights
import pulse_store as store
from study import ledger

MAX_CHARS = 8000
DEFAULT_STUDY_WINDOW_SECONDS = 12 * 3600
KNOWLEDGE = ('20_Concepts/', '30_Academic Operations/', '10_Literature/')
# Evidence attribution (see PULSE.md): mtime cannot say who wrote a file.
BULK_EDITS, BULK_WINDOW_SECONDS, FOCUS_SLACK_SECONDS = 5, 60, 30
BURST_EDITS, BURST_WINDOW_SECONDS = 3, 15
AGENT_CATEGORIES = ('build', 'ai_deep')
AGENT_OVERLAP_SECONDS = 5
OBSIDIAN = 'md.obsidian'

_NEGATION = re.compile(r"\b(?:didn'?t|did not|don'?t|do not|haven'?t|have not|hasn'?t|couldn'?t|could not|can'?t|cannot|never|nothing|unable|failed to|not (?:done|finished|completed|solved|started|yet))\b"
                       r"|yapmad|bitirmed|çözmed|tamamlamad|başlamad|yapamad|çalışmad|hiçbir|hiç\b|olmad", re.IGNORECASE)
_COMPLETION = re.compile(r"\b(?:finished|completed?|solved|did|wrote|derived|proved|practi[cs]ed|drilled|submitted|done with)\b"
                         r"|bitirdim|tamamladım|çözdüm|yaptım|çalıştım|yazdım|türettim|ispatladım|hallettim", re.IGNORECASE)
# A completion verb alone ("I did laundry", "Yemek yaptım") is not study output.
# The same sentence must also name study/academic work, an authored study-output
# term, or a pursuit name/alias.
_STUDY = re.compile(r"\b(?:gre|quant|verbal|vocab\w*|thesis|fsrs|flash\s?cards?|exams?|study|studied|studying|homework|lectures?|papers?|proofs?|derivations?|theorems?|problems?|problem sets?|practice tests?|drills?|simulations?|textbook|chapters?|phd|research|concepts?)\b"
                    r"|\btez(?:i|im|in|e|de|den|le|ler|leri)?\b"
                    r"|\b(?:ders|sınav|ödev|makale|kelime|ispat)\w{0,6}\b|\bsoru(?:lar|ları|yu)?\b|\bkart(?:lar|ları)?\b"
                    r"|\b(?:çalış|matematik|olasılık|istatistik|simülasyon|problem)\w*", re.IGNORECASE)
# Boilerplate and everyday words that must never turn a chore into a "study claim".
_STOP = {'the', 'and', 'with', 'from', 'that', 'this', 'for', 'read', 'work', 'study', 'general', 'operations', 'academic', 'project', 'projects', 'test', 'part', 'one', 'two',
         'file', 'title', 'data', 'deep', 'sleep', 'health', 'family', 'replace', 'tolowercase', 'vsews', 'profile', 'call', 'home', 'personal', 'daily', 'note', 'notes',
         'pursuit', 'courses', 'course', 'resources', 'templates', 'template', 'code', 'meta', 'practice', 'routine', 'house', 'kitchen', 'life',
         'language', 'acquisition', 'pipeline'}


def terms_of(*texts):
    """Lowercase identifier words (>=4 chars; >=3 for ALL-CAPS ids) from authored text."""
    found = set()
    for text in texts:
        for word in re.findall(r'[A-Za-zÇĞİÖŞÜçğıöşü]{3,}', str(text or '')):
            if (len(word) >= 4 or word.isupper()) and word.lower() not in _STOP:
                found.add(word.lower())
    return found


def claims_output(text, terms=()):
    """True when a sentence positively claims completed STUDY work, un-negated.

    Lexical, English/Turkish, and deliberately conservative: any negation in a
    sentence cancels its claim ("didn't do it", "yapmadım"), and a chore or meal
    ("I did laundry") never counts unless it names study work, an authored
    `study-output` term, or a pursuit alias passed as `terms`.
    """
    text = re.sub(r'<!--.*?-->|\[\d\d:\d\d[^\]]*\]', ' ', text or '')
    terms = {t.lower() for t in terms}
    for sentence in re.split(r'[.!?;\n]+', text):
        if _COMPLETION.search(sentence) and not _NEGATION.search(sentence):
            folded = sentence.lower()
            if _STUDY.search(sentence) or any(re.search(rf'(?<!\w){re.escape(t)}(?!\w)', folded) for t in terms):
                return True
    return False


def note_data(path):
    if not path.is_file():
        return {}, ''
    text = path.read_text(encoding='utf-8')
    return parse_note_header(text).frontmatter or {}, text


def day_bounds(day):
    day = dt.date.fromisoformat(str(day))
    return int(dt.datetime.combine(day,dt.time()).timestamp()), int(dt.datetime.combine(day+dt.timedelta(days=1),dt.time()).timestamp())


def resolve_window(vault, start=None, end=None, mode='wake', today=None):
    if mode not in ('wake','weekly','reentry'):
        raise ValueError('Unknown evidence mode')
    today = today or dt.date.today()
    last = today-dt.timedelta(days=1)
    if end:
        last = dt.date.fromisoformat(str(end))
    first = last-dt.timedelta(days=6) if mode == 'weekly' else last
    if mode == 'reentry' and not start:
        frozen = []
        for note in (Path(vault)/'40_Journal').glob('????-??-??.md'):
            fm,_ = note_data(note)
            if fm.get('status') == 'frozen' and note.stem < today.isoformat():
                frozen.append(dt.date.fromisoformat(note.stem))
        if frozen:
            first = max(frozen)+dt.timedelta(days=1)
    if start:
        first = dt.date.fromisoformat(str(start))
    if first > last:
        raise ValueError('Evidence window is empty (from > to)')
    return first, last


def off_pc_spans(points):
    spans = []
    start = None
    for event in sorted(points,key=lambda e:e['event_ts']):
        # Browser Pomodoro markers (source='dashboard') are on-Mac timers, not off-PC Deep work (ADR-0039/0045).
        if event.get('source') == 'dashboard':
            continue
        if event['event_kind'] == 'hard_work_start':
            if start is None:
                start = event
        elif event['event_kind'] in ('done','off_the_rails','awake','sleep') and start:
            if event['event_kind'] == 'done' and event['waking_day'] == start['waking_day']:
                spans.append({'start':start['event_ts'],'end':event['event_ts'],'source':f"activity.sqlite:point_events:{start['id']},{event['id']}", 'waking_day':start['waking_day']})
            start = None
    return spans


MAX_NIGHT_SECONDS = 18*3600
MAX_DAY_SECONDS = 36*3600


def _local_day(ts):
    return dt.datetime.fromtimestamp(ts).date().isoformat()


def operator_wakes(points):
    """First Awake tap of each calendar date. Mac power/idle evidence never counts."""
    first = {}
    for ts in sorted(p['event_ts'] for p in points if p['event_kind'] == 'awake'):
        first.setdefault(_local_day(ts), ts)
    return sorted(first.values())


def operator_sleep(points, day):
    """Wake, sleep and prior-night hours for `day` from Awake/Sleep taps or statements only.

    Mac `Sleep`/`UserWake` and idle gaps decide which Waking Day activity belongs
    to; they never produce these values. `wake` is the first Awake tap on the date.
    `sleep` is the last Sleep tap before the next date's first Awake (both within
    36 h), so a nap earlier that day does not count. `sleep_hours` runs from the
    last Sleep tap before `wake` (within 18 h, no Awake between) to `wake`: time
    from phone down to out of bed, not measured sleep. Missing taps stay None.
    """
    wakes = operator_wakes(points)
    sleeps = sorted(p['event_ts'] for p in points if p['event_kind'] == 'sleep')
    awakes = sorted(p['event_ts'] for p in points if p['event_kind'] == 'awake')
    wake = next((w for w in wakes if _local_day(w) == day), None)
    out = {'wake': wake, 'sleep': None, 'sleep_hours': None}
    if wake is None:
        return out
    following = next((w for w in wakes if w > wake), None)
    if following is not None and following-wake <= MAX_DAY_SECONDS:
        night = [t for t in sleeps if wake < t < following]
        out['sleep'] = night[-1] if night else None
    before = [t for t in sleeps if wake-MAX_NIGHT_SECONDS <= t < wake]
    if before and not any(before[-1] < t < wake for t in awakes):
        out['sleep_hours'] = round((wake-before[-1])/3600, 1)
    return out


def band_sleep(vault, day, tap_wake=None):
    """Band sleep boundaries and measured duration for Waking Day `day` from biometrics.sqlite.

    `wake` and `sleep_hours` come from `night_sleep` owned by `day` (the sleep
    ending on `day` morning). `sleep` (bedtime ending `day`) comes from the
    following Waking Day's `onset_ts_ms`, bounded to <= MAX_DAY_SECONDS after
    wake (or within `[day 00:00, next_day 24:00)` when no wake is known).
    Returns None when neither night has band data.
    """
    current = biometrics_nights.night_metrics(vault, day)
    next_day = (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()
    following = biometrics_nights.night_metrics(vault, next_day)
    wake = int(current['wake_ts_ms'] // 1000) if current and current.get('wake_ts_ms') is not None else None
    prior_onset = int(current['onset_ts_ms'] // 1000) if current and current.get('onset_ts_ms') is not None else None
    total = current.get('total_sleep_min') if current else None
    sleep_hours = round(float(total) / 60.0, 1) if total is not None else None

    sleep = None
    if following and following.get('onset_ts_ms') is not None:
        candidate = int(following['onset_ts_ms'] // 1000)
        ref_wake = tap_wake if tap_wake is not None else wake
        if ref_wake is not None:
            if ref_wake < candidate <= ref_wake + MAX_DAY_SECONDS:
                sleep = candidate
        else:
            lo = day_bounds(day)[0]
            hi = day_bounds(next_day)[1]
            if lo <= candidate < hi:
                sleep = candidate

    if current is None and sleep is None:
        return None
    return {
        'prior_onset': prior_onset,
        'wake': wake,
        'sleep': sleep,
        'sleep_hours': sleep_hours,
        'current': current,
    }


BAND_CORE_KEYS = ('source', 'prior_onset', 'wake', 'sleep', 'sleep_hours', 'total_sleep_min', 'efficiency', 'hr_min_bpm', 'rmssd_ms')


def band_summary(vault, day, tap_wake=None):
    """Compact band sleep & physiology summary for `body[day]['band']`, or None."""
    info = band_sleep(vault, day, tap_wake=tap_wake)
    if info is None:
        return None
    clock = lambda ts: dt.datetime.fromtimestamp(ts).strftime('%H:%M') if ts is not None else None
    rnd = lambda v, n=1: round(float(v), n) if v is not None else None
    cur = info['current'] or {}
    out = {
        'source': 'biometrics.sqlite:night_sleep,night_physiology',
        'prior_onset': clock(info['prior_onset']),
        'wake': clock(info['wake']),
        'sleep': clock(info['sleep']),
        'sleep_hours': info['sleep_hours'],
        'total_sleep_min': rnd(cur.get('total_sleep_min'), 1),
        'deep_min': rnd(cur.get('deep_min'), 1),
        'light_min': rnd(cur.get('light_min'), 1),
        'rem_min': rnd(cur.get('rem_min'), 1),
        'waso_min': rnd(cur.get('waso_min'), 1),
        'efficiency': rnd(cur.get('efficiency'), 3),
        'hr_min_bpm': rnd(cur.get('hr_min_bpm'), 1),
        'hr_mean_bpm': rnd(cur.get('hr_mean_bpm'), 1),
        'dip_pct': rnd(cur.get('dip_pct'), 1),
        'rmssd_ms': rnd(cur.get('rmssd_ms'), 1),
        'rejected_share': rnd(cur.get('rejected_share'), 3),
        'sri': rnd(cur.get('sri'), 1),
        'tap_to_onset_min': rnd(cur.get('tap_to_onset_min'), 1),
        'wake_to_tap_min': rnd(cur.get('wake_to_tap_min'), 1),
    }
    core = set(BAND_CORE_KEYS)
    return {k: v for k, v in out.items() if k in core or v is not None}


def union_seconds(intervals):
    total = 0
    end = None
    for a,b in sorted(intervals):
        if b <= a:
            continue
        total += b-max(a,end) if end is not None and end > a and b > end else b-a if end is None or end <= a else 0
        end = max(end or b,b)
    return total


def idle_intervals(spans, start_ts, end_ts):
    """Recorded HID-idle/sleep gaps: from an idle/sleep-closed span to the next span.

    Shutdown gaps are unknown, not idle, and are never subtracted.
    """
    ordered = sorted(spans, key=lambda s: s['started_ts'])
    found = []
    for index, span in enumerate(ordered[:-1]):
        gap = (span['ended_ts'], ordered[index+1]['started_ts'])
        if span['closed_reason'] in ('idle', 'sleep') and gap[1]-gap[0] > 60 and gap[1] > start_ts-86400 and gap[0] < end_ts:
            found.append(gap)
    return found


def retrieval(vault, start_ts, end_ts, idle=None):
    path = Path(vault)/'.understory/srs.sqlite'
    empty = {'minutes':None,'effective_minutes':None,'capped_reviews_count':0,'reviews':0,'by_deck':[],'sessions':[], 'basis':'srs.sqlite unavailable; no measured Retrieval duration'}
    with store.existing(path) as db:
        if db is None:
            return empty, []
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {'srs_reviews','srs_cards'} <= tables:
            return empty, []
        class ExistingReviews:
            def get_connection(self):
                return contextlib.nullcontext(db)
        # Reads the existing schema exactly as authored, never ensuring study tables.
        result = ledger.retrieval_actuals(ExistingReviews(),start_ts,end_ts,idle_intervals=idle or None)
        sources = [dict(r) for r in db.execute('SELECT r.review_timestamp,c.doc_path FROM srs_reviews r JOIN srs_cards c USING(card_id) WHERE r.review_timestamp>=? AND r.review_timestamp<?',(start_ts,end_ts))]
        return result, sources


def edit_evidence(vault, start_ts, end_ts):
    """mtime is an observed latest modification, not a claimed complete git log."""
    edits = []
    root = Path(vault)
    for directory, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in ('.git','.obsidian','.trash','node_modules','__pycache__','voice','backups') and (not d.startswith('.') or d == '.understory'))
        for filename in sorted(files):
            if Path(filename).suffix not in ('.md','.py','.json','.sql'):
                continue
            path = Path(directory)/filename
            if path.is_symlink():
                continue
            stamp = int(path.stat().st_mtime)
            if start_ts <= stamp < end_ts:
                edits.append({'path':path.relative_to(root).as_posix(),'ts':stamp,'source':'mtime'})
    config_path = root/'.understory/pulse_config.json'
    if config_path.is_file():
        config = json.loads(config_path.read_text())
        kit = config.get('field_kit_root')
        if kit:
            # Source work, not unrelated personal history. Skip symlink traversal.
            for base in ('plugins','bin'):
                for directory, dirs, files in os.walk(Path(kit)/base):
                    dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in ('__pycache__','node_modules'))
                    for name in sorted(files):
                        p = Path(directory)/name
                        if not p.is_symlink() and start_ts <= int(p.stat().st_mtime) < end_ts:
                            edits.append({'path':'field-kit/'+p.relative_to(kit).as_posix(),'ts':int(p.stat().st_mtime),'source':'mtime'})
    return sorted(edits,key=lambda e:(e['ts'],e['path']))


def attribute_edits(edits, spans):
    """Tag each mtime edit `user`, `agent`, `bulk`, `unattributed`, or `uncovered`.

    bulk: >=5 knowledge-folder files modified within 60 s (script/agent sweep).
    agent: >=3 files (outside `.understory/`) within 15 s, OR a `build`/`ai_deep`
           app (T3 Code, Claude, terminal, editor) held the foreground at the
           write or within 5 s of it. Switching from T3 into Obsidian and saving
           30 s later is the user; Obsidian focus does not hide an agent that was
           still in front.
    user: Obsidian was the foreground app within 30 s of the write and no agent
          activity explains it.
    unattributed: Pulse covers the moment but something else (a game, a browser)
          was in front; the writer is unknown.
    uncovered: Pulse recorded nothing near the write; nothing can be attributed.
    Only `user` and `uncovered` count as user evidence; `uncovered` is reported
    as a limitation. `agent`, `bulk` and `unattributed` never corroborate.
    """
    knowledge = sorted((e for e in edits if is_knowledge(e['path'])), key=lambda e: e['ts'])
    bulk = set()
    low = 0
    for high in range(len(knowledge)):
        while knowledge[high]['ts']-knowledge[low]['ts'] > BULK_WINDOW_SECONDS:
            low += 1
        if high-low+1 >= BULK_EDITS:
            bulk.update(id(e) for e in knowledge[low:high+1])
    work = sorted((e for e in edits if not e['path'].startswith('.understory/')), key=lambda e: e['ts'])
    burst = set()
    low = 0
    for high in range(len(work)):
        while work[high]['ts']-work[low]['ts'] > BURST_WINDOW_SECONDS:
            low += 1
        if high-low+1 >= BURST_EDITS:
            burst.update(id(e) for e in work[low:high+1])
    tagged = []
    for edit in edits:
        focus = [s for s in spans if s['started_ts']-FOCUS_SLACK_SECONDS <= edit['ts'] <= s['ended_ts']+FOCUS_SLACK_SECONDS]
        agent_near = any(s['category'] in AGENT_CATEGORIES and s['started_ts']-AGENT_OVERLAP_SECONDS <= edit['ts'] <= s['ended_ts']+AGENT_OVERLAP_SECONDS for s in spans)
        if id(edit) in bulk:
            tag = 'bulk'
        elif id(edit) in burst or agent_near:
            tag = 'agent'
        elif not focus:
            tag = 'uncovered'
        elif any(s['bundle_id'] == OBSIDIAN for s in focus):
            tag = 'user'
        else:
            tag = 'unattributed'
        tagged.append({**edit, 'attribution': tag})
    return tagged


def user_evidence(edits):
    return [e for e in edits if e.get('attribution') in ('user', 'uncovered')]


def effective_category(edits):
    """Return f(span) -> (category, classification) with AI workspaces resolved.

    T3 Code and Claude time is `unverified_deep`: probably study (ADR-0028), but a
    chat can equally be design or tooling talk, so it neither counts as confirmed
    Deep nor satisfies Hard-problems-first/Build-before-study evidence until the
    wake interview settles it. A repo/tool edit overlapping the span makes it Build.
    """
    build_ts = sorted(e['ts'] for e in edits if is_build(e['path']))

    def resolve(span):
        if span['category'] != 'ai_deep':
            return span['category'], 'configured app classification (inferred)'
        at = bisect.bisect_left(build_ts, span['started_ts'])
        if at < len(build_ts) and build_ts[at] <= span['ended_ts']:
            return 'build', 'AI workspace span overlapping a repo/tool edit (inferred)'
        return 'unverified_deep', 'AI workspace app, thread content not inspected (inferred, unverified)'
    return resolve


def span_actuals(spans, offpc, retrieved, edits, domains):
    intervals = defaultdict(list)
    mode_intervals = defaultdict(list)
    sources = {c:[] for c in (*ledger.CONTAINERS,'unverified_deep')}
    resolve = effective_category(edits)
    for s in spans:
        category, classification = resolve(s)
        if category in ('other', 'browser', 'learning_adjacent'):
            related = [e for e in edits if s['started_ts'] <= e['ts'] <= s['ended_ts']]
            if any(is_knowledge(e['path']) for e in user_evidence(related)):
                category = 'study'
                classification = 'overlapping vault edit (inferred)'
            elif any(is_build(e['path']) for e in related):
                category = 'build'
                classification = 'overlapping tool edit (inferred)'
            elif category == 'browser' and any(d['span_id'] == s['id'] and d['domain'] in ('arxiv.org','pubmed.ncbi.nlm.nih.gov') for d in domains):
                category = 'study'
                classification = 'browser history domain (inferred; not tab dwell)'
            elif category == 'learning_adjacent' or (category == 'other' and s['bundle_id'] == OBSIDIAN):
                category = 'unverified_deep'
                classification = 'Obsidian session without saved vault edit (inferred, unverified)'
        container = {'study':'deep','build':'build','maintenance':'maintenance','unverified_deep':'unverified_deep'}.get(category)
        if container and s['active_seconds'] > 0:
            # Sampler closes idle/sleep gaps; never extrapolate beyond measured time.
            iv = (s['started_ts'], min(s['ended_ts'],s['started_ts']+s['active_seconds']))
            intervals[container].append(iv)
            sources[container].append({'source':f"activity.sqlite:heartbeat_spans:{s['id']}",'start':s['started_ts'],'end':s['ended_ts'],'classification':classification})
            if container == 'deep':
                if 'browser history domain' in classification:
                    mode_intervals['absorb'].append(iv)
                elif 'overlapping vault edit' in classification:
                    mode_intervals['generate'].append(iv)
    for span in offpc:
        intervals['deep'].append((span['start'],span['end']))
        sources['deep'].append({'source':span['source'],'start':span['start'],'end':span['end'],'classification':'off-PC Hard work start → Done'})
    containers = {c:round(union_seconds(intervals[c])/60,1) for c in ('deep','build','maintenance','unverified_deep')}
    containers['retrieval'] = retrieved['effective_minutes']
    sources['retrieval'] = [{'source':'srs.sqlite:srs_reviews','basis':retrieved['basis'],'sessions':retrieved['sessions']}]
    deep_modes_draft = {
        'absorb': round(union_seconds(mode_intervals['absorb']) / 60, 1),
        'generate': round(union_seconds(mode_intervals['generate']) / 60, 1),
        'solve': None,
        'unlabelled_candidates': {
            'unverified_deep': containers['unverified_deep'],
            'off_pc': round(union_seconds([(span['start'], span['end']) for span in offpc]) / 60, 1),
        },
    }
    return {'containers':containers,'sources':sources,'deep_modes_draft':deep_modes_draft,'confirmed':False,'basis':'Post-hoc draft; merge overlaps per container; operator confirmation required. unverified_deep is AI-workspace (T3 Code/Claude) time not yet confirmed as study; settle it in the wake interview before counting it as Deep.'}


def is_agent_doc(path):
    norm = str(path).replace('\\', '/').lstrip('/')
    base = norm.rsplit('/', 1)[-1].upper()
    return base in ('AGENTS.MD', 'CLAUDE.MD')


def is_knowledge(path):
    return path.startswith(KNOWLEDGE) and not is_agent_doc(path)


def is_build(path):
    # Build = tool/system work: field-kit and repo sources, specs, and the vault's
    # own operating documents (CONTEXT, Atlas, 90_Meta, scripts, and any folder AGENTS.md).
    # `.understory/` holds machine caches and projected copies of those sources: never operator work.
    return (path.startswith(('field-kit/','plugins/','docs/','.agents/','90_Meta/','scripts/'))
            or path in ('AGENTS.md','CLAUDE.md','CONTEXT.md','00_Life_Atlas.md')
            or is_agent_doc(path))


def output_claims(day, fm, voice, terms=()):
    """Sources of a POSITIVE output claim for `day`: flags, sprint flags, voice."""
    sources = []
    if fm.get('study-output-claimed') is True or fm.get('study-output-done') is True:
        sources.append(f'40_Journal/{day}.md:study-output-claimed')
    sprints = fm.get('pursuit-sprints')
    if isinstance(sprints, dict) and any(value is True for value in sprints.values()):
        sources.append(f'40_Journal/{day}.md:pursuit-sprints')
    day_terms = set(terms) | terms_of(fm.get('study-output'))
    if any(claims_output(v.get('transcript'), day_terms) for v in voice):
        sources.append(f'40_Journal/{day}.md:voice-dump')
    return sources


def contradictions(notes, spans, points, wakes, edits, reviews, offpc, horizon, as_of, voice=(), terms=(), all_points=None):
    found = {}
    resolve = effective_category(edits)
    sleep_points = points if all_points is None else all_points
    def add(rule, summary, sources):
        item = found.setdefault(rule,{'id':rule,'summary':summary,'sources':[]})
        for source in sources:
            if source not in item['sources']:
                item['sources'].append(source)
    for day,fm,_ in notes:
        day_spans = [s for s in spans if s['waking_day'] == day]
        start,end = day_bounds(day)
        wake = next((w for w in wakes if dt.datetime.fromtimestamp(w).date().isoformat() == day),None)
        next_wake = next((w for w in wakes if wake is not None and w > wake),end)
        start,end = (wake,next_wake) if wake is not None else (start,end)
        day_edits = [e for e in edits if start <= e['ts'] < end]
        academic = [e for e in user_evidence(day_edits) if is_knowledge(e['path'])]
        day_reviews = [r for r in reviews if start <= r['review_timestamp'] < end]
        day_offpc = [s for s in offpc if s['waking_day'] == day]
        corroborated = bool(academic or day_reviews or day_offpc)
        # Rule 1 needs a POSITIVE claim (explicit flag, sprint flag, or voice dump).
        # Intent alone, `status: frozen`, and honest negatives are not claims.
        claim = output_claims(day,fm,[v for v in voice if v.get('waking_day') == day],terms)
        if claim and not corroborated:
            add('CON_OUTPUT_UNCORROBORATED','Claimed output lacks pursuit edits, Retrieval reviews, or completed off-PC work.',claim)
        first_study = [e['ts'] for e in academic]+[r['review_timestamp'] for r in day_reviews]+[s['started_ts'] for s in day_spans if resolve(s)[0] == 'study' and s['active_seconds']>0]+[s['start'] for s in day_offpc]
        build = [e for e in day_edits if is_build(e['path']) and (not first_study or e['ts'] < min(first_study))]
        build_spans = [s for s in day_spans if resolve(s)[0] == 'build' and s['active_seconds']>0 and (not first_study or s['started_ts']<min(first_study))]
        if fm.get('status') != 'frozen' and (build or build_spans):
            add('CON_BUILD_BEFORE_STUDY','Build activity precedes corroborated study on an unfrozen day.',[e['path'] for e in build]+[f"activity.sqlite:heartbeat_spans:{s['id']}" for s in build_spans])
        starts = first_study+[e['event_ts'] for e in points if e['waking_day'] == day and e['event_kind'] == 'hard_work_start' and e.get('source') != 'dashboard']
        if wake is not None and as_of >= wake+14400 and not any(wake <= s <= wake+14400 for s in starts):
            add('CON_SLOW_START','No Hard work start, Deep, or Retrieval evidence in the first four waking hours.',[f'activity.sqlite:wake:{wake}'])
        window = fm.get('study-window')
        rest = any(e['event_kind'] == 'rest_declared' and e['waking_day'] == day for e in points)
        bounds, basis = None, None
        if isinstance(window,dict) and window.get('start') and window.get('end'):
            a = int(dt.datetime.fromisoformat(day+'T'+str(window['start'])).timestamp())
            b = int(dt.datetime.fromisoformat(day+'T'+str(window['end'])).timestamp())
            bounds, basis = (a, b if b > a else b+86400), f'40_Journal/{day}.md:study-window'
        elif wake is not None and fm.get('study-output') and not corroborated:
            # No authored window: the planned study window is wake .. wake+12h
            # while the day's study-output has no corroboration.
            bounds, basis = (wake, min(wake+DEFAULT_STUDY_WINDOW_SECONDS, next_wake)), f'activity.sqlite:wake:{wake}'
        if bounds and not rest:
            a, b = bounds
            games = [s for s in day_spans if s['is_game'] and s['active_seconds']>0 and s['started_ts']<b and s['ended_ts']>a]
            if games:
                add('CON_GAME_DURING_WINDOW','Active game evidence overlaps the study window (authored, or wake+12h while output is uncorroborated).',[f"activity.sqlite:heartbeat_spans:{s['id']}" for s in games]+[basis])
        sleep_ts = operator_sleep(sleep_points, day)['sleep']
        if sleep_ts is not None:
            near_food = [e for e in points if e['waking_day'] == day and e['event_kind'] in store.FOOD_KINDS and sleep_ts - 3*3600 < e['event_ts'] <= sleep_ts]
            if near_food:
                sleep_ids = [f"activity.sqlite:point_events:{e['id']}" for e in sleep_points if e['event_kind'] == 'sleep' and e['event_ts'] == sleep_ts]
                add('CON_FOOD_NEAR_SLEEP', 'Food tapped within 3 h before the tapped Sleep (health Axis 2).',
                    [f"activity.sqlite:point_events:{e['id']}" for e in near_food] + sleep_ids)
    for item in horizon['deadlines']+horizon['milestones']:
        if not item['is_overdue']:
            continue
        folder = str(Path(item['rel_path']).parent)+'/'
        movement = any(e['path'].startswith(folder) for e in user_evidence(edits)) or any(r['doc_path'].startswith(folder) for r in reviews)
        for event in points:
            payload = json.loads(event['payload_json'] or '{}')
            movement = movement or (event['event_kind'] == 'hard_work_start' and payload.get('pursuit_path','').startswith(folder))
        if not movement:
            add('CON_STALE_MILESTONE','Overdue milestone has no pursuit movement in this window.',[item['rel_path']])
    order = ('CON_OUTPUT_UNCORROBORATED','CON_BUILD_BEFORE_STUDY','CON_SLOW_START','CON_GAME_DURING_WINDOW','CON_STALE_MILESTONE','CON_FOOD_NEAR_SLEEP')
    return [{**found[k],'rank':i+1,'sources':found[k]['sources'][:5]} for i,k in enumerate(order) if k in found]


ACADEMIC_DOMAINS = ('academic', 'standardized-testing', 'study')


def pursuit_terms(vault):
    """Identifiers of study/academic pursuits a voice claim may cite.

    Only pursuits under `30_Academic Operations/` or with an academic/study
    domain contribute: their id, short aliases (at most three words) and folder name. Health, family, bureaucracy and template pursuits
    never do, and generic words are dropped (`_STOP`).
    """
    terms = set()
    for path in sorted(Path(vault).glob('**/PURSUIT.md')):
        relative = path.relative_to(vault)
        if any(part.startswith('.') for part in relative.parts):
            continue
        fm, _ = note_data(path)
        domain = str(fm.get('domain', '')).lower()
        if not (relative.as_posix().startswith('30_Academic Operations/') or any(d in domain for d in ACADEMIC_DOMAINS)):
            continue
        aliases = fm.get('aliases') or fm.get('alias') or []
        aliases = aliases if isinstance(aliases, list) else [aliases]
        # Short identifiers only: a full course title ("Efficient Computing for Artificial
        # Intelligence ...") would put ordinary words like "computing" in the vocabulary.
        aliases = [a for a in aliases if len(str(a).split()) <= 3]
        terms |= terms_of(fm.get('pursuit-id'), relative.parent.name, *aliases)
    return terms


def voice_issues(vault):
    """Dumps the operator must know were lost or never transcribed (re-send them)."""
    issues = []
    acked = {key.split(':', 1)[1]: int(value) for key, value in store.state_rows(vault, 'voice_issue_ack:') if value.isdigit()}
    for key, value in store.state_rows(vault, 'quarantine:'):
        info = json.loads(value) if value.startswith('{') else {}
        message = (info.get('update') or {}).get('message') or {}
        issues.append({'kind':'quarantined_update','id':key.split(':',1)[1],'reason':str(info.get('reason'))[:160],'message_ts':message.get('date'),'attempts':info.get('attempts'),'ts':info.get('ts')})
    for prefix, kind in (('voice_failed:','voice_failed'),('voice_empty:','voice_empty')):
        for key, value in store.state_rows(vault, prefix):
            info = json.loads(value) if value.startswith('{') else {}
            issues.append({'kind':kind,'id':key.split(':',1)[1],'reason':str(info.get('reason') or 'silent or empty clip')[:160],'ts':info.get('ts')})
    for _, value in store.state_rows(vault, 'transcription_unavailable'):
        info = json.loads(value) if value.startswith('{') else {}
        issues.append({'kind':'transcription_unavailable','id':'','reason':str(info.get('reason'))[:160],'ts':info.get('ts')})
    return [i for i in issues if not (f"{i['kind']}:{i['id']}" in acked and (i.get('ts') is None or i['ts'] <= acked[f"{i['kind']}:{i['id']}"]))]


def bounded(packet):
    """Keep schema/summary metrics and ranked contradictions; trim detail visibly.

    A packet that already fits is returned untouched. Only when it nears the
    cap are lists capped and then shed, largest first, until it fits.
    """
    def size(): return len(json.dumps(packet,ensure_ascii=False))
    packet['truncated'] = False
    if size() <= MAX_CHARS:
        return packet
    packet['truncated'] = True
    paths = [('voice_issues',),('voice_dumps',),('text_notes',),('point_events',),('power_events',),('rationalization_matches',),('horizon','deadlines'),('horizon','milestones'),('domains',),('retrieval','by_deck'),('retrieval','sessions'),('wake_boundaries',)]
    for path in paths:
        obj = packet
        for key in path[:-1]: obj = obj[key]
        values = obj[path[-1]]
        if len(values)>5:
            obj[path[-1]] = values[:5]
    for voice in packet['voice_dumps']:
        if len(voice['transcript'])>600:
            voice['transcript'] = voice['transcript'][:600]+'…'
    for note in packet['text_notes']:
        if len(note['text'])>600:
            note['text'] = note['text'][:600]+'…'
    for c in packet['actuals']['sources']:
        values = packet['actuals']['sources'][c]
        if len(values)>4:
            packet['actuals']['sources'][c] = values[:4]
    for b in packet['body'].values():
        if 'band' in b:
            b['band'] = {k: v for k, v in b['band'].items() if k in ('wake', 'sleep', 'sleep_hours', 'efficiency', 'hr_min_bpm', 'rmssd_ms')}
    # Deterministically shed optional detail until the JSON (including default
    # separators) fits. Full sources remain addressable in the local stores.
    while size()>MAX_CHARS:
        candidates = [packet['voice_dumps'],packet['text_notes'],packet['point_events'],packet['power_events'],packet['domains'],packet['rationalization_matches'],packet['horizon']['deadlines'],packet['horizon']['milestones']]
        candidates += list(packet['actuals']['sources'].values())
        candidates += [packet['retrieval']['by_deck'],packet['retrieval']['sessions'],packet['wake_boundaries']]
        for source in packet['actuals']['sources']['retrieval']:
            if 'sessions' in source: candidates.append(source['sessions'])
        nonempty = [lst for lst in candidates if lst]
        if nonempty:
            max(nonempty,key=lambda x:len(json.dumps(x,ensure_ascii=False))).pop()
        elif any('band' in b for b in packet['body'].values()):
            for day_key in sorted(packet['body']):
                if 'band' in packet['body'][day_key]:
                    packet['body'][day_key].pop('band')
                    break
        elif packet['vault_edits']:
            packet['vault_edits'].pop(sorted(packet['vault_edits'])[-1])
        elif packet['intent']:
            packet['intent'].pop(sorted(packet['intent'])[-1])
        else:
            raise ValueError('Evidence core exceeds character budget')
    return packet


def ready_for_day(all_points, day):
    """Ready tomorrow taps from the Waking Day before `day`, or None.

    A tap on one Waking Day readies the next one. Positive signal only: None means
    no tap was logged, which is unknown, never a sign of not being ready.
    """
    prior = max((p['waking_day'] for p in all_points if p['waking_day'] < day), default=None)
    taps = sorted(p['event_ts'] for p in all_points if p['event_kind'] == 'ready_tomorrow' and p['waking_day'] == prior)
    if not taps:
        return None
    return {'tapped_at': dt.datetime.fromtimestamp(taps[-1]).strftime('%H:%M'), 'from_day': prior, 'taps': len(taps)}


def body_day(all_points, points, day, vault=None):
    """Tap-only sleep/wake, joint, food times, and optional band night summary for one day."""
    night = operator_sleep(all_points, day)
    clock = lambda ts: dt.datetime.fromtimestamp(ts).strftime('%H:%M') if ts is not None else None
    ordered = sorted(points, key=lambda p: p['event_ts'])
    joints = [clock(p['event_ts']) for p in ordered if p['event_kind'] == 'joint' and p['waking_day'] == day]
    meals = [clock(p['event_ts']) for p in ordered if p['event_kind'] == 'meal' and p['waking_day'] == day]
    snacks = [clock(p['event_ts']) for p in ordered if p['event_kind'] == 'snack' and p['waking_day'] == day]
    counts = {}
    for p in points:
        if p['event_kind'] in store.COUNT_KINDS and p['waking_day'] == day:
            counts[p['event_kind']] = counts.get(p['event_kind'], 0) + 1
    body = {'wake':clock(night['wake']),'sleep':clock(night['sleep']),'sleep_hours':night['sleep_hours'],'joints':joints,
            'meals':meals,'snacks':snacks,'counts':dict(sorted(counts.items()))}
    ready = ready_for_day(all_points, day)
    if ready is not None:  # absent when nothing was tapped: no tap is unknown, never a negative
        body['ready_for_day'] = ready
    if vault is not None:
        band = band_summary(vault, day, tap_wake=night['wake'])
        if band is not None:
            body['band'] = band
    return body


TWICE_GAP_SECONDS = 4 * 3600


def done_twice(stamps, gap=TWICE_GAP_SECONDS):
    """Two taps at least `gap` apart: a morning and a night routine, not a double tap."""
    return bool(stamps) and max(stamps) - min(stamps) >= gap


def _weekly_generation(vault, notes):
    config = ledger.load_config(vault)
    days = {}
    totals = {m: 0.0 for m in ledger.DEFAULT_PARAMS.deep_modes}
    for day_str, fm, _ in notes:
        day = dt.date.fromisoformat(day_str)
        shape = ledger.day_shape(vault, day, config=config, daily_fm=fm)
        modes = ledger.read_deep_modes(vault, day)
        gen_ratio = ledger.generation_ratio(modes)
        for m in totals:
            if modes.get(m) is not None:
                totals[m] += modes[m]
        target = shape.get('mode_target')
        target_entry = None
        target_status = 'unknown'
        if (
            isinstance(target, dict)
            and isinstance(target.get('modes'), (list, tuple))
            and target.get('modes')
            and isinstance(target.get('min_share'), (int, float))
            and not isinstance(target.get('min_share'), bool)
        ):
            min_share = float(target['min_share'])
            actual_share = ledger.mode_share(modes, target['modes'])
            if actual_share is None:
                target_status = 'unknown'
            elif actual_share >= min_share:
                target_status = 'met'
            else:
                target_status = 'not_met'
            target_entry = {
                'modes': list(target['modes']),
                'min_share': min_share,
                'actual_share': actual_share,
            }
        days[day_str] = {
            'profile': shape.get('profile'),
            'generation_ratio': gen_ratio,
            'mode_target': target_entry,
            'target_status': target_status,
        }
    return {
        'days': days,
        'weekly_generation_ratio': ledger.generation_ratio(totals),
    }


def compile_evidence(vault, start=None, end=None, *, mode='wake', today=None, as_of=None):
    vault = Path(vault)
    first,last = resolve_window(vault,start,end,mode,today)
    data = store.snapshot(vault)
    wakes = store.boundaries(data)
    start_ts,end_ts = day_bounds(first)[0],day_bounds(last)[1]
    start_candidates = [w for w in wakes if dt.datetime.fromtimestamp(w).date() == first]
    end_candidates = [w for w in wakes if dt.datetime.fromtimestamp(w).date() > last]
    as_of = int(dt.datetime.now().timestamp()) if as_of is None else as_of
    if start_candidates: start_ts = min(start_candidates)
    if end_candidates:
        end_ts = min(end_candidates)
    elif any(dt.datetime.fromtimestamp(w).date() == last for w in wakes):
        # The operator has not started a new Waking Day. Calendar midnight
        # cannot cut off late reviews, voice, or edits in the current day.
        end_ts = max(end_ts,as_of+1)
    spans = [s for s in data['heartbeat_spans'] if str(first)<=s['waking_day']<=str(last)]
    points = [p for p in data['point_events'] if str(first)<=p['waking_day']<=str(last)]
    # An explicit next-day Awake can close an unmatched work candidate.
    offpc = off_pc_spans(points)
    retrieved,reviews = retrieval(vault,start_ts,end_ts,idle_intervals(data['heartbeat_spans'],start_ts,end_ts))
    edits = attribute_edits(edit_evidence(vault,start_ts,end_ts),spans)
    notes = []
    for offset in range((last-first).days+1):
        day = (first+dt.timedelta(days=offset)).isoformat()
        fm,text = note_data(vault/f'40_Journal/{day}.md')
        notes.append((day,fm,text))
    horizon = scan_horizon(vault,reference_date=(today or last+dt.timedelta(days=1)))
    horizon = {key:horizon[key] for key in ('deadlines','milestones')}
    domains = [d for d in data['inferred_domains'] if d['span_id'] in {s['id'] for s in spans}]
    grouped = defaultdict(list)
    withheld = Counter()
    for edit in edits:
        grouped[edit['path'].split('/')[0]].append(edit['path'])
        withheld[edit['path'].split('/')[0]] += edit['attribution'] in ('agent','bulk')
    body = '\n'.join(text for _,_,text in notes).casefold()
    matches = [r for r in data['rationalization_ledger'] if r['confirmed_by_operator'] and r['pattern'].casefold() in body]
    category_seconds = Counter()
    for s in spans: category_seconds[s['category'] or 'other'] += s['active_seconds']
    limitations = ['Browser domains and app/edit classifications are inferred, never exact tab dwell.', 'Vault edit timestamps are latest mtimes, not a complete edit history; agent/bulk writes (see attribution) do not corroborate user study.', 'No T3 threads loaded; inspect on demand.', 'Missing capture is not proof that no off-PC work happened.']
    if not store.db_path(vault).is_file(): limitations.append('activity.sqlite missing; Pulse coverage unknown')
    if retrieved['effective_minutes'] is None: limitations.append('srs.sqlite missing or unsupported; Retrieval duration unknown')
    voice = [{k:r[k] for k in ('id','message_ts','waking_day','language','transcript','confirmed_at')} for r in data['voice_dumps'] if str(first)<=r['waking_day']<=str(last)]
    text_notes = [{k:r[k] for k in ('id','message_ts','waking_day','text')} for r in data['text_notes'] if str(first)<=r['waking_day']<=str(last)]
    # Notes can contain pre-daemon voice captures; retain them as authored text.
    for day,_,text in notes:
        if not any(v['waking_day'] == day for v in voice) and not any(n['waking_day'] == day for n in text_notes) and '## Voice dump' in text:
            transcript = text.split('## Voice dump',1)[1].split('\n## ',1)[0].strip()
            if transcript: voice.append({'waking_day':day,'transcript':transcript,'source':f'40_Journal/{day}.md:Voice dump'})
    claim_sources = voice + [{'waking_day':n['waking_day'],'transcript':n['text']} for n in text_notes]
    issues = voice_issues(vault)
    if issues:
        limitations.append(f'{len(issues)} voice item(s) failed, were silent, or were quarantined (see voice_issues); tell Berk to re-send them.')
    if any(e['attribution'] == 'uncovered' for e in edits):
        limitations.append('Some vault edits are uncovered (no Pulse capture near the write); they corroborate by mtime only and the writer is unknown.')
    habit_breaks = {}
    for habit in ('sleep-anchor','deep-focus','physical-movement','concept-synthesis'):
        longest = current = 0
        for _,fm,_ in notes:
            current = 0 if (fm.get('habits') or {}).get(habit) is True else current+1
            longest = max(longest,current)
        habit_breaks[habit] = longest
    packet = {'status':'pass','mode':mode,'window':{'from':str(first),'to':str(last),'start_ts':start_ts,'end_ts':end_ts},
              'wake_boundaries':[w for w in wakes if start_ts<=w<end_ts],
              'activity_minutes':{k:round(v/60,1) for k,v in sorted(category_seconds.items())},
              'domains':domains,'retrieval':retrieved,'off_pc':{'minutes':round(union_seconds([(s['start'],s['end']) for s in offpc])/60,1),'completed_spans':len(offpc)},
              'vault_edits':{k:{'count':len(v),'paths':sorted(set(v))[:3],**({'agent_or_bulk':withheld[k]} if withheld[k] else {})} for k,v in sorted(grouped.items())},
              'voice_dumps':voice,'text_notes':text_notes,'point_events':points,
              'power_events':[e for e in data['power_events'] if start_ts<=e['event_ts']<end_ts],
              'horizon':horizon,'intent':{day:{'study-output':fm.get('study-output'),'status':fm.get('status')} for day,fm,_ in notes},
              'rationalization_matches':matches,
              'body':{day:body_day(data['point_events'],points,day,vault=vault) for day,_,_ in notes},
              'contradictions':contradictions(notes,spans,points,operator_wakes(data['point_events']),edits,reviews,offpc,horizon,as_of,claim_sources,pursuit_terms(vault),all_points=data['point_events']),
              'voice_issues':issues,
              'actuals':span_actuals(spans,offpc,retrieved,edits,domains),
              'generation':_weekly_generation(vault,notes) if mode == 'weekly' else None,
              'patterns':{'longest_break_days':habit_breaks,'off_the_rails':sum(p['event_kind']=='off_the_rails' for p in points)},
              'limitations':limitations}
    return bounded(packet)


def container_actuals_window(vault, dates, *, as_of=None):
    """Per-day span-derived container actuals across `dates` using a single Pulse snapshot and vault edit scan."""
    vault = Path(vault)
    day_list = [str(d) for d in dates]
    if not day_list or not store.db_path(vault).is_file():
        return {}
    data = store.snapshot(vault)
    wakes = store.boundaries(data)
    as_of = int(dt.datetime.now().timestamp()) if as_of is None else int(as_of)

    windows = {}
    min_start = None
    max_end = None
    for d_iso in day_list:
        d_obj = dt.date.fromisoformat(d_iso)
        s_ts, e_ts = day_bounds(d_obj)
        s_cands = [w for w in wakes if dt.datetime.fromtimestamp(w).date() == d_obj]
        e_cands = [w for w in wakes if dt.datetime.fromtimestamp(w).date() > d_obj]
        if s_cands:
            s_ts = min(s_cands)
        if e_cands:
            e_ts = min(e_cands)
        elif any(dt.datetime.fromtimestamp(w).date() == d_obj for w in wakes):
            e_ts = max(e_ts, as_of + 1)
        windows[d_iso] = (s_ts, e_ts)
        min_start = s_ts if min_start is None else min(min_start, s_ts)
        max_end = e_ts if max_end is None else max(max_end, e_ts)

    all_edits = edit_evidence(vault, min_start, max_end) if (min_start is not None and max_end is not None) else []
    domains_by_span = defaultdict(list)
    for dom in data['inferred_domains']:
        domains_by_span[dom['span_id']].append(dom)

    out = {}
    for d_iso in day_list:
        s_ts, e_ts = windows[d_iso]
        spans = [s for s in data['heartbeat_spans'] if s['waking_day'] == d_iso]
        points = [p for p in data['point_events'] if p['waking_day'] == d_iso]
        offpc = off_pc_spans(points)
        retrieved, _ = retrieval(vault, s_ts, e_ts, idle_intervals(data['heartbeat_spans'], s_ts, e_ts))
        day_edits = [e for e in all_edits if s_ts <= e['ts'] < e_ts]
        attributed = attribute_edits(day_edits, spans)
        day_domains = [dom for s in spans for dom in domains_by_span.get(s['id'], ())]
        raw_c = span_actuals(spans, offpc, retrieved, attributed, day_domains).get('containers') or {}
        out[d_iso] = {
            k: round(float(raw_c.get(k, 0.0)), 1)
            for k in ('deep', 'retrieval', 'build', 'maintenance', 'unverified_deep')
        }
    return out
