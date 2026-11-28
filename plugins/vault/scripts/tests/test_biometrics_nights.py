#!/usr/bin/env python3
"""
test_biometrics_nights.py —— Contract tests for per-night sleep and physiology metrics.
Hand-computed answers on synthetic nights, plus the 2026-11-26 Band 10 night as a
literal fixture.
"""

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import biometrics_nights as bn
from ingest_biometrics import SCHEMA_SQL

# 2026-11-26 Xiaomi Smart Band 10 night (gb_export.db), stage transitions (ts_ms, stage).
REAL_ONSET, REAL_WAKE = 1795680900000, 1795704000000
REAL_STAGES = [
    (1795680900000, 3), (1795682280000, 2), (1795683060000, 3), (1795683360000, 2), (1795683660000, 3),
    (1795684920000, 2), (1795685220000, 2), (1795685400000, 3), (1795685940000, 2), (1795686060000, 3),
    (1795686600000, 3), (1795687020000, 2), (1795687200000, 2), (1795688640000, 4), (1795688820000, 3),
    (1795688880000, 3), (1795690020000, 3), (1795690680000, 4), (1795691040000, 3), (1795692000000, 3),
    (1795692360000, 3), (1795692720000, 5), (1795693200000, 3), (1795693320000, 5), (1795693380000, 3),
    (1795693440000, 3), (1795693980000, 5), (1795694040000, 3), (1795695120000, 2), (1795696800000, 3),
    (1795697100000, 4), (1795697280000, 4), (1795697460000, 3), (1795698660000, 3), (1795699320000, 5),
    (1795699740000, 3), (1795700400000, 4), (1795702320000, 3), (1795703220000, 4), (1795703580000, 3),
]

SYNTH_STAGES = [(0, 3), (60_000, 2), (180_000, 5), (240_000, 3)]


def _db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA_SQL)
    return conn


def _insert_night(conn, onset, wake, stages, device=1):
    conn.execute("INSERT INTO sleep_sessions (onset_ts_ms, device_id, wake_ts_ms, updated_at) VALUES (?,?,?,'t')",
                 (onset, device, wake))
    conn.executemany("INSERT INTO sleep_stages (ts_ms, device_id, stage, updated_at) VALUES (?,?,?,'t')",
                     [(t, device, s) for t, s in stages])


class TestSleep(unittest.TestCase):
    def test_segments_hold_until_next(self):
        self.assertEqual(bn.stage_segments(SYNTH_STAGES, 0, 300_000),
                         [(0, 60000, 3), (60000, 180000, 2), (180000, 240000, 5), (240000, 300000, 3)])

    def test_segments_clipped_to_session(self):
        stages = [(-60_000, 3), (120_000, 2), (400_000, 3)]
        self.assertEqual(bn.stage_segments(stages, 0, 300_000), [(0, 120000, 3), (120000, 300000, 2)])

    def test_summary_known_night(self):
        s = bn.sleep_summary(0, 300_000, bn.stage_segments(SYNTH_STAGES, 0, 300_000))
        self.assertEqual((s["total_sleep_min"], s["deep_min"], s["light_min"], s["rem_min"], s["awake_min"]),
                         (4.0, 2.0, 2.0, 0.0, 1.0))
        self.assertEqual(s["waso_min"], 1.0)
        self.assertAlmostEqual(s["efficiency"], 0.8)
        self.assertEqual(s["midpoint_ts_ms"], 150000)
        self.assertAlmostEqual(s["deep_share"], 0.5)

    def test_leading_trailing_awake_not_waso(self):
        stages = [(0, 5), (60_000, 3), (240_000, 5)]
        s = bn.sleep_summary(0, 300_000, bn.stage_segments(stages, 0, 300_000))
        self.assertEqual(s["waso_min"], 0.0)
        self.assertEqual(s["awake_min"], 2.0)

    def test_no_sleep_segments_gives_nulls(self):
        s = bn.sleep_summary(0, 300_000, [])
        self.assertIsNone(s["total_sleep_min"])
        self.assertIsNone(s["efficiency"])

    def test_real_night_totals(self):
        """Transition sums vs the band's own summary for 2026-11-26.

        Band summary (XIAOMI_SLEEP_TIME_SAMPLE): deep 87, light 233, REM 47, awake 18, total 367.
        Transition sums: deep 83 (-4), light 232 (-1), REM 53 (+6), awake 17 (-1), total 368 (+1).
        The band's summary is not the sum of its stage rows; both are kept (sleep_sessions holds
        the band's figures). This test pins the transition method, it does not claim agreement.
        """
        s = bn.sleep_summary(REAL_ONSET, REAL_WAKE, bn.stage_segments(REAL_STAGES, REAL_ONSET, REAL_WAKE))
        self.assertEqual((s["deep_min"], s["light_min"], s["rem_min"], s["awake_min"], s["total_sleep_min"]),
                         (83.0, 232.0, 53.0, 17.0, 368.0))

    def test_recompute_idempotent(self):
        conn = _db()
        _insert_night(conn, 0, 300_000, SYNTH_STAGES)
        self.assertEqual(bn.recompute(conn, "h1", waking_day=lambda s: "2026-11-26"), 1)
        first = conn.execute("SELECT * FROM night_sleep").fetchall()
        self.assertEqual(bn.recompute(conn, "h1", waking_day=lambda s: "unused"), 1)
        self.assertEqual(conn.execute("SELECT * FROM night_sleep").fetchall(), first)
        row = conn.execute("SELECT waking_day, total_sleep_min, algo_version, source_hash FROM night_sleep").fetchone()
        self.assertEqual(row, (bn._calendar_day(300), 4.0, bn.ALGO_VERSION, "h1"))

    def test_night_owned_by_paired_awake_tap(self):
        """Review B1: band wake precedes the Awake tap; Pulse would give that instant to the
        previous Waking Day. The night belongs to the day its Awake tap opens."""
        conn = _db()
        onset, wake = 10_000_000_000, 10_025_000_000
        _insert_night(conn, onset, wake, [(onset, 3)])
        seen = []
        tap_s = wake // 1000 + 900
        bn.recompute(conn, "h", waking_day=lambda s: seen.append(s) or "tap-day",
                     taps=lambda lo, hi: ([], [tap_s]))
        self.assertEqual(seen, [tap_s])
        self.assertEqual(conn.execute("SELECT waking_day FROM night_sleep").fetchone()[0], "tap-day")

    def test_no_awake_tap_uses_calendar_day_of_wake(self):
        conn = _db()
        _insert_night(conn, 0, 300_000, SYNTH_STAGES)
        seen = []
        bn.recompute(conn, "h", waking_day=lambda s: seen.append(s) or "x", taps=lambda lo, hi: ([], []))
        self.assertEqual(seen, [])
        self.assertEqual(conn.execute("SELECT waking_day FROM night_sleep").fetchone()[0], bn._calendar_day(300))

    def test_stageless_session_does_not_inherit_previous_night(self):
        """Review B2: a later session without stage rows must stay NULL, not borrow the
        previous night's last stage."""
        conn = _db()
        _insert_night(conn, 0, 300_000, SYNTH_STAGES)
        _insert_night(conn, 10_000_000, 38_800_000, [])
        bn.recompute(conn, "h")
        row = conn.execute("SELECT total_sleep_min, efficiency FROM night_sleep WHERE onset_ts_ms = 10000000").fetchone()
        self.assertEqual(row, (None, None))

    def test_late_first_stage_not_smeared(self):
        conn = _db()
        _insert_night(conn, 0, 300_000, SYNTH_STAGES)
        _insert_night(conn, 10_000_000, 10_600_000, [(10_120_000, 3)])
        bn.recompute(conn, "h")
        row = conn.execute("SELECT total_sleep_min FROM night_sleep WHERE onset_ts_ms = 10000000").fetchone()
        self.assertEqual(row, (8.0,))



class TestTaps(unittest.TestCase):
    ONSET, WAKE = 10_000_000_000, 10_025_000_000  # ms

    def offsets(self, sleeps_s, awakes_s):
        return bn.tap_offsets(self.ONSET, self.WAKE, sleeps_s, awakes_s)

    def test_tap_before_onset_and_after_wake(self):
        on_s, wk_s = self.ONSET // 1000, self.WAKE // 1000
        self.assertEqual(self.offsets([on_s - 20 * 60], [wk_s + 15 * 60]), (20.0, 15.0))

    def test_no_taps(self):
        self.assertEqual(self.offsets([], []), (None, None))

    def test_sleep_tap_outside_window(self):
        on_s = self.ONSET // 1000
        far = on_s - (bn.PROVISIONAL_TAP_WINDOW_MIN + 1) * 60
        self.assertEqual(self.offsets([far], []), (None, None))

    def test_awake_between_sleep_tap_and_onset(self):
        on_s = self.ONSET // 1000
        self.assertEqual(self.offsets([on_s - 40 * 60], [on_s - 10 * 60]), (None, None))

    def test_last_sleep_tap_wins(self):
        on_s = self.ONSET // 1000
        self.assertEqual(self.offsets([on_s - 60 * 60, on_s - 5 * 60], []), (5.0, None))

    def test_tap_after_onset_is_negative(self):
        """Review A8: taps on the other side of the band boundary are kept as negative offsets."""
        on_s, wk_s = self.ONSET // 1000, self.WAKE // 1000
        self.assertEqual(self.offsets([on_s + 5 * 60], [wk_s - 5 * 60]), (-5.0, -5.0))

    def test_closest_tap_wins(self):
        on_s = self.ONSET // 1000
        self.assertEqual(self.offsets([on_s - 30 * 60, on_s + 4 * 60], []), (-4.0, None))

    def test_sleep_tap_between_wake_and_awake_tap_blocks_pairing(self):
        wk_s = self.WAKE // 1000
        self.assertEqual(self.offsets([wk_s + 10 * 60], [wk_s + 60 * 60]), (None, None))

    def test_recompute_writes_tap_offsets(self):
        conn = _db()
        _insert_night(conn, self.ONSET, self.WAKE, [(self.ONSET, 3)])
        calls = []

        def taps(lo_ms, hi_ms):
            calls.append((lo_ms, hi_ms))
            return [self.ONSET // 1000 - 600], [self.WAKE // 1000 + 300]

        bn.recompute(conn, "h", waking_day=lambda s: "d", taps=taps)
        row = conn.execute("SELECT tap_to_onset_min, wake_to_tap_min FROM night_sleep").fetchone()
        self.assertEqual(row, (10.0, 5.0))
        window = bn.PROVISIONAL_TAP_WINDOW_MIN * bn.MS_PER_MIN
        self.assertEqual(calls, [(self.ONSET - window, self.WAKE + window)])



DAY = 86_400_000


class TestSRI(unittest.TestCase):
    def test_identical_nights_score_100(self):
        sessions = [(d * DAY + 3_600_000, d * DAY + 8 * 3_600_000) for d in range(8)]
        self.assertAlmostEqual(bn.sri(sessions, end_ts_ms=8 * DAY, days=7, min_nights=7), 100.0)

    def test_too_few_nights(self):
        sessions = [(d * DAY + 3_600_000, d * DAY + 8 * 3_600_000) for d in range(3)]
        self.assertIsNone(bn.sri(sessions, end_ts_ms=7 * DAY, days=7, min_nights=7))

    def test_straddling_session_does_not_cover_a_missing_night(self):
        """Review B5: 6 sessions in 7 days; one session straddles a bucket edge. Still None."""
        h = 3_600_000
        sessions = [(0 * DAY + h, 0 * DAY + 9 * h)] + [(d * DAY + h, d * DAY + 9 * h) for d in range(2, 6)]
        sessions.append((6 * DAY + h, 6 * DAY + 8.5 * h))
        end = int(6 * DAY + 8.5 * h)
        self.assertIsNone(bn.sri([(a, int(b)) for a, b in sessions], end_ts_ms=end, days=7, min_nights=7))

    def test_hand_computed_low_resolution(self):
        """4 epochs/day (6 h), 3 days. Day0 and day1 asleep in epoch 0, day2 in epoch 1.
        Agreements: day0/day1 = 4, day1/day2 = 2 -> SRI = -100 + 200/(4*2) * 6 = 50."""
        q = DAY // 4
        sessions = [(0, q), (DAY, DAY + q), (2 * DAY + q, 2 * DAY + 2 * q)]
        self.assertAlmostEqual(bn.sri(sessions, end_ts_ms=3 * DAY, days=3, min_nights=3, epochs_per_day=4), 50.0)

    def test_recompute_fills_sri(self):
        conn = _db()
        for d in range(bn.PROVISIONAL_SRI_DAYS + 1):
            _insert_night(conn, d * DAY + 3_600_000, d * DAY + 8 * 3_600_000, [(d * DAY + 3_600_000, 3)])
        bn.recompute(conn, "h", waking_day=lambda s: str(s))
        sris = [r[0] for r in conn.execute("SELECT sri FROM night_sleep ORDER BY onset_ts_ms")]
        self.assertIsNone(sris[0])
        self.assertAlmostEqual(sris[-1], 100.0)


def _beats(intervals, start=1_000_000):
    out, t = [start], start
    for iv in intervals:
        t += iv
        out.append(t)
    return out


class TestPhysiology(unittest.TestCase):
    N = bn.PROVISIONAL_MIN_CLEAN_BEATS + 200

    def test_constant_beats(self):
        cleaned, rejected, gaps = bn.clean_intervals(_beats([1000] * self.N))
        self.assertEqual((rejected, gaps), (0, 0))
        self.assertEqual(bn.rmssd_ms(cleaned), 0.0)
        hr_min, hr_mean = bn.night_hr(cleaned)
        self.assertAlmostEqual(hr_mean, 60.0)
        self.assertAlmostEqual(hr_min, 60.0)

    def test_alternating_intervals(self):
        cleaned, _, _ = bn.clean_intervals(_beats([1000, 1040] * (self.N // 2)))
        self.assertAlmostEqual(bn.rmssd_ms(cleaned), 40.0)

    def test_missed_beat_rejected(self):
        ivs = [1000] * self.N
        ivs[500] = 2000  # one missed beat: the interval doubles
        cleaned, rejected, gaps = bn.clean_intervals(_beats(ivs))
        self.assertEqual((rejected, gaps), (1, 0))
        self.assertEqual(bn.rmssd_ms(cleaned), 0.0)

    def test_gap_breaks_chain_not_counted(self):
        ivs = [1000] * self.N + [1_300_000] + [1000] * 10
        cleaned, rejected, gaps = bn.clean_intervals(_beats(ivs))
        self.assertEqual((rejected, gaps), (0, 1))

    def test_resync_artifact_rejected(self):
        ivs = [1000] * self.N + [40] + [1000] * 10
        _, rejected, _ = bn.clean_intervals(_beats(ivs))
        self.assertEqual(rejected, 1)

    def test_noisy_night_withholds_rmssd(self):
        cleaned, _, _ = bn.clean_intervals(_beats([1000] * self.N))
        self.assertIsNone(bn.rmssd_ms(cleaned, bn.PROVISIONAL_MAX_REJECTED_SHARE + 0.01))
        self.assertIsNone(bn.rmssd_ms(cleaned, None))
        self.assertEqual(bn.rmssd_ms(cleaned, bn.PROVISIONAL_MAX_REJECTED_SHARE), 0.0)

    def test_duplicate_timestamps_do_not_divide_by_zero(self):
        """Review A6."""
        cleaned, rejected, _ = bn.clean_intervals([1000] * 7 + [2000])
        self.assertEqual(rejected, 6)  # six 0 ms intervals are out of range; the 1000 ms one is its own reference

    def test_too_few_clean_beats(self):
        cleaned, _, _ = bn.clean_intervals(_beats([1000] * 50))
        self.assertIsNone(bn.rmssd_ms(cleaned))

    def test_dip(self):
        self.assertAlmostEqual(bn.dip_pct(54.0, 72.0), 25.0)
        self.assertIsNone(bn.dip_pct(54.0, None))
        self.assertIsNone(bn.dip_pct(None, 72.0))

    def test_recompute_physiology_row(self):
        conn = _db()
        onset = 50_000_000
        beats = _beats([1000] * self.N, start=onset)
        wake = beats[-1] + 1000
        _insert_night(conn, onset, wake, [(onset, 3)])
        conn.executemany("INSERT INTO heart_pulse (ts_ms, device_id, updated_at) VALUES (?, 1, 't')",
                         [(b,) for b in beats])
        conn.executemany("INSERT INTO activity_minute (ts_ms, device_id, heart_rate, updated_at) VALUES (?, 1, ?, 't')",
                         [(onset - (i + 1) * 60_000, 80) for i in range(bn.PROVISIONAL_DAY_MIN_MINUTES)])
        bn.recompute(conn, "h", waking_day=lambda s: "d")
        row = conn.execute("SELECT hr_min_bpm, hr_mean_bpm, day_hr_mean_bpm, dip_pct, rmssd_ms, beats_total,"
                           " beats_kept, rejected_share, algo_version FROM night_physiology").fetchone()
        self.assertAlmostEqual(row[1], 60.0)
        self.assertEqual(row[2], 80.0)
        self.assertAlmostEqual(row[3], 25.0)
        self.assertEqual(row[4], 0.0)
        self.assertEqual((row[5], row[6], row[7], row[8]), (self.N + 1, self.N, 0.0, bn.ALGO_VERSION))

    def test_no_beats_gives_nulls(self):
        conn = _db()
        _insert_night(conn, 0, 300_000, SYNTH_STAGES)
        bn.recompute(conn, "h", waking_day=lambda s: "d")
        row = conn.execute("SELECT hr_mean_bpm, rmssd_ms, beats_total, rejected_share FROM night_physiology").fetchone()
        self.assertEqual(row, (None, None, 0, None))

    @unittest.skipUnless(Path("~/Sync/gadgetbridge/gb_export.db").expanduser().exists(), "live export not present")
    def test_real_night_smoke(self):
        """2026-11-26 Band 10 night, live export.

        Observed (local-median cleaning): 15,612 beats, 19.7% rejected, 2 gaps,
        HR min 40.7 / mean 47.9 bpm, raw RMSSD 158 ms -> withheld (share > 0.15).
        """
        src = sqlite3.connect(f"file:{Path('~/Sync/gadgetbridge/gb_export.db').expanduser()}?mode=ro", uri=True)
        beats = [r[0] for r in src.execute(
            "SELECT TIMESTAMP FROM HEART_PULSE_SAMPLE WHERE TIMESTAMP BETWEEN ? AND ? ORDER BY TIMESTAMP",
            (REAL_ONSET, REAL_WAKE))]
        src.close()
        if not beats:
            self.skipTest("2026-11-26 night no longer in export")
        cleaned, rejected, gaps = bn.clean_intervals(beats)
        share = bn.rejected_share(cleaned, rejected, gaps)
        hr_min, hr_mean = bn.night_hr(cleaned)
        self.assertTrue(30 <= hr_min <= hr_mean <= 120)
        self.assertLess(share, 0.5)  # the last-accepted rule rejected 68%; the median rule must not cascade
        if share > bn.PROVISIONAL_MAX_REJECTED_SHARE:
            self.assertIsNone(bn.rmssd_ms(cleaned, share))


if __name__ == "__main__":
    unittest.main()
