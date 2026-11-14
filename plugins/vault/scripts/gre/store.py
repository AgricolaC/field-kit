#!/usr/bin/env python3
"""
gre/store.py — Root SQLite Telemetry Store for GRE adaptive prep.
Manages persistent state for stimuli, archetypes, items, attempts, section runs,
and ability history in .understory/gre_telemetry.sqlite.
"""

import contextlib
import datetime
import json
import sqlite3
import sys
import time
from pathlib import Path
from typing import Generator, List, NamedTuple, Optional, Union

CURRENT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = CURRENT_DIR.parent

for _p in (CURRENT_DIR, SCRIPTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from gre.rating import derive_rating, pacing_flag
from gre.scheduling import EXAM_DATE, clamp_interval
from srs.fsrs import Card, FSRS, Rating, State
from vault_root import require as require_vault_root


class AttemptRecord(NamedTuple):
    id: Optional[int] = None
    item_id: str = ""
    timestamp: int = 0
    latency_seconds: float = 0.0
    result: int = 0
    scaffold_tier: int = 0
    pacing_flag: str = ""
    derived_rating: int = 0
    context: str = ""
    section_run_id: Optional[str] = None

SCHEMA_SQL = """PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS stimuli (
    id TEXT PRIMARY KEY,               -- e.g. rc_passage_2014_v1_p3
    type TEXT NOT NULL CHECK(type IN ('rc_passage', 'di_chart', 'di_table')),
    provenance TEXT NOT NULL CHECK(provenance IN ('ets_published', 'derived', 'excluded')),
    body TEXT NOT NULL,                -- Passage text or chart markdown description
    figure_asset TEXT,                 -- Local path to diagram/SVG/PNG asset
    source TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS archetypes (
    id TEXT PRIMARY KEY,               -- e.g. quant:qc:quadratic_signs
    domain TEXT NOT NULL CHECK(domain IN ('quant', 'verbal')),
    measure TEXT NOT NULL CHECK(measure IN ('QC', 'MC', 'Numeric', 'TC', 'SE', 'RC')),
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY,               -- e.g. ets_quant_review_q42
    stimulus_id TEXT REFERENCES stimuli(id) ON DELETE SET NULL,
    archetype_id TEXT NOT NULL REFERENCES archetypes(id),
    provenance TEXT NOT NULL CHECK(provenance IN ('ets_published', 'derived', 'excluded')),
    source TEXT NOT NULL,              -- e.g. gre-math-review.pdf:p42
    question_type TEXT NOT NULL CHECK(question_type IN (
        'QC', 'MC_SINGLE', 'MC_MULTI', 'NUMERIC',
        'TC_1', 'TC_2', 'TC_3', 'SE', 'RC_SINGLE', 'RC_MULTI', 'RC_SELECT'
    )),
    question_data JSON NOT NULL,       -- KaTeX stem, choices, answer key, distractor notes
    b_difficulty REAL NOT NULL CHECK(b_difficulty BETWEEN 130.0 AND 170.0),
    fsrs_stability REAL NOT NULL,
    fsrs_difficulty REAL NOT NULL CHECK(fsrs_difficulty BETWEEN 1.0 AND 10.0),
    due_timestamp INTEGER NOT NULL,
    last_review_timestamp INTEGER,
    reps INTEGER DEFAULT 0,
    lapses INTEGER DEFAULT 0,
    seen_count INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS section_runs (
    id TEXT PRIMARY KEY,               -- UUID
    timestamp INTEGER NOT NULL,
    domain TEXT NOT NULL CHECK(domain IN ('quant', 'verbal')),
    s1_raw INTEGER NOT NULL CHECK(s1_raw BETWEEN 0 AND 12),
    s2_routed_pool TEXT NOT NULL CHECK(s2_routed_pool IN ('easy', 'medium', 'hard')),
    s2_raw INTEGER NOT NULL CHECK(s2_raw BETWEEN 0 AND 15),
    total_raw INTEGER NOT NULL CHECK(total_raw BETWEEN 0 AND 27),
    estimated_theta REAL NOT NULL,
    scaled_score INTEGER NOT NULL CHECK(scaled_score BETWEEN 130 AND 170),
    response_vector JSON NOT NULL      -- Array of {item_id, b_i, u_i, latency}
);

CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id TEXT NOT NULL REFERENCES items(id),
    section_run_id TEXT REFERENCES section_runs(id) ON DELETE SET NULL,
    timestamp INTEGER NOT NULL,
    latency_seconds REAL NOT NULL CHECK(latency_seconds >= 0.0),
    result INTEGER NOT NULL CHECK(result IN (0, 1)),
    scaffold_tier INTEGER NOT NULL CHECK(scaffold_tier BETWEEN 0 AND 4),
    pacing_flag TEXT NOT NULL CHECK(pacing_flag IN ('fast', 'on_pace', 'slow', 'timeout', 'aborted')),
    derived_rating INTEGER NOT NULL CHECK(derived_rating BETWEEN 1 AND 4),
    context TEXT NOT NULL CHECK(context IN ('drill', 'mock_s1', 'mock_s2'))
);

CREATE TABLE IF NOT EXISTS ability_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp INTEGER NOT NULL,
    domain TEXT NOT NULL CHECK(domain IN ('quant', 'verbal')),
    theta REAL NOT NULL CHECK(theta BETWEEN 130.0 AND 170.0),
    standard_error REAL NOT NULL,
    source_event TEXT NOT NULL CHECK(source_event IN ('mock_exam', 'diagnostic_sprint')),
    section_run_id TEXT REFERENCES section_runs(id) ON DELETE SET NULL
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_items_due ON items(due_timestamp, provenance);
CREATE INDEX IF NOT EXISTS idx_items_archetype ON items(archetype_id);
CREATE INDEX IF NOT EXISTS idx_attempts_item ON attempts(item_id);
CREATE INDEX IF NOT EXISTS idx_attempts_section ON attempts(section_run_id);
CREATE INDEX IF NOT EXISTS idx_stimuli_type ON stimuli(type);
"""


class GRETelemetryStore:
    """Encapsulated SQLite telemetry store for GRE prep."""

    def __init__(
        self,
        db_path: Optional[Union[Path, str]] = None,
        vault_root: Optional[Path] = None,
    ) -> None:
        self._conn: Optional[sqlite3.Connection] = None
        if db_path is not None:
            if str(db_path) == ":memory:":
                self.db_path: Union[Path, str] = ":memory:"
                self._is_memory = True
                self.vault_root = Path(vault_root) if vault_root else None
                self._conn = sqlite3.connect(":memory:")
                self._conn.row_factory = sqlite3.Row
                self._conn.execute("PRAGMA foreign_keys = ON;")
            else:
                self.db_path = Path(db_path)
                self._is_memory = False
                self.vault_root = Path(vault_root) if vault_root else self.db_path.parent.parent
        else:
            self._is_memory = False
            if vault_root is not None:
                self.vault_root = Path(vault_root)
            else:
                self.vault_root = require_vault_root(fallback_to_global=True)
            self.db_path = self.vault_root / ".understory" / "gre_telemetry.sqlite"

    def close(self) -> None:
        """Close persistent in-memory connection if active."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> "GRETelemetryStore":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    @contextlib.contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager yielding an active SQLite connection with WAL and FK enforcement."""
        if self._is_memory:
            if self._conn is None:
                self._conn = sqlite3.connect(":memory:")
                self._conn.row_factory = sqlite3.Row
                self._conn.execute("PRAGMA foreign_keys = ON;")
            yield self._conn
        else:
            if isinstance(self.db_path, Path):
                self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(self.db_path))
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA foreign_keys = ON;")
            try:
                yield conn
            finally:
                conn.close()

    def init_db(self) -> None:
        """Execute schema DDL and ensure all tables and indexes exist."""
        with self.get_connection() as conn:
            conn.executescript(SCHEMA_SQL)

    @staticmethod
    def _row_to_item_dict(row: sqlite3.Row) -> dict:
        d = dict(row)
        if "question_data" in d and isinstance(d["question_data"], str):
            try:
                d["question_data"] = json.loads(d["question_data"])
            except (ValueError, TypeError):
                pass
        return d

    # ------------------------------------------------------------------
    # Catalog: Archetypes
    # ------------------------------------------------------------------

    def create_archetype(
        self, id: str, domain: str, measure: str, description: str
    ) -> None:
        """Create a question archetype record."""
        with self.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO archetypes (id, domain, measure, description)
                VALUES (?, ?, ?, ?);
                """,
                (id, domain, measure, description),
            )
            conn.commit()

    def get_archetype(self, id: str) -> Optional[dict]:
        """Fetch archetype by primary key ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM archetypes WHERE id = ?;", (id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def list_archetypes(self, domain: Optional[str] = None) -> list[dict]:
        """List archetypes, optionally filtered by domain ('quant' or 'verbal')."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if domain is not None:
                cursor.execute(
                    "SELECT * FROM archetypes WHERE domain = ? ORDER BY id ASC;",
                    (domain,),
                )
            else:
                cursor.execute("SELECT * FROM archetypes ORDER BY id ASC;")
            return [dict(row) for row in cursor.fetchall()]

    # ------------------------------------------------------------------
    # Catalog: Stimuli
    # ------------------------------------------------------------------

    def create_stimulus(
        self,
        id: str,
        type: str,
        provenance: str,
        body: str,
        figure_asset: Optional[str] = None,
        source: str = "",
    ) -> None:
        """Create a stimulus record (reading comprehension passage or data interpretation chart/table)."""
        with self.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO stimuli (id, type, provenance, body, figure_asset, source)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (id, type, provenance, body, figure_asset, source),
            )
            conn.commit()

    def get_stimulus(self, id: str) -> Optional[dict]:
        """Fetch stimulus by primary key ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM stimuli WHERE id = ?;", (id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Catalog: Items & Sourcing Isolation (AC#6)
    # ------------------------------------------------------------------

    def create_item(
        self,
        id: str,
        archetype_id: str,
        provenance: str,
        source: str,
        question_type: str,
        question_data: Union[dict, list, str],
        b_difficulty: float,
        stimulus_id: Optional[str] = None,
        fsrs_stability: float = 0.0,
        fsrs_difficulty: float = 5.0,
        due_timestamp: Optional[int] = None,
        last_review_timestamp: Optional[int] = None,
        reps: int = 0,
        lapses: int = 0,
        seen_count: int = 0,
    ) -> None:
        """Create an item record. question_data is normalized to valid JSON text if passed as dict/list."""
        if isinstance(question_data, (dict, list)):
            q_data_str = json.dumps(question_data)
        elif isinstance(question_data, str):
            q_data_str = question_data
        else:
            q_data_str = json.dumps(question_data)

        if due_timestamp is None:
            due_timestamp = int(time.time())

        with self.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO items (
                    id, stimulus_id, archetype_id, provenance, source,
                    question_type, question_data, b_difficulty,
                    fsrs_stability, fsrs_difficulty, due_timestamp,
                    last_review_timestamp, reps, lapses, seen_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    id,
                    stimulus_id,
                    archetype_id,
                    provenance,
                    source,
                    question_type,
                    q_data_str,
                    float(b_difficulty),
                    float(fsrs_stability),
                    float(fsrs_difficulty),
                    int(due_timestamp),
                    int(last_review_timestamp) if last_review_timestamp is not None else None,
                    int(reps),
                    int(lapses),
                    int(seen_count),
                ),
            )
            conn.commit()

    def get_item(self, id: str) -> Optional[dict]:
        """Fetch item by primary key ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM items WHERE id = ?;", (id,))
            row = cursor.fetchone()
            return self._row_to_item_dict(row) if row else None

    def get_candidate_items(
        self,
        domain: Optional[str] = None,
        measure: Optional[str] = None,
        min_b: float = 130.0,
        max_b: float = 170.0,
        limit: int = 50,
    ) -> list[dict]:
        """
        Query candidate items for drills or adaptive testing.
        AC#6: Strictly enforces WHERE i.provenance != 'excluded'.
        """
        query = """
            SELECT i.*
            FROM items i
            JOIN archetypes a ON i.archetype_id = a.id
            WHERE i.provenance != 'excluded'
              AND i.b_difficulty >= ?
              AND i.b_difficulty <= ?
        """
        params: list[Union[str, float, int]] = [min_b, max_b]
        if domain is not None:
            query += " AND a.domain = ?"
            params.append(domain)
        if measure is not None:
            query += " AND a.measure = ?"
            params.append(measure)
        query += " ORDER BY i.id ASC LIMIT ?;"
        params.append(limit)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, tuple(params))
            return [self._row_to_item_dict(row) for row in cursor.fetchall()]

    def get_due_items(
        self,
        domain: Optional[str] = None,
        before_timestamp: Optional[int] = None,
        limit: int = 20,
        measure: Optional[str] = None,
    ) -> list[dict]:
        """
        Query due items for spaced repetition review ordered by due_timestamp.
        AC#6: Strictly enforces WHERE i.provenance != 'excluded'.
        """
        query = """
            SELECT i.*
            FROM items i
            JOIN archetypes a ON i.archetype_id = a.id
            WHERE i.provenance != 'excluded'
        """
        params: list[Union[str, int]] = []
        if domain is not None:
            query += " AND a.domain = ?"
            params.append(domain)
        if measure is not None:
            query += " AND a.measure = ?"
            params.append(measure)
        if before_timestamp is not None:
            query += " AND i.due_timestamp <= ?"
            params.append(before_timestamp)
        query += " ORDER BY i.due_timestamp ASC LIMIT ?;"
        params.append(limit)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, tuple(params))
            return [self._row_to_item_dict(row) for row in cursor.fetchall()]

    def get_smart_sprint_items(
        self,
        count: int = 5,
        domain: Optional[str] = None,
        now_timestamp: Optional[int] = None,
    ) -> list[dict]:
        """
        Query items for an adaptive weakness smart sprint.
        Prioritizes items belonging to archetypes with the highest accumulated lapses,
        followed by due status and individual item lapse count.
        AC#6: Strictly enforces WHERE i.provenance != 'excluded'.
        """
        if count <= 0:
            return []

        now_ts = int(time.time()) if now_timestamp is None else int(now_timestamp)

        arch_where = "WHERE i.provenance != 'excluded'"
        item_where = "WHERE i.provenance != 'excluded'"
        params: list[Union[str, int]] = []

        if domain is not None:
            arch_where += " AND a.domain = ?"
            item_where += " AND a.domain = ?"
            params.append(domain)

        query = f"""
            WITH archetype_lapses AS (
                SELECT 
                    i.archetype_id,
                    SUM(i.lapses) AS total_lapses
                FROM items i
                JOIN archetypes a ON i.archetype_id = a.id
                {arch_where}
                GROUP BY i.archetype_id
            )
            SELECT i.*
            FROM items i
            JOIN archetypes a ON i.archetype_id = a.id
            LEFT JOIN archetype_lapses al ON i.archetype_id = al.archetype_id
            {item_where}
            ORDER BY 
                COALESCE(al.total_lapses, 0) DESC,
                CASE WHEN i.due_timestamp <= ? THEN 0 ELSE 1 END ASC,
                i.lapses DESC,
                i.due_timestamp ASC,
                i.id ASC
            LIMIT ?;
        """
        query_params = list(params) + list(params) + [now_ts, count]

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, tuple(query_params))
            return [self._row_to_item_dict(row) for row in cursor.fetchall()]

    # ------------------------------------------------------------------
    # Telemetry: Attempts & FSRS Scheduling
    # ------------------------------------------------------------------

    def record_attempt(
        self,
        item_id: str,
        latency_seconds: float,
        result: int,
        scaffold_tier: int = 0,
        context: str = "drill",
        section_run_id: Optional[str] = None,
        timestamp: Optional[int] = None,
        aborted: bool = False,
    ) -> AttemptRecord:
        """
        Record an attempt, automatically derive rating/pacing, advance FSRS coordinates,
        enforce exam horizon clamping, and persist attempt and item state atomically.
        """
        if timestamp is None:
            review_ts = int(time.time())
        else:
            review_ts = int(timestamp)

        review_dt = datetime.datetime.fromtimestamp(review_ts, tz=datetime.timezone.utc)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT i.*, a.domain
                FROM items i
                JOIN archetypes a ON i.archetype_id = a.id
                WHERE i.id = ?;
                """,
                (item_id,),
            )
            item_row = cursor.fetchone()
            if item_row is None:
                raise ValueError(f"Item not found: {item_id}")

            domain = item_row["domain"]
            rating_val = derive_rating(result, scaffold_tier, latency_seconds, domain)
            pacing = pacing_flag(latency_seconds, domain, aborted=aborted)

            last_review_dt = (
                datetime.datetime.fromtimestamp(item_row["last_review_timestamp"], tz=datetime.timezone.utc)
                if item_row["last_review_timestamp"] is not None
                else None
            )
            due_dt = (
                datetime.datetime.fromtimestamp(item_row["due_timestamp"], tz=datetime.timezone.utc)
                if item_row["due_timestamp"] is not None
                else review_dt
            )
            reps = int(item_row["reps"] or 0)
            lapses = int(item_row["lapses"] or 0)
            seen_count = int(item_row["seen_count"] or 0)

            card_state = State.NEW if (reps == 0 or last_review_dt is None) else State.REVIEW

            card = Card(
                card_id=item_id,
                due=due_dt,
                stability=float(item_row["fsrs_stability"] or 0.0),
                difficulty=float(item_row["fsrs_difficulty"] or 5.0),
                reps=reps,
                lapses=lapses,
                state=card_state,
                last_review=last_review_dt,
            )

            scheduler = FSRS()
            fsrs_grade = Rating(rating_val)
            transitions = scheduler.repeat(card, now=review_dt)
            record_log = transitions[fsrs_grade]
            updated_card = record_log.card

            if updated_card.scheduled_days > 0:
                clamped_days = clamp_interval(updated_card.scheduled_days, today=review_dt)
                new_due_dt = review_dt + datetime.timedelta(days=clamped_days)
                new_due_ts = int(new_due_dt.timestamp())
            else:
                new_due_ts = int(updated_card.due.timestamp())

            if review_dt.date() <= EXAM_DATE:
                exam_end_dt = datetime.datetime.combine(
                    EXAM_DATE, datetime.time(23, 59, 59), tzinfo=datetime.timezone.utc
                )
                if new_due_ts > int(exam_end_dt.timestamp()):
                    new_due_ts = int(exam_end_dt.timestamp())

            new_stability = updated_card.stability
            new_difficulty = updated_card.difficulty
            new_reps = updated_card.reps
            new_lapses = updated_card.lapses
            new_seen_count = seen_count + 1

            try:
                cursor.execute(
                    """
                    UPDATE items
                    SET fsrs_stability = ?,
                        fsrs_difficulty = ?,
                        due_timestamp = ?,
                        last_review_timestamp = ?,
                        reps = ?,
                        lapses = ?,
                        seen_count = ?
                    WHERE id = ?;
                    """,
                    (
                        float(new_stability),
                        float(new_difficulty),
                        int(new_due_ts),
                        int(review_ts),
                        int(new_reps),
                        int(new_lapses),
                        int(new_seen_count),
                        item_id,
                    ),
                )
                cursor.execute(
                    """
                    INSERT INTO attempts (
                        item_id, section_run_id, timestamp, latency_seconds,
                        result, scaffold_tier, pacing_flag, derived_rating, context
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        item_id,
                        section_run_id,
                        int(review_ts),
                        float(latency_seconds),
                        int(result),
                        int(scaffold_tier),
                        pacing,
                        int(rating_val),
                        context,
                    ),
                )
                attempt_id = cursor.lastrowid
                conn.commit()
            except Exception:
                conn.rollback()
                raise

        return AttemptRecord(
            id=attempt_id,
            item_id=item_id,
            timestamp=int(review_ts),
            latency_seconds=float(latency_seconds),
            result=int(result),
            scaffold_tier=int(scaffold_tier),
            pacing_flag=pacing,
            derived_rating=int(rating_val),
            context=context,
            section_run_id=section_run_id,
        )

    def get_attempts_for_item(self, item_id: str) -> list[dict]:
        """Fetch all attempt records for an item ordered by timestamp ascending."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM attempts
                WHERE item_id = ?
                ORDER BY timestamp ASC, id ASC;
                """,
                (item_id,),
            )
            return [dict(row) for row in cursor.fetchall()]

    # ------------------------------------------------------------------
    # Telemetry: Section Runs (2-Stage Adaptive Mocks)
    # ------------------------------------------------------------------

    @staticmethod
    def _row_to_section_run_dict(row: sqlite3.Row) -> dict:
        d = dict(row)
        if "response_vector" in d and isinstance(d["response_vector"], str):
            try:
                d["response_vector"] = json.loads(d["response_vector"])
            except (ValueError, TypeError):
                pass
        return d

    def record_section_run(
        self,
        id: str,
        timestamp: Optional[int] = None,
        domain: str = "quant",
        s1_raw: int = 0,
        s2_routed_pool: str = "medium",
        s2_raw: int = 0,
        estimated_theta: float = 150.0,
        scaled_score: int = 150,
        response_vector: Union[list, dict, str] = (),
        total_raw: Optional[int] = None,
    ) -> str:
        """
        Record a 2-stage adaptive section run with response vector JSON payload.
        Computes total_raw as s1_raw + s2_raw if not explicitly supplied.
        """
        if timestamp is None:
            ts = int(time.time())
        else:
            ts = int(timestamp)

        if total_raw is None:
            tot = int(s1_raw) + int(s2_raw)
        else:
            tot = int(total_raw)

        if isinstance(response_vector, (list, dict)):
            resp_str = json.dumps(response_vector)
        elif isinstance(response_vector, str):
            resp_str = response_vector
        else:
            resp_str = json.dumps(response_vector)

        with self.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO section_runs (
                    id, timestamp, domain, s1_raw, s2_routed_pool,
                    s2_raw, total_raw, estimated_theta, scaled_score, response_vector
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    id,
                    ts,
                    domain,
                    int(s1_raw),
                    s2_routed_pool,
                    int(s2_raw),
                    tot,
                    float(estimated_theta),
                    int(scaled_score),
                    resp_str,
                ),
            )
            conn.commit()
        return id

    def get_section_run(self, id: str) -> Optional[dict]:
        """Fetch section run by primary key ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM section_runs WHERE id = ?;", (id,))
            row = cursor.fetchone()
            return self._row_to_section_run_dict(row) if row else None

    def list_section_runs(
        self,
        domain: Optional[str] = None,
        limit: int = 50,
    ) -> list[dict]:
        """List section runs, optionally filtered by domain ('quant' or 'verbal')."""
        query = "SELECT * FROM section_runs"
        params: list[Union[str, int]] = []
        if domain is not None:
            query += " WHERE domain = ?"
            params.append(domain)
        query += " ORDER BY timestamp DESC, id DESC LIMIT ?;"
        params.append(limit)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, tuple(params))
            return [self._row_to_section_run_dict(row) for row in cursor.fetchall()]

    # ------------------------------------------------------------------
    # Telemetry: Ability History & Theta Tracking
    # ------------------------------------------------------------------

    def record_ability(
        self,
        domain: str,
        theta: float,
        standard_error: float,
        source_event: str,
        section_run_id: Optional[str] = None,
        timestamp: Optional[int] = None,
    ) -> int:
        """Record an estimated latent ability (theta) with standard error."""
        if standard_error <= 0:
            raise ValueError(f"standard_error must be > 0, got {standard_error}")

        if timestamp is None:
            ts = int(time.time())
        else:
            ts = int(timestamp)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO ability_history (
                    timestamp, domain, theta, standard_error, source_event, section_run_id
                ) VALUES (?, ?, ?, ?, ?, ?);
                """,
                (
                    ts,
                    domain,
                    float(theta),
                    float(standard_error),
                    source_event,
                    section_run_id,
                ),
            )
            conn.commit()
            return cursor.lastrowid

    def get_ability_history(
        self,
        domain: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[dict]:
        """Fetch ability progression history ordered by timestamp ascending."""
        query = "SELECT * FROM ability_history"
        params: list[Union[str, int]] = []
        if domain is not None:
            query += " WHERE domain = ?"
            params.append(domain)
        query += " ORDER BY timestamp ASC, id ASC"
        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)
        query += ";"

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, tuple(params))
            return [dict(row) for row in cursor.fetchall()]

    def get_latest_ability(self, domain: str) -> Optional[dict]:
        """Fetch most recent ability estimate for a domain."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM ability_history
                WHERE domain = ?
                ORDER BY timestamp DESC, id DESC
                LIMIT 1;
                """,
                (domain,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None



