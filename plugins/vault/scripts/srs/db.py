#!/usr/bin/env python3
"""
db.py —— Zero-Dependency SQLite State Engine for Vault Spaced Repetition.
Manages persistent DSR memory coordinates, card registries, and review history in .understory/srs.sqlite.

Features:
- Encapsulated SpacedRepetitionStore with custom db_path / in-memory support
- Idempotent card syncing with SHA256 content drift detection
- Built-in card extraction from markdown notes (SRS_BLOCK_REGEX / CARD_REGEX)
- Full FSRS-5 state persistence: Difficulty, Stability, Retrievability, Due Timestamps
- Event-sourced append-only review logging for future parameter training
- Stdlib-only implementation per ADR-0001 / ADR-0013
"""

import os
import sys
import time
import math
import hashlib
import sqlite3
import datetime
import contextlib
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union

CURRENT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = CURRENT_DIR.parent

for _p in (CURRENT_DIR, SCRIPTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from vault_root import require as require_vault_root
try:
    from .fsrs import FSRS, Card as FSRSCard, Rating, State, MemoryState
except ImportError:
    from fsrs import FSRS, Card as FSRSCard, Rating, State, MemoryState

SRS_BLOCK_REGEX = re.compile(
    r"<!--\s*srs-begin(?::\s*([^\n\r>]+))?\s*-->([\s\S]*?)<!--\s*srs-end\s*-->",
    re.IGNORECASE
)
CARD_REGEX = re.compile(
    r"(?:###\s*Card\s*\d+[^\n]*\n)?\*\*Q:\*\*\s*([\s\S]*?)\n\*\*A:\*\*\s*([\s\S]*?)(?=(?:\n###\s*Card|\n\*\*Q:\*\*|\Z))",
    re.IGNORECASE
)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS srs_cards (
    card_id TEXT PRIMARY KEY,
    doc_path TEXT NOT NULL,
    header_path TEXT,
    deck TEXT NOT NULL,
    modality TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    difficulty REAL NOT NULL,
    stability REAL NOT NULL,
    retrievability REAL NOT NULL,
    due_timestamp INTEGER NOT NULL,
    last_review_timestamp INTEGER,
    reps INTEGER DEFAULT 0,
    lapses INTEGER DEFAULT 0,
    state INTEGER DEFAULT 0, -- -1=Suspended, 0=New, 1=Learning, 2=Review, 3=Relearning
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_srs_due ON srs_cards(due_timestamp);
CREATE INDEX IF NOT EXISTS idx_srs_deck ON srs_cards(deck);
CREATE INDEX IF NOT EXISTS idx_srs_doc ON srs_cards(doc_path);

CREATE TABLE IF NOT EXISTS srs_reviews (
    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    card_id TEXT NOT NULL,
    rating INTEGER NOT NULL, -- 1=Again, 2=Hard, 3=Good, 4=Easy
    review_timestamp INTEGER NOT NULL,
    elapsed_days REAL NOT NULL,
    scheduled_days REAL NOT NULL,
    review_latency_ms INTEGER DEFAULT 0,
    old_stability REAL NOT NULL,
    new_stability REAL NOT NULL,
    old_difficulty REAL NOT NULL,
    new_difficulty REAL NOT NULL,
    FOREIGN KEY (card_id) REFERENCES srs_cards(card_id)
);

CREATE INDEX IF NOT EXISTS idx_reviews_card ON srs_reviews(card_id);
CREATE INDEX IF NOT EXISTS idx_reviews_time ON srs_reviews(review_timestamp);

CREATE TABLE IF NOT EXISTS srs_sync_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at INTEGER NOT NULL
);
"""


def _has_kind_column(conn: sqlite3.Connection) -> bool:
    rows = conn.execute("PRAGMA table_info(srs_cards)").fetchall()
    for row in rows:
        name = row["name"] if isinstance(row, sqlite3.Row) or hasattr(row, "keys") else row[1]
        if name == "kind":
            return True
    return False


def compute_card_id(doc_path: str, question: str) -> str:
    key = f"{doc_path}#{question.strip()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def compute_content_hash(question: str, answer: str) -> str:
    payload = f"{question.strip()}\n---\n{answer.strip()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def extract_cards_from_markdown(content: str, source_path: str = "", source_title: str = "") -> List[Dict[str, Any]]:
    cards: List[Dict[str, Any]] = []
    matches = SRS_BLOCK_REGEX.findall(content)
    stem = source_title or (Path(source_path).stem if source_path else "Vault")
    for deck_target, block in matches:
        deck = deck_target.strip() if deck_target else "Theory::General"
        card_matches = CARD_REGEX.findall(block)
        for q, a in card_matches:
            q_clean = q.strip()
            a_clean = a.strip()
            if not q_clean or not a_clean:
                continue

            card_id = compute_card_id(source_path, q_clean)
            cards.append({
                "id": card_id,
                "card_id": card_id,
                "source": source_path,
                "source_title": stem,
                "deck": deck,
                "question": q_clean,
                "answer": a_clean,
            })
    return cards


def parse_markdown_for_cards(vault_dir: Path, vault_root: Optional[Path] = None) -> List[Dict[str, Any]]:
    cards: List[Dict[str, Any]] = []
    vault_dir = Path(vault_dir)
    effective_root = Path(vault_root) if vault_root else vault_dir
    for root, _, files in os.walk(vault_dir):
        if any(part.startswith(".") for part in Path(root).parts):
            continue
        for f in sorted(files):
            if not f.endswith(".md"):
                continue
            file_path = Path(root) / f
            try:
                content = file_path.read_text(encoding="utf-8")
            except Exception:
                continue

            try:
                rel_source = str(file_path.relative_to(effective_root))
            except ValueError:
                rel_source = str(file_path)

            file_cards = extract_cards_from_markdown(
                content,
                source_path=rel_source,
                source_title=file_path.stem
            )
            cards.extend(file_cards)
    return cards


def fsrs_transition(row: Any, rating: int, now_ts: int, engine: Optional[FSRS] = None) -> Dict[str, Any]:
    """One FSRS step for a card row (anything indexable by srs_cards column names).

    The single place a review becomes a new card state: `record_review` writes
    it, and the review-time repair replays history through the same function.
    """
    engine = engine or FSRS()
    old_state = State.from_int(row["state"])
    last = row["last_review_timestamp"]
    last_dt = datetime.datetime.fromtimestamp(last, tz=datetime.timezone.utc) if last else None
    elapsed_days = max(0.0, (now_ts - last) / 86400.0) if last else 0.0
    card = FSRSCard(
        card_id=row["card_id"],
        state=old_state,
        difficulty=row["difficulty"],
        stability=row["stability"],
        last_review=last_dt,
        due=datetime.datetime.fromtimestamp(row["due_timestamp"], tz=datetime.timezone.utc),
        reps=row["reps"],
        lapses=row["lapses"],
    )
    now_dt = datetime.datetime.fromtimestamp(now_ts, tz=datetime.timezone.utc)
    updated = engine.repeat(card, now=now_dt)[Rating(rating)].card
    return {"card": updated, "elapsed_days": elapsed_days, "due_timestamp": int(updated.due.timestamp())}


class SpacedRepetitionStore:
    def __init__(
        self,
        db_path: Optional[Union[Path, str]] = None,
        vault_root: Optional[Path] = None
    ):
        self._conn: Optional[sqlite3.Connection] = None
        if db_path is not None:
            if str(db_path) == ":memory:":
                self.db_path: Union[Path, str] = ":memory:"
                self._is_memory = True
                self.vault_root = Path(vault_root) if vault_root else None
                self._conn = sqlite3.connect(":memory:")
                self._conn.row_factory = sqlite3.Row
                self._conn.execute("PRAGMA foreign_keys=ON;")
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
            self.db_path = self.vault_root / ".understory" / "srs.sqlite"

    def close(self):
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    @contextlib.contextmanager
    def get_connection(self):
        if self._is_memory:
            if self._conn is None:
                self._conn = sqlite3.connect(":memory:")
                self._conn.row_factory = sqlite3.Row
                self._conn.execute("PRAGMA foreign_keys=ON;")
            yield self._conn
        else:
            if isinstance(self.db_path, Path):
                self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(self.db_path))
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            try:
                yield conn
            finally:
                conn.close()

    def init_db(self):
        with self.get_connection() as conn:
            conn.executescript(SCHEMA_SQL)

    def sync_vault_cards(
        self,
        cards_or_vault_path: Optional[Union[List[Dict[str, Any]], Path, str]] = None,
        prune_orphans: bool = False
    ) -> Tuple[int, int, int]:
        """
        Syncs cards into SQLite. Accepts either a list of parsed card dicts,
        a Path/str to a markdown file or directory, or None (defaults to vault_root).
        Returns: (inserted_count, updated_count, unchanged_count)
        """
        self.init_db()

        if cards_or_vault_path is None:
            target_root = self.vault_root or require_vault_root(fallback_to_global=True)
            parsed_cards: List[Dict[str, Any]] = []
            for sdir in [target_root / "20_Concepts", target_root / "30_Academic Operations"]:
                if sdir.exists():
                    parsed_cards.extend(parse_markdown_for_cards(sdir, vault_root=target_root))
            if not parsed_cards and target_root.exists():
                parsed_cards.extend(parse_markdown_for_cards(target_root, vault_root=target_root))
        elif isinstance(cards_or_vault_path, (str, Path)):
            p = Path(cards_or_vault_path)
            if p.is_file():
                content = p.read_text(encoding="utf-8")
                target_root = self.vault_root or p.parent
                try:
                    rel_source = str(p.relative_to(target_root))
                except ValueError:
                    rel_source = str(p)
                parsed_cards = extract_cards_from_markdown(content, source_path=rel_source, source_title=p.stem)
            elif p.is_dir():
                parsed_cards = parse_markdown_for_cards(p, vault_root=self.vault_root or p)
            else:
                parsed_cards = []
        else:
            parsed_cards = cards_or_vault_path

        now_ts = int(time.time())
        inserted = 0
        updated = 0
        unchanged = 0

        with self.get_connection() as conn:
            for c in parsed_cards:
                source = c.get("source", "")
                card_id = c.get("card_id") or c.get("id") or compute_card_id(source, c["question"])
                content_hash = compute_content_hash(c["question"], c["answer"])
                modality = c.get("modality", "deductive")
                deck = c.get("deck", "Theory::General")
                header_path = c.get("header_path", "")

                row = conn.execute("SELECT * FROM srs_cards WHERE card_id = ?", (card_id,)).fetchone()
                if row is None:
                    conn.execute("""
                        INSERT INTO srs_cards (
                            card_id, doc_path, header_path, deck, modality, question, answer,
                            content_hash, difficulty, stability, retrievability, due_timestamp,
                            last_review_timestamp, reps, lapses, state, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        card_id, source, header_path, deck, modality,
                        c["question"], c["answer"], content_hash,
                        5.0, 0.0, 1.0, now_ts, None, 0, 0, 0, now_ts, now_ts
                    ))
                    inserted += 1
                else:
                    if row["content_hash"] != content_hash or row["deck"] != deck:
                        conn.execute("""
                            UPDATE srs_cards
                            SET answer = ?, deck = ?, content_hash = ?, updated_at = ?
                            WHERE card_id = ?
                        """, (c["answer"], deck, content_hash, now_ts, card_id))
                        updated += 1
                    else:
                        unchanged += 1

            conn.commit()

        if prune_orphans and parsed_cards:
            active_ids = [
                c.get("card_id") or c.get("id") or compute_card_id(c.get("source", ""), c["question"])
                for c in parsed_cards
            ]
            self.prune_orphaned_cards(active_ids)

        return inserted, updated, unchanged

    def prune_orphaned_cards(self, active_card_ids: List[str]) -> int:
        self.init_db()
        with self.get_connection() as conn:
            if not active_card_ids:
                return 0
            placeholders = ",".join("?" for _ in active_card_ids)
            kind_clause = " AND kind = 'card'" if _has_kind_column(conn) else ""
            orphans = [
                r[0] for r in conn.execute(
                    f"SELECT card_id FROM srs_cards WHERE card_id NOT IN ({placeholders}){kind_clause}",
                    active_card_ids
                ).fetchall()
            ]
            if not orphans:
                return 0
            orphan_placeholders = ",".join("?" for _ in orphans)
            conn.execute(f"DELETE FROM srs_reviews WHERE card_id IN ({orphan_placeholders})", orphans)
            conn.execute(f"DELETE FROM srs_cards WHERE card_id IN ({orphan_placeholders})", orphans)
            conn.commit()
            return len(orphans)

    def suspend_card(self, card_id: str) -> bool:
        self.init_db()
        now_ts = int(time.time())
        with self.get_connection() as conn:
            row = conn.execute("SELECT state FROM srs_cards WHERE card_id = ?", (card_id,)).fetchone()
            if not row:
                return False
            conn.execute("UPDATE srs_cards SET state = ?, updated_at = ? WHERE card_id = ?", (State.SUSPENDED.value, now_ts, card_id))
            conn.commit()
            return True

    def unsuspend_card(self, card_id: str, target_state: Optional[Union[int, State]] = None) -> bool:
        self.init_db()
        now_ts = int(time.time())
        with self.get_connection() as conn:
            row = conn.execute("SELECT state, reps, lapses FROM srs_cards WHERE card_id = ?", (card_id,)).fetchone()
            if not row:
                return False
            if row["state"] != State.SUSPENDED.value:
                return False
            if target_state is not None:
                new_state = State.from_int(target_state).value
            else:
                reps = row["reps"] or 0
                lapses = row["lapses"] or 0
                if lapses >= 3 and reps > 0:
                    new_state = State.RELEARNING.value
                elif reps > 0:
                    new_state = State.REVIEW.value
                else:
                    new_state = State.NEW.value
            conn.execute("UPDATE srs_cards SET state = ?, updated_at = ? WHERE card_id = ?", (new_state, now_ts, card_id))
            conn.commit()
            return True

    def get_suspended_cards(
        self,
        deck: Optional[str] = None,
        deck_filter: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        self.init_db()
        target_deck = deck or deck_filter
        query = f"SELECT * FROM srs_cards WHERE state = {State.SUSPENDED.value}"
        params: List[Any] = []
        if target_deck:
            query += " AND deck LIKE ?"
            params.append(f"%{target_deck}%")
        query += " ORDER BY updated_at DESC"
        if limit:
            query += f" LIMIT {int(limit)}"
        with self.get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def get_due_cards(
        self,
        deck: Optional[str] = None,
        limit: Optional[int] = None,
        deck_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        self.init_db()
        target_deck = deck or deck_filter
        now_ts = int(time.time())
        with self.get_connection() as conn:
            query = f"SELECT * FROM srs_cards WHERE due_timestamp <= ? AND state != {State.SUSPENDED.value}"
            if _has_kind_column(conn):
                query += " AND kind = 'card'"
            params: List[Any] = [now_ts]

            if target_deck:
                query += " AND deck LIKE ?"
                params.append(f"%{target_deck}%")

            query += " ORDER BY due_timestamp ASC"
            if limit:
                query += f" LIMIT {int(limit)}"

            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def get_all_cards(
        self,
        deck: Optional[str] = None,
        deck_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        self.init_db()
        target_deck = deck or deck_filter
        query = "SELECT * FROM srs_cards"
        params: List[Any] = []
        if target_deck:
            query += " WHERE deck LIKE ?"
            params.append(f"%{target_deck}%")
        with self.get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def get_random_cards(
        self,
        limit: int = 10,
        deck: Optional[str] = None,
        deck_filter: Optional[str] = None,
        include_suspended: bool = False
    ) -> List[Dict[str, Any]]:
        self.init_db()
        target_deck = deck or deck_filter
        with self.get_connection() as conn:
            conditions: List[str] = []
            params: List[Any] = []
            if _has_kind_column(conn):
                conditions.append("kind = 'card'")
            if not include_suspended:
                conditions.append(f"state != {State.SUSPENDED.value}")
            if target_deck:
                conditions.append("deck LIKE ?")
                params.append(f"%{target_deck}%")
            query = "SELECT * FROM srs_cards"
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            query += " ORDER BY RANDOM() LIMIT ?"
            params.append(int(limit))
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def get_leeches(
        self,
        min_lapses: int = 3,
        deck: Optional[str] = None,
        limit: Optional[int] = None,
        deck_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        self.init_db()
        target_deck = deck or deck_filter
        with self.get_connection() as conn:
            query = "SELECT * FROM srs_cards WHERE lapses >= ?"
            if _has_kind_column(conn):
                query += " AND kind = 'card'"
            params: List[Any] = [min_lapses]
            if target_deck:
                query += " AND deck LIKE ?"
                params.append(f"%{target_deck}%")
            query += " ORDER BY lapses DESC, difficulty DESC"
            if limit:
                query += f" LIMIT {int(limit)}"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def record_review(
        self,
        card_id: str,
        rating: int,
        latency_ms: int = 0,
        now_ts: Optional[int] = None,
        conn: Optional[sqlite3.Connection] = None,
    ) -> Dict[str, Any]:
        if conn is None:
            self.init_db()
        if now_ts is None:
            now_ts = int(time.time())

        own_conn = conn is None
        if own_conn:
            cm = self.get_connection()
        else:
            cm = contextlib.nullcontext(conn)

        with cm as active_conn:
            row = active_conn.execute("SELECT * FROM srs_cards WHERE card_id = ?", (card_id,)).fetchone()
            if not row:
                raise ValueError(f"Card {card_id} not found in srs store")
            if row["state"] == State.SUSPENDED.value:
                raise ValueError(f"Cannot record review for suspended card {card_id}. Unsuspend first.")

            old_s = row["stability"]
            old_d = row["difficulty"]
            step = fsrs_transition(row, rating, now_ts)
            rating_enum = Rating(rating)
            updated_card = step["card"]
            elapsed_days = step["elapsed_days"]
            new_due_ts = step["due_timestamp"]
            scheduled_days = updated_card.scheduled_days

            # An answer committed late can predate the card's newest review; the
            # card's last review never moves backwards.
            last_review_ts = max(row["last_review_timestamp"] or 0, now_ts)
            active_conn.execute("""
                UPDATE srs_cards
                SET state = ?, difficulty = ?, stability = ?, retrievability = 1.0,
                    due_timestamp = ?, last_review_timestamp = ?, reps = ?, lapses = ?, updated_at = ?
                WHERE card_id = ?
            """, (
                updated_card.state.value,
                updated_card.difficulty,
                updated_card.stability,
                new_due_ts,
                last_review_ts,
                updated_card.reps,
                updated_card.lapses,
                now_ts,
                card_id
            ))

            cursor = active_conn.execute("""
                INSERT INTO srs_reviews (
                    card_id, rating, review_timestamp, elapsed_days, scheduled_days,
                    review_latency_ms, old_stability, new_stability, old_difficulty, new_difficulty
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                card_id,
                rating,
                now_ts,
                elapsed_days,
                scheduled_days,
                latency_ms,
                old_s,
                updated_card.stability,
                old_d,
                updated_card.difficulty
            ))

            review_id = cursor.lastrowid

            if own_conn:
                active_conn.commit()

            return {
                "review_id": review_id,
                "card_id": card_id,
                "rating": rating_enum.name,
                "old_stability": old_s,
                "new_stability": updated_card.stability,
                "old_difficulty": old_d,
                "new_difficulty": updated_card.difficulty,
                "scheduled_days": scheduled_days,
                "due_timestamp": new_due_ts,
                "lapses": updated_card.lapses
            }

    def get_memory_stats(self) -> Dict[str, Any]:
        self.init_db()
        now_ts = int(time.time())
        with self.get_connection() as conn:
            total = conn.execute("SELECT COUNT(*) FROM srs_cards").fetchone()[0]
            due = conn.execute(f"SELECT COUNT(*) FROM srs_cards WHERE due_timestamp <= ? AND state != {State.SUSPENDED.value}", (now_ts,)).fetchone()[0]
            suspended = conn.execute(f"SELECT COUNT(*) FROM srs_cards WHERE state = {State.SUSPENDED.value}").fetchone()[0]
            leeches = conn.execute("SELECT COUNT(*) FROM srs_cards WHERE lapses >= 2").fetchone()[0]
            reviewed = conn.execute("SELECT COUNT(*) FROM srs_reviews").fetchone()[0]
            avg_s = conn.execute("SELECT AVG(stability) FROM srs_cards WHERE reps > 0").fetchone()[0] or 0.0
            avg_d = conn.execute("SELECT AVG(difficulty) FROM srs_cards WHERE reps > 0").fetchone()[0] or 0.0

            decks_rows = conn.execute(f"""
                SELECT deck, COUNT(*) as total_cards,
                       SUM(CASE WHEN due_timestamp <= ? AND state != {State.SUSPENDED.value} THEN 1 ELSE 0 END) as due_cards
                FROM srs_cards GROUP BY deck
            """, (now_ts,)).fetchall()

            decks = [{"deck": r["deck"], "total": r["total_cards"], "due": r["due_cards"]} for r in decks_rows]

            return {
                "total_cards": total,
                "due_today": due,
                "suspended": suspended,
                "leeches": leeches,
                "total_reviews": reviewed,
                "avg_stability_days": round(avg_s, 2),
                "avg_difficulty": round(avg_d, 2),
                "decks": decks
            }

    def sync_all_vault(self, prune_orphans: bool = True) -> Tuple[int, int, int, int]:
        target_root = self.vault_root or require_vault_root(fallback_to_global=True)
        cards: List[Dict[str, Any]] = []
        for sdir in [target_root / "20_Concepts", target_root / "30_Academic Operations"]:
            if sdir.exists():
                cards.extend(parse_markdown_for_cards(sdir, vault_root=target_root))

        inserted, updated, unchanged = self.sync_vault_cards(cards)
        pruned = 0
        if prune_orphans and cards:
            active_ids = [
                c.get("card_id") or c.get("id") or compute_card_id(c.get("source", ""), c["question"])
                for c in cards
            ]
            pruned = self.prune_orphaned_cards(active_ids)
        return inserted, updated, unchanged, pruned
