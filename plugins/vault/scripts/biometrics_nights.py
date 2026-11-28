#!/usr/bin/env python3
"""
biometrics_nights —— Per-night sleep and physiology metrics from biometrics.sqlite.

Recomputed in full after every non-skipped ingest (ingest_biometrics.ingest), so
the derived tables are a deterministic projection of the copied rows. Every row
carries ALGO_VERSION and the export's source_hash.

All times are integer milliseconds UTC. Pulse speaks seconds; conversion happens
only at the waking_day and taps seams below.

Constants prefixed PROVISIONAL_ are free parameters, not facts: each names what
calibrates it (spec docs/specs/2026-11-27-biometrics-units-and-night-metrics-design.md §4).

Stage codes (ingest_biometrics.STAGE_LABELS): 2 deep, 3 light, 4 REM, 5 awake.
A stage row is a transition: it holds until the next row, the last until wake.
"""

import datetime as dt
import math
from pathlib import Path
import sqlite3
import statistics
from typing import Callable, Dict, List, Optional, Sequence, Tuple

ALGO_VERSION = "2"  # 2: night owned by its Awake tap; stages bounded to the session; SRI buckets by wake

DEEP, LIGHT, REM, AWAKE = 2, 3, 4, 5
SLEEP_STAGES = (DEEP, LIGHT, REM)
MS_PER_MIN = 60_000

NIGHT_SLEEP_SQL = """
CREATE TABLE IF NOT EXISTS night_sleep (
    onset_ts_ms INTEGER PRIMARY KEY,
    wake_ts_ms INTEGER NOT NULL,
    waking_day TEXT,
    total_sleep_min REAL,
    deep_min REAL,
    light_min REAL,
    rem_min REAL,
    awake_min REAL,
    deep_share REAL,
    light_share REAL,
    rem_share REAL,
    waso_min REAL,
    efficiency REAL,
    midpoint_ts_ms INTEGER,
    tap_to_onset_min REAL,
    wake_to_tap_min REAL,
    sri REAL,
    algo_version TEXT NOT NULL,
    source_hash TEXT NOT NULL
);
"""

Segment = Tuple[int, int, int]

# Longest gap between a Pulse tap and the band boundary it is paired with.
# Calibrate from a week of tap-vs-band gaps.
PROVISIONAL_TAP_WINDOW_MIN = 180

TapSource = Callable[[int, int], Tuple[List[int], List[int]]]

# Beat-interval cleaning. Range: physiological inter-beat intervals. Relative change:
# deviation from the local median of the surrounding intervals (a median reference
# does not cascade the way a last-accepted reference does: on the 2026-11-26 night
# the last-accepted rule rejected 68%). Calibrate both on the observed IBI distribution.
PROVISIONAL_IBI_RANGE_MS = (300, 2000)
PROVISIONAL_IBI_MAX_REL_CHANGE = 0.20
PROVISIONAL_IBI_MEDIAN_WINDOW = 11
# RMSSD is withheld (NULL) above this rejected share: a noisy night yields no HRV, not
# a wrong one. 2026-11-26: 19.7% rejected, RMSSD 158 ms (implausible) -> withheld.
PROVISIONAL_MAX_REJECTED_SHARE = 0.15
# Gadgetbridge stores each interval as one byte of 10 ms (SleepDetailsParser), so a
# longer interval is a packet gap or resync, not a beat: it breaks the chain and is
# not counted as a rejection.
IBI_GAP_MS = 2550
# Minimum accepted intervals for a valid RMSSD; calibrate against night-to-night stability.
PROVISIONAL_MIN_CLEAN_BEATS = 1000
# Night heart-rate minimum: lowest mean over fixed windows with enough accepted beats.
PROVISIONAL_HR_WINDOW_MIN = 5
PROVISIONAL_HR_WINDOW_MIN_BEATS = 100
# Daytime reference for the nocturnal dip: activity heart rate before onset.
PROVISIONAL_DAY_WINDOW_H = 12
PROVISIONAL_DAY_MIN_MINUTES = 30

# Sleep Regularity Index window. Every 24 h period in the window must contain a band
# session: a night without band data is indistinguishable from a night without sleep,
# and counting it as wake would bias SRI down. Calibrate once weeks of data exist.
PROVISIONAL_SRI_DAYS = 7
PROVISIONAL_SRI_MIN_NIGHTS = 7
DAY_MS = 86_400_000

Interval = Tuple[int, Optional[int]]  # (end_ts_ms, interval_ms or None when rejected or a gap)

NIGHT_PHYSIOLOGY_SQL = """
CREATE TABLE IF NOT EXISTS night_physiology (
    onset_ts_ms INTEGER PRIMARY KEY,
    hr_min_bpm REAL,
    hr_mean_bpm REAL,
    day_hr_mean_bpm REAL,
    dip_pct REAL,
    rmssd_ms REAL,
    beats_total INTEGER NOT NULL,
    beats_kept INTEGER NOT NULL,
    rejected_share REAL,
    algo_version TEXT NOT NULL,
    source_hash TEXT NOT NULL
);
"""


def stage_segments(stages: Sequence[Tuple[int, int]], onset_ts_ms: int, wake_ts_ms: int) -> List[Segment]:
    """(start_ms, end_ms, stage) segments clipped to [onset, wake].

    Each transition holds until the next one; the last holds until wake. A
    transition before onset contributes only its part inside the window.
    """
    ordered = sorted(stages)
    out: List[Segment] = []
    for i, (ts, stage) in enumerate(ordered):
        end = ordered[i + 1][0] if i + 1 < len(ordered) else wake_ts_ms
        start, end = max(ts, onset_ts_ms), min(end, wake_ts_ms)
        if end > start:
            out.append((start, end, stage))
    return out


def _minutes(segments: Sequence[Segment], stages: Sequence[int]) -> float:
    return sum(e - s for s, e, st in segments if st in stages) / MS_PER_MIN


def sleep_summary(onset_ts_ms: int, wake_ts_ms: int, segments: Sequence[Segment]) -> Dict[str, Optional[float]]:
    """Totals, shares, WASO, efficiency and midpoint for one session.

    WASO counts awake minutes after the first sleep segment and before the end
    of the last one. Efficiency = total sleep / (wake - onset). No sleep
    segments: every metric is None.
    """
    sleep_segs = [seg for seg in segments if seg[2] in SLEEP_STAGES]
    keys = ("total_sleep_min", "deep_min", "light_min", "rem_min", "awake_min", "deep_share",
            "light_share", "rem_share", "waso_min", "efficiency", "midpoint_ts_ms")
    if not sleep_segs:
        return {k: None for k in keys}
    total = _minutes(segments, SLEEP_STAGES)
    deep, light, rem = (_minutes(segments, (s,)) for s in (DEEP, LIGHT, REM))
    first, last = sleep_segs[0][0], sleep_segs[-1][1]
    waso = sum(min(e, last) - max(s, first) for s, e, st in segments
               if st == AWAKE and min(e, last) > max(s, first)) / MS_PER_MIN
    window_min = (wake_ts_ms - onset_ts_ms) / MS_PER_MIN
    return {
        "total_sleep_min": total, "deep_min": deep, "light_min": light, "rem_min": rem,
        "awake_min": _minutes(segments, (AWAKE,)),
        "deep_share": deep / total, "light_share": light / total, "rem_share": rem / total,
        "waso_min": waso,
        "efficiency": total / window_min if window_min > 0 else None,
        "midpoint_ts_ms": (first + last) // 2,
    }


def pair_taps(onset_ts_ms: int, wake_ts_ms: int, sleep_taps_s: Sequence[int],
              awake_taps_s: Sequence[int]) -> Tuple[Optional[int], Optional[int]]:
    """(sleep_tap_ms, awake_tap_ms) paired with a band session, or None for each.

    Sleep tap: the one closest to onset within the window on either side, before
    wake, with no Awake tap between it and onset. Awake tap: the one closest to
    wake within the window on either side, after onset, with no Sleep tap between
    it and wake. Taps arrive in seconds (Pulse) and leave in milliseconds.
    """
    window = PROVISIONAL_TAP_WINDOW_MIN * MS_PER_MIN
    sleeps = sorted(t * 1000 for t in sleep_taps_s)
    awakes = sorted(t * 1000 for t in awake_taps_s)

    def between(points, a, b):
        lo, hi = min(a, b), max(a, b)
        return any(lo < p < hi for p in points)

    sleep_c = [t for t in sleeps if abs(t - onset_ts_ms) <= window and t < wake_ts_ms
               and not between(awakes, t, onset_ts_ms)]
    awake_c = [t for t in awakes if abs(t - wake_ts_ms) <= window and t > onset_ts_ms
               and not between(sleeps, t, wake_ts_ms)]
    sleep_tap = min(sleep_c, key=lambda t: (abs(t - onset_ts_ms), t)) if sleep_c else None
    awake_tap = min(awake_c, key=lambda t: (abs(t - wake_ts_ms), t)) if awake_c else None
    return sleep_tap, awake_tap


def tap_offsets(onset_ts_ms: int, wake_ts_ms: int, sleep_taps_s: Sequence[int],
                awake_taps_s: Sequence[int]) -> Tuple[Optional[float], Optional[float]]:
    """(tap_to_onset_min, wake_to_tap_min); negative when the tap is on the other side
    of the band boundary. Missing: None. Pairing rules: pair_taps."""
    sleep_tap, awake_tap = pair_taps(onset_ts_ms, wake_ts_ms, sleep_taps_s, awake_taps_s)
    to_onset = (onset_ts_ms - sleep_tap) / MS_PER_MIN if sleep_tap is not None else None
    to_tap = (awake_tap - wake_ts_ms) / MS_PER_MIN if awake_tap is not None else None
    return to_onset, to_tap


def clean_intervals(beat_ts_ms: Sequence[int]) -> Tuple[List[Interval], int, int]:
    """Inter-beat intervals with artifacts removed. Returns (intervals, rejected, gaps).

    An interval longer than IBI_GAP_MS is a gap: None, chain break, not counted.
    Within each chain, an interval outside PROVISIONAL_IBI_RANGE_MS (e.g. a
    Gadgetbridge resync artifact) or deviating more than
    PROVISIONAL_IBI_MAX_REL_CHANGE from the median of the surrounding
    PROVISIONAL_IBI_MEDIAN_WINDOW intervals (e.g. a missed beat) is rejected:
    None, counted.
    """
    beats = sorted(beat_ts_ms)
    raw = [(cur, cur - prev) for prev, cur in zip(beats, beats[1:])]
    lo, hi = PROVISIONAL_IBI_RANGE_MS
    half = PROVISIONAL_IBI_MEDIAN_WINDOW // 2
    out: List[Interval] = []
    rejected = gaps = 0
    chain: List[Tuple[int, int]] = []

    def flush():
        nonlocal rejected
        values = [iv for _, iv in chain]
        for i, (end, iv) in enumerate(chain):
            # Reference: median of the in-range neighbours, so zeros and spikes cannot pull it.
            near = [v for v in values[max(0, i - half):i + half + 1] if lo <= v <= hi]
            ref = statistics.median(near) if near else 0
            if lo <= iv <= hi and ref > 0 and abs(iv - ref) / ref <= PROVISIONAL_IBI_MAX_REL_CHANGE:
                out.append((end, iv))
            else:
                out.append((end, None))
                rejected += 1
        chain.clear()

    for end, iv in raw:
        if iv > IBI_GAP_MS:
            flush()
            out.append((end, None))
            gaps += 1
        else:
            chain.append((end, iv))
    flush()
    return out, rejected, gaps


def rejected_share(intervals: Sequence[Interval], rejected: int, gaps: int) -> Optional[float]:
    judged = len(intervals) - gaps
    return rejected / judged if judged else None


def _accepted(intervals: Sequence[Interval]) -> List[int]:
    return [iv for _, iv in intervals if iv is not None]


def rmssd_ms(intervals: Sequence[Interval], share: Optional[float] = 0.0) -> Optional[float]:
    """Root mean square of successive differences between adjacent accepted intervals.

    Task Force of the ESC and NASPE, Circulation 93(5):1043-1065, 1996. A pair
    straddling a rejected interval or a gap is skipped. None below the clean-beat
    minimum or when the rejected `share` exceeds PROVISIONAL_MAX_REJECTED_SHARE.
    """
    if len(_accepted(intervals)) < PROVISIONAL_MIN_CLEAN_BEATS:
        return None
    if share is None or share > PROVISIONAL_MAX_REJECTED_SHARE:
        return None
    diffs = [b[1] - a[1] for a, b in zip(intervals, intervals[1:]) if a[1] is not None and b[1] is not None]
    if not diffs:
        return None
    return math.sqrt(sum(d * d for d in diffs) / len(diffs))


def night_hr(intervals: Sequence[Interval]) -> Tuple[Optional[float], Optional[float]]:
    """(min_bpm, mean_bpm). Min is the lowest fixed-window mean, never a single beat."""
    accepted = _accepted(intervals)
    if not accepted:
        return None, None
    mean_bpm = 60_000 / (sum(accepted) / len(accepted))
    window = PROVISIONAL_HR_WINDOW_MIN * MS_PER_MIN
    buckets: Dict[int, List[int]] = {}
    for end, iv in intervals:
        if iv is not None:
            buckets.setdefault(end // window, []).append(iv)
    means = [60_000 / (sum(b) / len(b)) for b in buckets.values() if len(b) >= PROVISIONAL_HR_WINDOW_MIN_BEATS]
    return (min(means) if means else None), mean_bpm


def dip_pct(night_mean_bpm: Optional[float], day_mean_bpm: Optional[float]) -> Optional[float]:
    """Nocturnal heart-rate dip as a percentage of the daytime mean."""
    if night_mean_bpm is None or not day_mean_bpm:
        return None
    return 100.0 * (day_mean_bpm - night_mean_bpm) / day_mean_bpm


def _day_hr_mean(conn: sqlite3.Connection, device: int, onset: int) -> Optional[float]:
    lo = onset - PROVISIONAL_DAY_WINDOW_H * 3600 * 1000
    count, mean = conn.execute(
        "SELECT COUNT(*), AVG(heart_rate) FROM activity_minute "
        "WHERE device_id = ? AND ts_ms >= ? AND ts_ms < ? AND heart_rate BETWEEN 1 AND 254",
        (device, lo, onset),
    ).fetchone()
    return mean if count >= PROVISIONAL_DAY_MIN_MINUTES else None


def _physiology(conn: sqlite3.Connection, onset: int, wake: int, device: int, source_hash: str) -> None:
    beats = [r[0] for r in conn.execute(
        "SELECT ts_ms FROM heart_pulse WHERE device_id = ? AND ts_ms BETWEEN ? AND ? ORDER BY ts_ms",
        (device, onset, wake))]
    intervals, rejected, gaps = clean_intervals(beats)
    kept = len(_accepted(intervals))
    share = rejected_share(intervals, rejected, gaps)
    hr_min, hr_mean = night_hr(intervals)
    day_mean = _day_hr_mean(conn, device, onset)
    conn.execute(
        """INSERT OR REPLACE INTO night_physiology
           (onset_ts_ms, hr_min_bpm, hr_mean_bpm, day_hr_mean_bpm, dip_pct, rmssd_ms, beats_total,
            beats_kept, rejected_share, algo_version, source_hash)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (onset, hr_min, hr_mean, day_mean, dip_pct(hr_mean, day_mean), rmssd_ms(intervals, share), len(beats),
         kept, share, ALGO_VERSION, source_hash),
    )


def sri(sessions: Sequence[Tuple[int, int]], end_ts_ms: int, days: int = PROVISIONAL_SRI_DAYS,
        min_nights: int = PROVISIONAL_SRI_MIN_NIGHTS, epochs_per_day: int = 1440) -> Optional[float]:
    """Sleep Regularity Index over `days` 24 h periods ending at end_ts_ms.

    Phillips et al., Scientific Reports 7:3216, 2017:
    SRI = -100 + 200 / (M (N - 1)) * sum_j sum_i [s(i, j) == s(i + 1, j)],
    with M epochs per day, N days, and s = asleep (inside a band session) or awake.
    None when fewer than `min_nights` periods contain a session's wake: each session
    covers exactly one period, so a session straddling a period edge cannot hide a
    missing night.
    """
    start = end_ts_ms - days * DAY_MS
    covered = len({(wk - start - 1) // DAY_MS for _, wk in sessions if start < wk <= end_ts_ms})
    if covered < min_nights or days < 2:
        return None
    relevant = [(on, wk) for on, wk in sessions if wk > start and on < end_ts_ms]
    epoch = DAY_MS // epochs_per_day

    def asleep(t: int) -> bool:
        return any(on <= t < wk for on, wk in relevant)

    states = [[asleep(start + i * DAY_MS + j * epoch) for j in range(epochs_per_day)] for i in range(days)]
    agree = sum(states[i][j] == states[i + 1][j] for i in range(days - 1) for j in range(epochs_per_day))
    return -100 + 200 / (epochs_per_day * (days - 1)) * agree


def db_path(vault) -> Path:
    return Path(vault) / ".understory" / "biometrics.sqlite"


def night_metrics(vault, day: str) -> Optional[Dict[str, object]]:
    """The main sleep (longest total sleep) owned by Waking Day `day`, joined with its
    physiology row. None when biometrics.sqlite, the derived tables, or the night are absent."""
    path = db_path(vault)
    if not path.is_file():
        return None
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='night_physiology'").fetchone():
            return None
        row = conn.execute(
            "SELECT s.*, p.hr_min_bpm, p.hr_mean_bpm, p.day_hr_mean_bpm, p.dip_pct, p.rmssd_ms, p.beats_total,"
            " p.beats_kept, p.rejected_share FROM night_sleep s LEFT JOIN night_physiology p USING (onset_ts_ms)"
            " WHERE s.waking_day = ? ORDER BY s.total_sleep_min DESC NULLS LAST, s.onset_ts_ms DESC LIMIT 1",
            (day,),
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None


def _calendar_day(wake_ts_s: int) -> str:
    return dt.date.fromtimestamp(wake_ts_s).isoformat()


def recompute(conn: sqlite3.Connection, source_hash: str,
              waking_day: Optional[Callable[[int], str]] = None,
              taps: Optional[TapSource] = None) -> int:
    """Rebuild night_sleep and night_physiology from the copied rows. Returns the night count.

    A night belongs to the Waking Day its paired Awake tap opens: `waking_day`
    receives that tap in seconds (Pulse's unit). Without a paired Awake tap it
    belongs to the local calendar date of band wake. Band wake itself is never
    resolved through Pulse: it usually precedes the Awake tap, and Pulse gives such
    an instant to the previous Waking Day (review finding B1, day_evidence.operator_sleep).
    `taps(lo_ms, hi_ms)` returns (sleep_tap_seconds, awake_tap_seconds) inside
    the window; None leaves the tap offsets NULL.
    """
    resolve = waking_day or _calendar_day
    conn.executescript(NIGHT_SLEEP_SQL + NIGHT_PHYSIOLOGY_SQL)
    conn.execute("DELETE FROM night_sleep")
    conn.execute("DELETE FROM night_physiology")
    sessions = conn.execute(
        "SELECT onset_ts_ms, wake_ts_ms, device_id FROM sleep_sessions "
        "WHERE wake_ts_ms IS NOT NULL AND wake_ts_ms > onset_ts_ms ORDER BY onset_ts_ms"
    ).fetchall()
    for onset, wake, device in sessions:
        # Only transitions inside the session, as Gadgetbridge's XiaomiSleepSessionProvider
        # does: a previous night's last stage must never leak into this one (review B2).
        stages = conn.execute(
            "SELECT ts_ms, stage FROM sleep_stages WHERE device_id = ? AND ts_ms >= ? AND ts_ms < ? ORDER BY ts_ms",
            (device, onset, wake),
        ).fetchall()
        summary = sleep_summary(onset, wake, stage_segments(stages, onset, wake))
        to_onset = to_tap = None
        day = _calendar_day(wake // 1000)
        if taps is not None:
            window = PROVISIONAL_TAP_WINDOW_MIN * MS_PER_MIN
            sleep_taps, awake_taps = taps(onset - window, wake + window)
            to_onset, to_tap = tap_offsets(onset, wake, sleep_taps, awake_taps)
            _, awake_tap = pair_taps(onset, wake, sleep_taps, awake_taps)
            if awake_tap is not None:
                day = resolve(awake_tap // 1000)
        conn.execute(
            """INSERT OR REPLACE INTO night_sleep
               (onset_ts_ms, wake_ts_ms, waking_day, total_sleep_min, deep_min, light_min, rem_min,
                awake_min, deep_share, light_share, rem_share, waso_min, efficiency, midpoint_ts_ms,
                tap_to_onset_min, wake_to_tap_min, algo_version, source_hash)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (onset, wake, day, summary["total_sleep_min"], summary["deep_min"],
             summary["light_min"], summary["rem_min"], summary["awake_min"], summary["deep_share"],
             summary["light_share"], summary["rem_share"], summary["waso_min"], summary["efficiency"],
             summary["midpoint_ts_ms"], to_onset, to_tap, ALGO_VERSION, source_hash),
        )
        _physiology(conn, onset, wake, device, source_hash)
    spans = [(on, wk) for on, wk, _ in sessions]
    for onset, wake, _ in sessions:
        conn.execute("UPDATE night_sleep SET sri = ? WHERE onset_ts_ms = ?", (sri(spans, wake), onset))
    conn.commit()
    return len(sessions)
