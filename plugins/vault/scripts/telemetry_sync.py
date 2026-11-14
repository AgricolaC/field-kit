#!/usr/bin/env python3
"""
telemetry_sync.py —— Understory Narrative Recall & Calibrated Telemetry Engine.

Implements ADR 0021 and Understory Telemetry Spec:
- Idempotently syncs daily cockpit frontmatters into .understory/telemetry.sqlite.
- Extracts biometrics, habits (including oral hygiene), and Catholic effort telemetry.
- Computes 7-day and 30-day moving averages and habit adherence rates.
- Computes Pearson correlation coefficients across biometrics and effort dimensions.
- Exports compact JSON telemetry (< 50 tokens) for LLM reasoning and quarterly audits.
- Evaluates narrative recall against validated rubrics to infer baseline scores (1-10)
  and draft concise qualitative proof lines.

Standard library Python only per ADR-0001.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

try:
    import vault_root
except ImportError:
    vault_root = None  # type: ignore

EFFORT_DIMENSIONS = (
    "vitality",
    "intellectual-depth",
    "strategic-agency",
    "character-integrity",
    "relational-presence",
    "attentional-slack",
)

HABIT_KEYS = (
    "sleep_anchor",
    "deep_focus",
    "physical_movement",
    "concept_synthesis",
    "oral_hygiene",
)

HABIT_YAML_MAP = {
    "sleep-anchor": "sleep_anchor",
    "deep-focus": "deep_focus",
    "physical-movement": "physical_movement",
    "concept-synthesis": "concept_synthesis",
    "oral-hygiene": "oral_hygiene",
}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS daily_summary (
    date TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    wake_time TEXT,
    sleep_time TEXT,
    sleep_duration_hours REAL,
    sleep_quality INTEGER,
    sleep_anchor INTEGER NOT NULL,
    deep_focus INTEGER NOT NULL,
    physical_movement INTEGER NOT NULL,
    concept_synthesis INTEGER NOT NULL,
    oral_hygiene INTEGER NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS effort_telemetry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    dimension TEXT NOT NULL,
    score INTEGER NOT NULL,
    proof TEXT NOT NULL,
    inferred_baseline INTEGER,
    FOREIGN KEY(date) REFERENCES daily_summary(date) ON DELETE CASCADE,
    UNIQUE(date, dimension)
);

CREATE INDEX IF NOT EXISTS idx_telemetry_date ON effort_telemetry(date);
CREATE INDEX IF NOT EXISTS idx_telemetry_dimension ON effort_telemetry(dimension);
"""


def get_connection(db_path: Union[str, Path]) -> sqlite3.Connection:
    """Connect to SQLite database with foreign keys enabled."""
    db_file = Path(db_path).resolve()
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def ensure_schema(db_path: Union[str, Path], vault_path: Optional[Path] = None) -> None:
    """Ensures that the telemetry schema and tables exist in the SQLite database."""
    db_file = Path(db_path).resolve()
    db_file.parent.mkdir(parents=True, exist_ok=True)

    # Check for migration file if available
    migration_sql = None
    search_paths = []
    if vault_path:
        search_paths.append(vault_path / ".understory" / "migrations" / "001_telemetry.sql")
        search_paths.append(vault_path / ".understory" / "scripts" / "migrations" / "001_telemetry.sql")
    search_paths.append(SCRIPTS_DIR.parent / "migrations" / "001_telemetry.sql")
    search_paths.append(SCRIPTS_DIR / "migrations" / "001_telemetry.sql")

    for p in search_paths:
        if p.exists():
            try:
                migration_sql = p.read_text(encoding="utf-8")
                break
            except Exception:
                pass

    sql_to_run = migration_sql or SCHEMA_SQL
    conn = get_connection(db_file)
    try:
        conn.executescript(sql_to_run)
        conn.commit()
    finally:
        conn.close()


def _clean_yaml_val(val: str) -> str:
    """Strip quotes and trailing comments from YAML scalar value."""
    # Strip comments first
    comment_idx = val.find("#")
    if comment_idx != -1:
        val = val[:comment_idx]
    return val.strip().strip('"').strip("'")


def _parse_bool(val: Any) -> int:
    """Parse boolean value from YAML scalar string or bool."""
    if isinstance(val, bool):
        return 1 if val else 0
    if isinstance(val, (int, float)):
        return 1 if val > 0 else 0
    cleaned = _clean_yaml_val(str(val)).lower()
    return 1 if cleaned in ("true", "1", "yes", "on") else 0


def parse_daily_note(
    content_or_path: Union[str, Path],
    fallback_date: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Parses a daily cockpit note (or raw markdown string) extracting:
    - date, status
    - biometrics (wake-time, sleep-time, sleep-duration-hours, sleep-quality)
    - habits (sleep-anchor, deep-focus, physical-movement, concept-synthesis, oral-hygiene)
    - effort-telemetry (score, proof, inferred_baseline)
    - narrative_recall text from '## 3. Daily Narrative & Operational Recall'
    """
    if isinstance(content_or_path, Path) or (
        isinstance(content_or_path, str) and "\n" not in content_or_path and Path(content_or_path).exists()
    ):
        file_path = Path(content_or_path)
        content = file_path.read_text(encoding="utf-8")
        if not fallback_date:
            m = re.search(r"(\d{4}-\d{2}-\d{2})", file_path.name)
            if m:
                fallback_date = m.group(1)
    else:
        content = str(content_or_path)

    # 1. Extract frontmatter
    fm_text = ""
    body_text = content
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            fm_text = parts[1]
            body_text = parts[2]

    # Extract date
    date_val = fallback_date or date.today().isoformat()
    m_date = re.search(r"^date:\s*([^\n]+)", fm_text, re.MULTILINE)
    if m_date:
        extracted = _clean_yaml_val(m_date.group(1))
        if extracted and not extracted.startswith("<%"):
            date_val = extracted

    # Extract status
    status_val = "active"
    m_status = re.search(r"^status:\s*([^\n]+)", fm_text, re.MULTILINE)
    if m_status:
        extracted = _clean_yaml_val(m_status.group(1))
        if extracted:
            status_val = extracted

    # Extract biometrics
    wake_time = None
    sleep_time = None
    sleep_duration_hours = None
    sleep_quality = None

    biometrics_match = re.search(r"^biometrics:[ \t]*\n((?:[ \t]+[^\n]+\n)+)", fm_text, re.MULTILINE)
    if biometrics_match:
        b_block = biometrics_match.group(1)
        m_w = re.search(r"^[ \t]*wake-time:[ \t]*([^\n]*)$", b_block, re.MULTILINE)
        if m_w:
            w_val = _clean_yaml_val(m_w.group(1))
            if w_val.lower() not in ("", "null", "~"):
                wake_time = w_val

        m_s = re.search(r"^[ \t]*sleep-time:[ \t]*([^\n]*)$", b_block, re.MULTILINE)
        if m_s:
            s_val = _clean_yaml_val(m_s.group(1))
            if s_val.lower() not in ("", "null", "~"):
                sleep_time = s_val

        m_d = re.search(r"^[ \t]*sleep-duration-hours:[ \t]*([^\n]*)$", b_block, re.MULTILINE)
        if m_d:
            d_val = _clean_yaml_val(m_d.group(1))
            try:
                sleep_duration_hours = float(d_val)
            except (ValueError, TypeError):
                pass

        m_q = re.search(r"^[ \t]*sleep-quality:[ \t]*([^\n]*)$", b_block, re.MULTILINE)
        if m_q:
            q_val = _clean_yaml_val(m_q.group(1))
            # Handle possible '85/100' or '85'
            q_val = q_val.split("/")[0].strip()
            try:
                sleep_quality = int(float(q_val))
            except (ValueError, TypeError):
                pass

    # Extract habits
    habits: Dict[str, int] = {k: 0 for k in HABIT_KEYS}
    habits_match = re.search(r"^habits:\s*\n((?:[ \t]+[^\n]+\n)+)", fm_text, re.MULTILINE)
    if habits_match:
        h_block = habits_match.group(1)
        for yml_key, col_key in HABIT_YAML_MAP.items():
            m_h = re.search(rf"{yml_key}:\s*([^\n]+)", h_block)
            if m_h:
                habits[col_key] = _parse_bool(m_h.group(1))

    # Extract effort-telemetry
    effort_telemetry: Dict[str, Dict[str, Any]] = {}
    effort_match = re.search(r"^effort-telemetry:\s*\n((?:[ \t]+[^\n]+\n?)+)", fm_text, re.MULTILINE)
    if effort_match:
        e_block = effort_match.group(1)
        for dim in EFFORT_DIMENSIONS:
            # Match dimension block
            dim_pattern = rf"^[ \t]+{re.escape(dim)}:\s*\n((?:[ \t]{{4,}}[^\n]+\n?)+)"
            dim_match = re.search(dim_pattern, e_block, re.MULTILINE)
            score_val = None
            proof_val = ""
            inferred_val = None

            if dim_match:
                sub_block = dim_match.group(1)
                m_score = re.search(r"score:\s*([^\n]+)", sub_block)
                if m_score:
                    sv = _clean_yaml_val(m_score.group(1))
                    try:
                        score_val = int(sv)
                    except (ValueError, TypeError):
                        pass

                m_proof = re.search(r"proof:\s*([^\n]+)", sub_block)
                if m_proof:
                    proof_val = _clean_yaml_val(m_proof.group(1))

                m_inf = re.search(r"inferred(?:-baseline|_baseline)?:\s*([^\n]+)", sub_block)
                if m_inf:
                    iv = _clean_yaml_val(m_inf.group(1))
                    try:
                        inferred_val = int(iv)
                    except (ValueError, TypeError):
                        pass

            effort_telemetry[dim] = {
                "score": score_val,
                "proof": proof_val,
                "inferred_baseline": inferred_val,
            }

    # Extract narrative recall from body
    narrative_recall = ""
    # Look for section ## 3. Daily Narrative & Operational Recall or ## 3. Daily Narrative
    recall_match = re.search(
        r"##\s+3\.\s+Daily Narrative[^\n]*\n(.*?)(?=\n##|\Z)",
        body_text,
        re.DOTALL | re.IGNORECASE,
    )
    if recall_match:
        raw_recall = recall_match.group(1).strip()
        clean_recall = re.sub(r"<!--.*?-->", "", raw_recall, flags=re.DOTALL).strip()
        narrative_recall = clean_recall
    else:
        # Fallback for older notes lacking section 3: inspect biological ground truth and execution sections
        fallback_parts = []
        for sec_name in ("Biological Ground Truth", "Daily Deliverables", "Daily Scratchpad"):
            m = re.search(rf"##\s+\d+\.\s+{re.escape(sec_name)}[^\n]*\n(.*?)(?=\n##|\Z)", body_text, re.DOTALL | re.IGNORECASE)
            if m:
                clean_part = re.sub(r"<!--.*?-->", "", m.group(1), flags=re.DOTALL).strip()
                if clean_part:
                    fallback_parts.append(clean_part)
        if fallback_parts:
            narrative_recall = "\n".join(fallback_parts)

    return {
        "date": date_val,
        "status": status_val,
        "wake_time": wake_time,
        "sleep_time": sleep_time,
        "sleep_duration_hours": sleep_duration_hours,
        "sleep_quality": sleep_quality,
        "habits": habits,
        "effort_telemetry": effort_telemetry,
        "narrative_recall": narrative_recall,
    }


def sync_vault(
    vault_path: Union[str, Path],
    db_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """
    Idempotently scans 40_Journal/*.md notes, parses YAML frontmatter and biometrics/effort,
    and upserts into .understory/telemetry.sqlite.
    """
    v_path = Path(vault_path).resolve()
    from operator_profile import load_profile, sync_habits
    if load_profile(v_path) is not None:
        if db_path is not None:
            raise ValueError('Profil gözlemleri yalnızca vault içindeki .understory deposuna yazılır.')
        observations = sync_habits(v_path)
        return {'notes_synced': observations['updated'], 'effort_records_synced': 0,
                'habit_observations': observations,
                'db_path': str(v_path / '.understory/telemetry.sqlite')}
    target_db = Path(db_path).resolve() if db_path else v_path / ".understory" / "telemetry.sqlite"
    ensure_schema(target_db, vault_path=v_path)

    journal_dir = v_path / "40_Journal"
    if not journal_dir.exists():
        return {"notes_synced": 0, "effort_records_synced": 0, "db_path": str(target_db)}

    notes = sorted(journal_dir.glob("*.md"))
    date_regex = re.compile(r"^\d{4}-\d{2}-\d{2}\.md$")
    valid_notes = [n for n in notes if date_regex.match(n.name)]

    conn = get_connection(target_db)
    notes_synced = 0
    effort_synced = 0

    try:
        for note_file in valid_notes:
            parsed = parse_daily_note(note_file)
            note_date = parsed["date"]
            status = parsed["status"]
            wake_time = parsed["wake_time"]
            sleep_time = parsed["sleep_time"]
            sleep_duration = parsed["sleep_duration_hours"]
            sleep_quality = parsed["sleep_quality"]
            habits = parsed["habits"]
            effort = parsed["effort_telemetry"]

            conn.execute(
                """
                INSERT INTO daily_summary (
                    date, status, wake_time, sleep_time, sleep_duration_hours, sleep_quality,
                    sleep_anchor, deep_focus, physical_movement, concept_synthesis, oral_hygiene, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(date) DO UPDATE SET
                    status=excluded.status,
                    wake_time=excluded.wake_time,
                    sleep_time=excluded.sleep_time,
                    sleep_duration_hours=excluded.sleep_duration_hours,
                    sleep_quality=excluded.sleep_quality,
                    sleep_anchor=excluded.sleep_anchor,
                    deep_focus=excluded.deep_focus,
                    physical_movement=excluded.physical_movement,
                    concept_synthesis=excluded.concept_synthesis,
                    oral_hygiene=excluded.oral_hygiene,
                    updated_at=CURRENT_TIMESTAMP;
                """,
                (
                    note_date,
                    status,
                    wake_time,
                    sleep_time,
                    sleep_duration,
                    sleep_quality,
                    habits.get("sleep_anchor", 0),
                    habits.get("deep_focus", 0),
                    habits.get("physical_movement", 0),
                    habits.get("concept_synthesis", 0),
                    habits.get("oral_hygiene", 0),
                ),
            )
            notes_synced += 1

            for dim, d_data in effort.items():
                score = d_data.get("score")
                proof = d_data.get("proof") or ""
                inferred = d_data.get("inferred_baseline")
                if score is not None or proof:
                    conn.execute(
                        """
                        INSERT INTO effort_telemetry (
                            date, dimension, score, proof, inferred_baseline
                        ) VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT(date, dimension) DO UPDATE SET
                            score=excluded.score,
                            proof=excluded.proof,
                            inferred_baseline=COALESCE(excluded.inferred_baseline, effort_telemetry.inferred_baseline);
                        """,
                        (note_date, dim, score if score is not None else 0, proof, inferred),
                    )
                    effort_synced += 1

        conn.commit()
    finally:
        conn.close()

    return {
        "notes_synced": notes_synced,
        "effort_records_synced": effort_synced,
        "db_path": str(target_db),
    }


def compute_stats(
    db_or_conn: Union[str, Path, sqlite3.Connection],
    ref_date: Optional[Union[str, date]] = None,
) -> Dict[str, Any]:
    """
    Computes 7-day and 30-day moving averages and habit adherence rates.
    """
    should_close = False
    if isinstance(db_or_conn, (str, Path)):
        conn = get_connection(db_or_conn)
        should_close = True
    else:
        conn = db_or_conn

    try:
        cur = conn.cursor()
        # Find reference date
        if ref_date:
            r_dt = date.fromisoformat(str(ref_date))
        else:
            cur.execute("SELECT MAX(date) FROM daily_summary")
            row = cur.fetchone()
            if row and row[0]:
                r_dt = date.fromisoformat(row[0])
            else:
                r_dt = date.today()

        def _calc_window(days: int) -> Dict[str, Any]:
            start_date = (r_dt - timedelta(days=days - 1)).isoformat()
            end_date = r_dt.isoformat()

            # Query daily_summary in window
            cur.execute(
                """
                SELECT
                    COUNT(*),
                    AVG(sleep_duration_hours),
                    AVG(sleep_quality),
                    AVG(sleep_anchor),
                    AVG(deep_focus),
                    AVG(physical_movement),
                    AVG(concept_synthesis),
                    AVG(oral_hygiene)
                FROM daily_summary
                WHERE date >= ? AND date <= ?
                """,
                (start_date, end_date),
            )
            s_row = cur.fetchone() or (0, 0, 0, 0, 0, 0, 0, 0)
            count = s_row[0] or 0
            sleep_dur = round(s_row[1] or 0.0, 2)
            sleep_qual = round(s_row[2] or 0.0, 1)
            habits_rate = {
                "sleep_anchor": round(s_row[3] or 0.0, 2),
                "deep_focus": round(s_row[4] or 0.0, 2),
                "physical_movement": round(s_row[5] or 0.0, 2),
                "concept_synthesis": round(s_row[6] or 0.0, 2),
                "oral_hygiene": round(s_row[7] or 0.0, 2),
            }

            # Query vitality average
            cur.execute(
                """
                SELECT AVG(score)
                FROM effort_telemetry
                WHERE dimension = 'vitality' AND date >= ? AND date <= ? AND score > 0
                """,
                (start_date, end_date),
            )
            v_row = cur.fetchone()
            vitality_avg = round(v_row[0] or 0.0, 2)

            # Query all dimensions
            cur.execute(
                """
                SELECT dimension, AVG(score)
                FROM effort_telemetry
                WHERE date >= ? AND date <= ? AND score > 0
                GROUP BY dimension
                """,
                (start_date, end_date),
            )
            dim_avgs = {dim: 0.0 for dim in EFFORT_DIMENSIONS}
            for d_name, d_avg in cur.fetchall():
                if d_name in dim_avgs:
                    dim_avgs[d_name] = round(d_avg or 0.0, 2)

            return {
                "days_count": count,
                "start_date": start_date,
                "end_date": end_date,
                "vitality_avg": vitality_avg,
                "sleep_duration_avg": sleep_dur,
                "sleep_quality_avg": sleep_qual,
                "habits": habits_rate,
                "dimensions": dim_avgs,
            }

        return {
            "ref_date": r_dt.isoformat(),
            "7d": _calc_window(7),
            "30d": _calc_window(30),
        }
    finally:
        if should_close:
            conn.close()


def _pearson_correlation(x_vals: List[float], y_vals: List[float]) -> float:
    """Computes standard Pearson correlation coefficient."""
    n = len(x_vals)
    if n < 2:
        return 0.0

    mean_x = sum(x_vals) / n
    mean_y = sum(y_vals) / n

    numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(x_vals, y_vals))
    denom_x = sum((x - mean_x) ** 2 for x in x_vals)
    denom_y = sum((y - mean_y) ** 2 for y in y_vals)

    denominator = math.sqrt(denom_x * denom_y)
    if denominator == 0:
        return 0.0
    return round(numerator / denominator, 3)


def _classify_correlation(r: float) -> str:
    abs_r = abs(r)
    sign = "positive" if r >= 0 else "negative"
    if abs_r >= 0.7:
        strength = "strong"
    elif abs_r >= 0.4:
        strength = "moderate"
    elif abs_r >= 0.2:
        strength = "weak"
    else:
        return "negligible"
    return f"{strength} {sign}"


def compute_correlations(
    db_or_conn: Union[str, Path, sqlite3.Connection],
) -> List[Dict[str, Any]]:
    """
    Computes Pearson correlation coefficients across key biometrics and effort dimensions.
    """
    should_close = False
    if isinstance(db_or_conn, (str, Path)):
        conn = get_connection(db_or_conn)
        should_close = True
    else:
        conn = db_or_conn

    try:
        cur = conn.cursor()
        results: List[Dict[str, Any]] = []

        # 1. sleep_duration vs vitality
        cur.execute("""
            SELECT s.sleep_duration_hours, e.score
            FROM daily_summary s
            JOIN effort_telemetry e ON s.date = e.date
            WHERE e.dimension = 'vitality' AND s.sleep_duration_hours IS NOT NULL AND e.score > 0
        """)
        rows = cur.fetchall()
        if rows:
            xs = [float(r[0]) for r in rows]
            ys = [float(r[1]) for r in rows]
            r = _pearson_correlation(xs, ys)
            results.append({
                "pair": "sleep_duration vs vitality",
                "r": r,
                "n": len(rows),
                "interpretation": _classify_correlation(r),
            })

        # 2. sleep_duration vs attentional-slack
        cur.execute("""
            SELECT s.sleep_duration_hours, e.score
            FROM daily_summary s
            JOIN effort_telemetry e ON s.date = e.date
            WHERE e.dimension = 'attentional-slack' AND s.sleep_duration_hours IS NOT NULL AND e.score > 0
        """)
        rows = cur.fetchall()
        if rows:
            xs = [float(r[0]) for r in rows]
            ys = [float(r[1]) for r in rows]
            r = _pearson_correlation(xs, ys)
            results.append({
                "pair": "sleep_duration vs attentional-slack",
                "r": r,
                "n": len(rows),
                "interpretation": _classify_correlation(r),
            })

        # 3. sleep_anchor vs vitality
        cur.execute("""
            SELECT s.sleep_anchor, e.score
            FROM daily_summary s
            JOIN effort_telemetry e ON s.date = e.date
            WHERE e.dimension = 'vitality' AND e.score > 0
        """)
        rows = cur.fetchall()
        if rows:
            xs = [float(r[0]) for r in rows]
            ys = [float(r[1]) for r in rows]
            r = _pearson_correlation(xs, ys)
            results.append({
                "pair": "sleep_anchor vs vitality",
                "r": r,
                "n": len(rows),
                "interpretation": _classify_correlation(r),
            })

        # 4. deep_focus vs intellectual-depth
        cur.execute("""
            SELECT s.deep_focus, e.score
            FROM daily_summary s
            JOIN effort_telemetry e ON s.date = e.date
            WHERE e.dimension = 'intellectual-depth' AND e.score > 0
        """)
        rows = cur.fetchall()
        if rows:
            xs = [float(r[0]) for r in rows]
            ys = [float(r[1]) for r in rows]
            r = _pearson_correlation(xs, ys)
            results.append({
                "pair": "deep_focus vs intellectual-depth",
                "r": r,
                "n": len(rows),
                "interpretation": _classify_correlation(r),
            })

        # 5. physical_movement vs vitality
        cur.execute("""
            SELECT s.physical_movement, e.score
            FROM daily_summary s
            JOIN effort_telemetry e ON s.date = e.date
            WHERE e.dimension = 'vitality' AND e.score > 0
        """)
        rows = cur.fetchall()
        if rows:
            xs = [float(r[0]) for r in rows]
            ys = [float(r[1]) for r in rows]
            r = _pearson_correlation(xs, ys)
            results.append({
                "pair": "physical_movement vs vitality",
                "r": r,
                "n": len(rows),
                "interpretation": _classify_correlation(r),
            })

        # 6. sleep_quality vs vitality
        cur.execute("""
            SELECT s.sleep_quality, e.score
            FROM daily_summary s
            JOIN effort_telemetry e ON s.date = e.date
            WHERE e.dimension = 'vitality' AND s.sleep_quality IS NOT NULL AND e.score > 0
        """)
        rows = cur.fetchall()
        if rows:
            xs = [float(r[0]) for r in rows]
            ys = [float(r[1]) for r in rows]
            r = _pearson_correlation(xs, ys)
            results.append({
                "pair": "sleep_quality vs vitality",
                "r": r,
                "n": len(rows),
                "interpretation": _classify_correlation(r),
            })

        return results
    finally:
        if should_close:
            conn.close()


def export_compact_json(
    db_or_conn: Union[str, Path, sqlite3.Connection],
    days: int = 7,
    ref_date: Optional[Union[str, date]] = None,
) -> str:
    """
    Exports compact JSON telemetry (< 50 tokens) for AI agent consumption.
    """
    stats = compute_stats(db_or_conn, ref_date=ref_date)
    window_key = f"{days}d" if f"{days}d" in stats else "7d"
    w = stats[window_key]

    dim_abbr = {
        "vitality": "vit",
        "intellectual-depth": "depth",
        "strategic-agency": "agency",
        "character-integrity": "integ",
        "relational-presence": "rel",
        "attentional-slack": "slack",
    }
    dims_compact = {dim_abbr.get(k, k): v for k, v in w["dimensions"].items()}

    compact_payload = {
        "days": days,
        "ref": stats["ref_date"],
        "vitality_avg": w["vitality_avg"],
        "sleep_dur": w["sleep_duration_avg"],
        "sleep_qual": w["sleep_quality_avg"],
        "habits": {
            "sleep": w["habits"]["sleep_anchor"],
            "focus": w["habits"]["deep_focus"],
            "move": w["habits"]["physical_movement"],
            "synth": w["habits"]["concept_synthesis"],
            "oral": w["habits"]["oral_hygiene"],
        },
        "dims": dims_compact,
    }
    return json.dumps(compact_payload, separators=(",", ":"))


def infer_baselines_from_content(
    content_or_path: Union[str, Path],
    target_date: Optional[str] = None,
) -> Dict[str, Dict[str, Any]]:
    """
    Evaluates note biometrics, habits, and narrative recall text against validated rubrics
    (90_Meta/Catholic Effort Telemetry Rubric.md, ADR 0021) to infer baseline scores (1-10)
    and draft concise qualitative proof strings.
    """
    parsed = parse_daily_note(content_or_path, fallback_date=target_date)
    recall = parsed["narrative_recall"]
    recall_lower = recall.lower()
    habits = parsed["habits"]
    wake_time = parsed["wake_time"] or ""
    sleep_dur = parsed["sleep_duration_hours"]
    sleep_qual = parsed["sleep_quality"]

    # ─────────────────────────────────────────────────────────────
    # 1. Vitality Rubric:
    # Anti-cope: sleep < 5h, skipped meals out of neglect, or sedentary -> capped at 4.
    # ─────────────────────────────────────────────────────────────
    v_cap = 10
    is_crisis = False
    crisis_reasons = []

    if sleep_dur is not None and sleep_dur < 5.0:
        v_cap = min(v_cap, 4)
        is_crisis = True
        crisis_reasons.append(f"{sleep_dur}h sleep (<5h)")

    # Fasting / skipped meals detection
    if any(k in recall_lower for k in ("water fast", "0 calories", "skipped meal", "fasting", "starv")):
        v_cap = min(v_cap, 4)
        is_crisis = True
        crisis_reasons.append("fasting/skipped meals")

    # Substance use or severe hangover
    if any(k in recall_lower for k in ("joint", "weed", "hangover", "substance")):
        v_cap = min(v_cap, 4)
        crisis_reasons.append("substance/depletion")

    # Immobility
    if habits.get("physical_movement", 0) == 0 and any(k in recall_lower for k in ("stayed home", "indoors all day", "zero transit")):
        v_cap = min(v_cap, 4)
        crisis_reasons.append("sedentary")

    if is_crisis:
        # Score band 1-2 or 3-4
        if len(crisis_reasons) >= 2 or (sleep_dur is not None and sleep_dur < 4.5):
            v_score = 2
        else:
            v_score = 4
        proof_items = crisis_reasons[:]
        if wake_time:
            proof_items.insert(0, f"Woke at {wake_time}")
        v_proof = f"Somatic strain: {', '.join(proof_items)}."
    else:
        # Baseline scoring
        base_v = 6
        if sleep_dur is not None:
            if sleep_dur >= 7.5:
                base_v += 1
            elif sleep_dur < 6.0:
                base_v -= 1

        if sleep_qual is not None and sleep_qual >= 80:
            base_v += 1

        if habits.get("physical_movement", 0) == 1:
            base_v += 1

        if habits.get("oral_hygiene", 0) == 1:
            base_v = min(base_v + 1, 9)

        v_score = min(max(base_v, 1), v_cap)
        dur_str = f"{sleep_dur}h sleep" if sleep_dur else "Restorative sleep"
        move_str = "aerobic movement" if habits.get("physical_movement") else "light activity"
        v_proof = f"{dur_str}, clean nutrition, {move_str}, oral care honored."

    # ─────────────────────────────────────────────────────────────
    # 2. Intellectual Depth Rubric:
    # Anti-cope: AI summary / copying / clerical -> capped at 4.
    # Unassisted, first-principles derivation on hard problems -> 7-8+.
    # ─────────────────────────────────────────────────────────────
    depth_cap = 10
    if any(k in recall_lower for k in ("ai summary", "ai shortcut", "clerical prompt", "skimming")):
        depth_cap = 4

    if habits.get("deep_focus", 0) == 0:
        id_score = min(4, depth_cap)
        id_proof = "Limited deep work; routine execution without unassisted derivations."
    else:
        # Check for unassisted hard thinking keywords
        if any(k in recall_lower for k in ("unassisted", "derivation", "proof", "rasch", "geometry", "first principles", "by hand")):
            id_score = min(8, depth_cap)
            id_proof = "Unassisted problem solving and first-principles derivations executed independently."
        elif habits.get("concept_synthesis", 0) == 1:
            id_score = min(7, depth_cap)
            id_proof = "Focused study session with permanent concept synthesis."
        else:
            id_score = min(6, depth_cap)
            id_proof = "Sustained deep focus on structured coursework or problem sets."

    # ─────────────────────────────────────────────────────────────
    # 3. Strategic Agency Rubric:
    # Anti-cope: sofa research / safe messages vs in-person confrontation of friction.
    # ─────────────────────────────────────────────────────────────
    if any(k in recall_lower for k in ("in-person", "in person", "questura", "poste", "carabinieri", "police", "bureaucracy", "face-to-face", "meeting")):
        sa_score = 8 if any(k in recall_lower for k in ("settled", "obtained", "filed", "resolved")) else 7
        sa_proof = "Directly confronted institutional friction in-person and advanced administrative blockers."
    elif any(k in recall_lower for k in ("procrastinat", "avoided", "anxious", "couch", "safe email")):
        sa_score = 4
        sa_proof = "Arm's-length online research; postponed uncomfortable direct engagement."
    else:
        sa_score = 6
        sa_proof = "Routine administrative maintenance and timely operational follow-ups."

    # ─────────────────────────────────────────────────────────────
    # 4. Character Integrity Rubric:
    # Congruence between words and actions; admitting mistakes without excuses.
    # ─────────────────────────────────────────────────────────────
    if any(k in recall_lower for k in ("admitted", "without excuse", "honest", "confronted truth", "rejected fabricated")):
        ci_score = 8
        ci_proof = "Confronted reality without defensive rationalizations; honored commitments."
    elif any(k in recall_lower for k in ("broke promise", "distracted", "rationaliz")):
        ci_score = 4
        ci_proof = "Gave in to distraction during focus blocks with rationalization."
    else:
        ci_score = 7
        ci_proof = "Honored daily commitments and protected focused time."

    # ─────────────────────────────────────────────────────────────
    # 5. Relational Presence Rubric:
    # Anti-cope: phone scrolling while present is presence theft. Unhurried care.
    # ─────────────────────────────────────────────────────────────
    if any(k in recall_lower for k in ("neglected partner", "isolated at home", "presence theft", "phone scrolling")):
        rp_score = 3
        rp_proof = "Distracted or isolated; neglected relational presence."
    elif any(k in recall_lower for k in ("partner", "walk with partner", "shared lunch", "unhurried", "family", "called parents", "cooked dinner")):
        rp_score = 8
        rp_proof = "Unhurried, attentive presence and practical care with loved ones."
    else:
        rp_score = 6
        rp_proof = "Cordial communication and routine household cooperation."

    # ─────────────────────────────────────────────────────────────
    # 6. Attentional Slack Rubric:
    # Anti-cope: late-night doom-scrolling or numbing is not slack.
    # ─────────────────────────────────────────────────────────────
    if any(k in recall_lower for k in ("doom-scrolling", "numbing", "red-line", "burnout", "collapsed")):
        as_score = 3
        as_proof = "Compressed schedule ending in screen fatigue or late numbing."
    elif any(k in recall_lower for k in ("reading buffer", "offline", "restorative", "walk", "downtime", "calm evening")):
        as_score = 7
        as_proof = "Protected offline restorative buffer time and unpressured evening."
    else:
        as_score = 5
        as_proof = "Moderate evening decompression buffer preserved."

    return {
        "vitality": {"dimension": "vitality", "score": v_score, "proof": v_proof},
        "intellectual-depth": {"dimension": "intellectual-depth", "score": id_score, "proof": id_proof},
        "strategic-agency": {"dimension": "strategic-agency", "score": sa_score, "proof": sa_proof},
        "character-integrity": {"dimension": "character-integrity", "score": ci_score, "proof": ci_proof},
        "relational-presence": {"dimension": "relational-presence", "score": rp_score, "proof": rp_proof},
        "attentional-slack": {"dimension": "attentional-slack", "score": as_score, "proof": as_proof},
    }


def format_stats_report(stats: Dict[str, Any]) -> str:
    """Formats human-readable summary of 7d and 30d moving averages."""
    lines = [
        f"═══ Telemetry Stats Report (As of {stats['ref_date']}) ═══",
        "",
        "Window                │ 7-Day Window        │ 30-Day Window",
        "──────────────────────┼─────────────────────┼─────────────────────",
        f"Entries Recorded      │ {stats['7d']['days_count']:<19} │ {stats['30d']['days_count']:<19}",
        f"Vitality Score Avg    │ {stats['7d']['vitality_avg']:<19} │ {stats['30d']['vitality_avg']:<19}",
        f"Sleep Duration (hrs)  │ {stats['7d']['sleep_duration_avg']:<19} │ {stats['30d']['sleep_duration_avg']:<19}",
        f"Sleep Quality (1-100) │ {stats['7d']['sleep_quality_avg']:<19} │ {stats['30d']['sleep_quality_avg']:<19}",
        "",
        "─── Habit Adherence Rates ───",
    ]
    h7 = stats["7d"]["habits"]
    h30 = stats["30d"]["habits"]
    for hk in HABIT_KEYS:
        r7 = f"{int(h7.get(hk, 0) * 100)}%"
        r30 = f"{int(h30.get(hk, 0) * 100)}%"
        label = hk.replace("_", " ").title()
        lines.append(f"{label:<21} │ {r7:<19} │ {r30:<19}")

    lines.append("")
    lines.append("─── Catholic Effort Telemetry Averages ───")
    d7 = stats["7d"]["dimensions"]
    d30 = stats["30d"]["dimensions"]
    for dim in EFFORT_DIMENSIONS:
        dim_label = dim.replace("-", " ").title()
        s7 = str(d7.get(dim, 0.0))
        s30 = str(d30.get(dim, 0.0))
        lines.append(f"{dim_label:<21} │ {s7:<19} │ {s30:<19}")

    return "\n".join(lines)


def format_correlations_report(corrs: List[Dict[str, Any]]) -> str:
    """Formats human-readable summary of statistical correlations."""
    lines = [
        "═══ Pearson Correlation Matrix ═══",
        "",
        f"{'Variable Pair':<38} │ {'r':<6} │ {'N':<4} │ {'Interpretation'}",
        "───────────────────────────────────────┼────────┼──────┼────────────────────────",
    ]
    for c in corrs:
        r_str = f"{c['r']:+.3f}"
        lines.append(f"{c['pair']:<38} │ {r_str:<6} │ {c['n']:<4} │ {c['interpretation']}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Understory Calibrated Telemetry Sync Engine")
    parser.add_argument("--sync", action="store_true", help="Idempotently sync 40_Journal notes to telemetry.sqlite")
    parser.add_argument("--stats", action="store_true", help="Display 7-day and 30-day moving averages and habit adherence")
    parser.add_argument("--correlations", action="store_true", help="Compute Pearson correlations across biometrics and effort")
    parser.add_argument("--json", action="store_true", help="Export compact JSON format (<50 tokens)")
    parser.add_argument("--infer", nargs="?", const="today", help="Infer baseline scores and draft proofs for given date (YYYY-MM-DD) or today")
    parser.add_argument("--days", type=int, default=7, help="Window size in days for --json export (default: 7)")
    parser.add_argument("--vault", help="Path to Obsidian vault root (auto-detected if omitted)")
    args = parser.parse_args()

    # Detect vault root
    vault_p: Optional[Path] = None
    if args.vault:
        vault_p = Path(args.vault).resolve()
    elif vault_root:
        vault_p = vault_root.require(fallback_to_global=True)
    else:
        # Fallback search
        cur = Path.cwd()
        for p in [cur] + list(cur.parents):
            if (p / ".obsidian").is_dir():
                vault_p = p
                break
        if not vault_p:
            vault_p = cur

    db_path = vault_p / ".understory" / "telemetry.sqlite"

    if args.sync:
        res = sync_vault(vault_p, db_path)
        print(f"✓ Telemetry Sync Complete: {res['notes_synced']} notes scanned, {res['effort_records_synced']} effort entries updated.")
        print(f"  Database: {res['db_path']}")
        return

    if args.stats:
        ensure_schema(db_path, vault_path=vault_p)
        stats = compute_stats(db_path)
        print(format_stats_report(stats))
        return

    if args.correlations:
        ensure_schema(db_path, vault_path=vault_p)
        corrs = compute_correlations(db_path)
        print(format_correlations_report(corrs))
        return

    if args.json:
        ensure_schema(db_path, vault_path=vault_p)
        json_output = export_compact_json(db_path, days=args.days)
        print(json_output)
        return

    if args.infer:
        target_date = date.today().isoformat() if args.infer == "today" else args.infer
        note_path = vault_p / "40_Journal" / f"{target_date}.md"
        if not note_path.exists():
            print(f"Error: Daily note not found for {target_date} at {note_path}", file=sys.stderr)
            sys.exit(1)

        inferred = infer_baselines_from_content(note_path, target_date=target_date)
        print(f"═══ Suggested Catholic Effort Baselines ({target_date}) ═══")
        for dim, item in inferred.items():
            dim_label = dim.replace("-", " ").title()
            print(f"• {dim_label:<20} Score: {item['score']}/10")
            print(f"  Proof: \"{item['proof']}\"")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
