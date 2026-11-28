# Tech Spec: Biometrics Units and Night Metrics

Status: approved design (2026-11-27). Next: `core:writing-plans`.

## 1. Problem Statement

`ingest_biometrics.py` copies a Gadgetbridge export (Xiaomi Smart Band 10) into
`.understory/biometrics.sqlite` column for column. Two limits:

1. **Mixed time units.** Observed in the 2026-11-26 export:

   | Source column | Unit |
   |---|---|
   | `XIAOMI_ACTIVITY_SAMPLE.TIMESTAMP` | seconds |
   | `XIAOMI_SLEEP_TIME_SAMPLE.TIMESTAMP`, `.WAKEUP_TIME` | milliseconds |
   | `XIAOMI_SLEEP_STAGE_SAMPLE.TIMESTAMP` | milliseconds |
   | `HEART_PULSE_SAMPLE.TIMESTAMP` | milliseconds |
   | `XIAOMI_DAILY_SUMMARY_SAMPLE.TIMESTAMP` | milliseconds |
   | `XIAOMI_DAILY_SUMMARY_SAMPLE.HR_MIN_TS`, `.HR_MAX_TS` (and by pattern `SPO2_*_TS`) | seconds |

   Any consumer must currently know each column's unit.

2. **No derived metrics.** Raw rows exist; nothing turns them into nightly sleep
   or physiology measures that Pulse, `wake_debrief`, or the Waking Day
   fallback could read.

No module reads `biometrics.sqlite` today, so the schema can change freely.

## 2. Evidence (one night, 2026-11-26; n = 1)

- `HEART_PULSE_SAMPLE` behaves as a per-beat timestamp stream (**inferred, not
  confirmed in Gadgetbridge source**): 16,765 of 16,767 inter-row deltas are
  multiples of 40 ms (25 Hz sampling); 89% fall in 520–1,480 ms (40–115 bpm);
  11% fall in 1,500–3,000 ms, consistent with missed beats. Rows exist only
  inside the sleep window (08:38–15:02 UTC).
- `HEART_RR_INTERVAL_SAMPLE`, `GENERIC_HRV_VALUE_SAMPLE`, `XIAOMI_MANUAL_SAMPLE`:
  0 rows.
- Activity heart rate valid in 404 / 1,053 minutes; SpO₂ in 0; stress in 125.
- `XIAOMI_DAILY_SUMMARY_SAMPLE.TIMEZONE = 4`, hypothesised as 15-minute units
  (UTC+1, Rome). **Unverified.**
- Sleep session: start 08:15 UTC, wake 14:40 UTC, total 367 min
  (deep 87, light 233, REM 47), awake 18 min. Stage rows are transitions
  (stage holds until the next row). Stage codes: 2 deep, 3 light, 4 REM,
  5 awake (from `STAGE_LABELS`, citing Gadgetbridge `SleepDetailsParser`).

### 2.1 Verified semantics

Source: Gadgetbridge `bd56cf31027d47e496b913da7af183f4345a1745` (2026-11-24), codeberg.org/Freeyourgadget/Gadgetbridge. Paths below are under `app/src/main/java/nodomain/freeyourgadget/gadgetbridge/service/devices/xiaomi/`.

1. Verified in Gadgetbridge source: `XiaomiDailySummarySample.timezone` is a signed byte in 15-minute blocks — `activity/XiaomiActivityFileId.java:111` (`final int tz = buf.get(); // 15 min blocks`), copied by `activity/impl/DailySummaryParser.java:180`. So `TIMEZONE = 4` is UTC+01:00, `tz_offset_min = 15 × TIMEZONE`.
2. Verified in Gadgetbridge source: `HeartPulseSample` rows are individual heartbeats reconstructed from the band's RR intervals during sleep — `activity/impl/SleepDetailsParser.java:242-262`. Each interval is one unsigned byte in 10 ms units (so 10 ms stored resolution, 2,550 ms maximum interval); the observed 40 ms granularity is the band's own. When the running beat clock drifts more than 30 s from a packet's RTC timestamp, the parser inserts a resync beat at that timestamp (`:245-251`), which creates an **artificial interval** across the resync. Interval cleaning must treat any interval outside the physiological range as a chain break, not a beat.
3. Verified in Gadgetbridge source: `hrMinTs`, `hrMaxTs`, `spo2MinTs`, `spo2MaxTs` are raw device `int32` values stored without conversion — `activity/impl/DailySummaryParser.java:61,63,81,83` — i.e. epoch **seconds** (observed `HR_MIN_TS = 1795690879` falls inside the 2026-11-26 sleep window, consistent with UTC seconds). The row `TIMESTAMP` is `fileId.getTimestamp().getTime()` (`:179`), milliseconds.

Also confirmed: sleep `TIMESTAMP`/`WAKEUP_TIME` are `seconds × 1000` (`SleepDetailsParser.java:121-122`); stage timestamps are `ts × 1000` (`:299`). `BaseActivitySummary.startTime`/`endTime` are greenDAO `Date` properties (`GBDaoGenerator.java:1927-1928`), which greenDAO persists as epoch milliseconds (greenDAO convention, not visible in this repository).

## 3. Proposed Architecture & Seams

### 3.1 Units at ingest

- Every time column in `biometrics.sqlite` is integer milliseconds UTC, named
  `*_ts_ms`. The unit is part of the name.
- A declarative per-column unit map (`s` or `ms`) drives conversion during
  copy. An unmapped time column fails the ingest loudly; it never passes through
  unconverted.
- Each row carries the device timezone offset when the source provides it
  (`tz_offset_min`), so local time is derivable without guessing.
- Schema version bump (`PRAGMA user_version`). On mismatch the ingest drops and
  rebuilds `biometrics.sqlite` from the source export. The database is a
  projection of `gb_export.db`; no row migration.

### 3.2 Derived tables (recomputed each ingest)

Both tables are fully recomputed after every non-skipped ingest. Every row
carries `algo_version` and `source_hash`.

**`night_sleep`** — one row per band sleep session:

- `onset_ts_ms`, `wake_ts_ms`, `waking_day`: the Waking Day opened by the paired
  Awake tap (Pulse resolves the tap time), else the local calendar date of band
  wake. Band wake is never resolved through Pulse directly: it usually precedes
  the Awake tap and Pulse would give it to the previous day (review B1).
- total sleep, minutes and share per stage
- WASO (awake minutes between onset and final wake)
- sleep efficiency = total sleep / time in bed window
- sleep midpoint
- when Pulse taps exist for that night: `tap_to_onset_min` (Sleep tap → band
  onset) and `wake_to_tap_min` (band wake → Awake tap); null otherwise
- Sleep Regularity Index across nights: added once enough nights exist (window
  is a free parameter)

**`night_physiology`** — one row per band sleep session:

- nocturnal heart rate minimum and mean, from beat intervals
- nocturnal dip relative to a daytime reference
- RMSSD from beat intervals after artifact rejection
- quality fields: beats kept, share of intervals rejected, so a weak night is
  visible as weak, never silently averaged in

### 3.3 Read access

Pulse reads `activity.sqlite` read-only for tap joins. Consumers read the
derived tables through `telemetry_port`, matching the existing optional-module
boundary (`projection.TELEMETRY_SYNC_FILES`).

## 4. Implementation Decisions

- **BUILD**, standard library plus numpy (already in the vault venv). Approved
  2026-11-27. Candidates rejected:

  | Candidate | License | Reason |
  |---|---|---|
  | hrv-analysis 1.0.6 | GPL-3 | license; pandas/scipy/astropy/matplotlib |
  | neurokit2 0.3.0 | MIT | heavy stack for ~5 formulas |
  | pyhrv 0.5.0 | none in metadata | license unclear |
  | pyActigraphy 1.2.2 | GPL-3 | license; last release 2024-06 |
  | sleepecg 0.6.0 | none in metadata | targets raw ECG |

- Formulas cite their primary sources in docstrings (verify before
  implementation): RMSSD — Task Force of the ESC and NASPE, *Circulation*
  93(5):1043–1065, 1996; Sleep Regularity Index — Phillips et al.,
  *Scientific Reports* 7:3216, 2017.
- Derived computation lives in its own module, separate from the copy step, so
  the copy stays mechanical and the metrics can be re-run without re-reading the
  export.

### Free parameters (calibrate on data, do not hardcode as truths)

- beat-interval rejection rule and its tolerance
- minimum clean beats (or clean-minute coverage) for a valid RMSSD
- night definition for naps and split sleep
- daytime reference window for the nocturnal dip
- SRI window length and minimum nights
- timezone unit interpretation (verify against Gadgetbridge source first)

## 5. Testing Strategy

- Unit contract: a synthetic export mixing seconds and milliseconds produces
  only `*_ts_ms` columns with correct values; an unmapped time column fails.
- Rebuild contract: an old-schema `biometrics.sqlite` is rebuilt, not mixed.
- Metric contracts on synthetic nights with hand-computed answers: stage
  durations from transitions, WASO, efficiency, midpoint, RMSSD on a known
  interval series, rejection share on a series with injected missed beats.
- Tap join: with and without Pulse taps; no taps yields nulls, not zeros.
- Idempotence: re-running on the same export yields identical derived rows.
- `bin/check-vault` exit 0 and `bin/sync-vault-scripts --check` parity.

## 6. Out of Scope

- Pulse consuming band data as a Waking Day fallback (needs its own ADR after a
  week of tap-vs-band comparison).
- Pulse-linked metrics (heart rate during work blocks, post–Off-the-rails
  nights).
- Activity-derived metrics (sedentary bouts, cadence), SpO₂, stress analytics.
- Validation of Band 10 accuracy against a reference device.
- Multiple devices: `night_sleep` and `night_physiology` key on `onset_ts_ms` alone; two devices recording the same onset would overwrite each other. One band today.

## 7. Operational Notes

- Rollout: deploy, the LaunchAgent's next trigger rebuilds the database.
  Manual trigger: `launchctl kickstart gui/$(id -u)/com.berkcalisir.fieldkit.biometrics`.
- ADR to draft for the settled decisions (ms-UTC canonical unit, derived tables
  as recomputed projections, BUILD verdict).
