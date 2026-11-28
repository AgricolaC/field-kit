"""store.py —— Item registry, concept links, and SQLite store guards for the study engine."""

from __future__ import annotations

import hashlib
import os
import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from frontmatter import parse_note_header
from srs.db import (
    CARD_REGEX,
    SpacedRepetitionStore,
    compute_card_id,
    compute_content_hash,
)
from study.types import Item

PROBLEM_BLOCK_REGEX = re.compile(
    r"<!--\s*srs-problem-begin(?::\s*([^\n\r>]+))?\s*-->([\s\S]*?)<!--\s*srs-problem-end\s*-->",
    re.IGNORECASE,
)

WIKILINK_REGEX = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")


def ensure_study_schema(store: SpacedRepetitionStore) -> None:
    store.init_db()
    with store.get_connection() as conn:
        cols = [r["name"] if hasattr(r, "keys") else r[1] for r in conn.execute("PRAGMA table_info(srs_cards)").fetchall()]
        if "kind" not in cols:
            conn.execute("ALTER TABLE srs_cards ADD COLUMN kind TEXT NOT NULL DEFAULT 'card';")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS study_item_concepts (
                card_id TEXT NOT NULL,
                concept_path TEXT NOT NULL,
                source TEXT NOT NULL,
                PRIMARY KEY (card_id, concept_path)
            );
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS study_sessions (
                session_id TEXT PRIMARY KEY,
                mode TEXT NOT NULL,
                seed INTEGER NOT NULL,
                plan_json TEXT NOT NULL,
                created_ts INTEGER NOT NULL,
                deadline_ts INTEGER,
                ended_ts INTEGER
            );
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS study_grades (
                grade_id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                card_id TEXT NOT NULL,
                grader TEXT NOT NULL,
                rating INTEGER NOT NULL,
                verdict_json TEXT,
                rationale TEXT NOT NULL DEFAULT '',
                rubric TEXT NOT NULL DEFAULT '',
                confidence REAL,
                latency_ms INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL,
                review_id INTEGER,
                created_ts INTEGER NOT NULL
            );
        """)

        conn.execute("CREATE INDEX IF NOT EXISTS idx_study_grades_session ON study_grades(session_id);")
        # Timed practice windows for Retrieval minutes. `review_latency_ms` stays the
        # recall latency (prompt to reveal); a window runs from the prompt to the
        # rating, or covers one relearn pass, which never reaches FSRS.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS study_activity (
                activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                card_id TEXT NOT NULL,
                kind TEXT NOT NULL CHECK(kind IN ('review', 'relearn')),
                review_id INTEGER UNIQUE,
                ended_ts INTEGER NOT NULL,
                duration_ms INTEGER NOT NULL CHECK(duration_ms >= 0),
                outcome TEXT CHECK(outcome IS NULL OR outcome IN ('got', 'again')),
                CHECK((kind = 'review') = (review_id IS NOT NULL))
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_study_activity_ended ON study_activity(ended_ts);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_item_concepts_concept ON study_item_concepts(concept_path);")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS study_radar_log (
                day TEXT NOT NULL,
                pursuit_id TEXT NOT NULL,
                event TEXT NOT NULL,
                status TEXT NOT NULL,
                PRIMARY KEY (day, pursuit_id, event)
            );
        """)
        conn.commit()


def concept_card_id(rel_path: str) -> str:
    return hashlib.sha256(("concept:" + rel_path).encode("utf-8")).hexdigest()[:16]


def problem_card_id(rel_path: str, question: str) -> str:
    return compute_card_id(rel_path, "problem:" + question.strip())


def is_concept_note(rel_path: str, frontmatter: dict) -> bool:
    norm_path = rel_path.replace("\\", "/").lstrip("/")
    if not norm_path.startswith("20_Concepts/"):
        return False
    if not norm_path.endswith(".md"):
        return False
    filename = Path(norm_path).name
    if filename.startswith("00_") or filename.upper() in {"AGENTS.MD", "CLAUDE.MD"}:
        return False
    fm_type = frontmatter.get("type") if frontmatter else None
    if isinstance(fm_type, str) and fm_type.strip().lower() in {"moc", "index", "atlas"}:
        return False
    if isinstance(fm_type, (list, tuple, set)) and any(str(x).strip().lower() in {"moc", "index", "atlas"} for x in fm_type):
        return False
    return True


def _concept_deck_for_path(rel_path: str) -> str:
    norm_path = rel_path.replace("\\", "/").lstrip("/")
    under = Path(norm_path).relative_to("20_Concepts")
    if len(under.parts) > 1:
        return f"Concept::{under.parts[0]}"
    return "Concept::General"


def sync_concept_items(store: SpacedRepetitionStore, vault_root: Path, now_ts: int) -> Dict[str, int]:
    vault_root = Path(vault_root)
    concepts_dir = vault_root / "20_Concepts"
    concept_items: List[Dict[str, Any]] = []

    if concepts_dir.exists():
        for root, dirs, files in os.walk(concepts_dir):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for f in sorted(files):
                if not f.endswith(".md") or f.startswith("."):
                    continue
                file_path = Path(root) / f
                try:
                    rel_path = file_path.relative_to(vault_root).as_posix()
                except ValueError:
                    rel_path = file_path.as_posix()

                try:
                    header = parse_note_header(file_path)
                except Exception:
                    continue

                if not is_concept_note(rel_path, header.frontmatter):
                    continue

                try:
                    raw_content = file_path.read_text(encoding="utf-8")
                except Exception:
                    continue

                body = raw_content[header.body_offset:]
                title_val = header.frontmatter.get("title")
                if title_val and str(title_val).strip():
                    question = str(title_val).strip()
                else:
                    heading_match = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
                    if heading_match:
                        question = heading_match.group(1).strip()
                    else:
                        question = file_path.stem

                deck = _concept_deck_for_path(rel_path)
                content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]
                cid = concept_card_id(rel_path)

                concept_items.append({
                    "card_id": cid,
                    "doc_path": rel_path,
                    "deck": deck,
                    "question": question,
                    "content_hash": content_hash,
                })

    inserted = 0
    updated = 0
    unchanged = 0
    pruned = 0
    renamed = 0

    with store.get_connection() as conn:
        active_set = {c["card_id"] for c in concept_items}
        new_hash_counts: Dict[str, int] = {}
        for c in concept_items:
            new_hash_counts[c["content_hash"]] = new_hash_counts.get(c["content_hash"], 0) + 1
        orphans_by_hash: Dict[str, List[str]] = {}
        for r in conn.execute("SELECT card_id, content_hash FROM srs_cards WHERE kind = 'concept'"):
            if r["card_id"] not in active_set:
                orphans_by_hash.setdefault(r["content_hash"], []).append(r["card_id"])

        for c in concept_items:
            cid = c["card_id"]
            row = conn.execute("SELECT question, deck, content_hash FROM srs_cards WHERE card_id = ?", (cid,)).fetchone()
            old_ids = orphans_by_hash.get(c["content_hash"], [])
            if row is None and len(old_ids) == 1 and new_hash_counts[c["content_hash"]] == 1:
                # A renamed or moved note keeps its body, so its hash finds the old
                # row: carry the FSRS state and review history to the new id.
                _rekey_concept(conn, old_ids.pop(), c, now_ts)
                renamed += 1
                continue
            if row is None:
                conn.execute("""
                    INSERT INTO srs_cards (
                        card_id, doc_path, header_path, deck, modality, question, answer,
                        content_hash, difficulty, stability, retrievability, due_timestamp,
                        last_review_timestamp, reps, lapses, state, created_at, updated_at, kind
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    cid, c["doc_path"], "", c["deck"], "concept", c["question"], "",
                    c["content_hash"], 5.0, 0.0, 1.0, now_ts, None, 0, 0, 0, now_ts, now_ts, "concept"
                ))
                inserted += 1
            else:
                if row["content_hash"] != c["content_hash"] or row["question"] != c["question"] or row["deck"] != c["deck"]:
                    conn.execute("""
                        UPDATE srs_cards
                        SET question = ?, deck = ?, content_hash = ?, updated_at = ?
                        WHERE card_id = ?
                    """, (c["question"], c["deck"], c["content_hash"], now_ts, cid))
                    updated += 1
                else:
                    unchanged += 1

        # An empty scan means a missing or unreadable 20_Concepts, not a vault with
        # no concepts; pruning then would delete every concept's review history.
        active_cids = [c["card_id"] for c in concept_items]
        if active_cids:
            placeholders = ",".join("?" for _ in active_cids)
            orphan_rows = conn.execute(
                f"SELECT card_id, doc_path FROM srs_cards WHERE kind = 'concept' AND card_id NOT IN ({placeholders})",
                active_cids
            ).fetchall()
        else:
            orphan_rows = []

        pruned_cids = [r["card_id"] for r in orphan_rows]
        pruned_paths = [r["doc_path"] for r in orphan_rows]
        if pruned_cids:
            ph = ",".join("?" for _ in pruned_cids)
            ph_paths = ",".join("?" for _ in pruned_paths)
            conn.execute(
                f"DELETE FROM study_item_concepts WHERE card_id IN ({ph}) OR concept_path IN ({ph_paths})",
                pruned_cids + pruned_paths
            )
            conn.execute(f"DELETE FROM srs_reviews WHERE card_id IN ({ph})", pruned_cids)
            conn.execute(f"DELETE FROM srs_cards WHERE card_id IN ({ph})", pruned_cids)
            pruned = len(pruned_cids)

        conn.commit()

    return {"inserted": inserted, "updated": updated, "unchanged": unchanged,
            "pruned": pruned, "renamed": renamed}


def _rekey_concept(conn: sqlite3.Connection, old_id: str, c: Dict[str, Any], now_ts: int) -> None:
    conn.execute("""
        INSERT INTO srs_cards (
            card_id, doc_path, header_path, deck, modality, question, answer,
            content_hash, difficulty, stability, retrievability, due_timestamp,
            last_review_timestamp, reps, lapses, state, created_at, updated_at, kind
        )
        SELECT ?, ?, header_path, ?, modality, ?, answer,
               content_hash, difficulty, stability, retrievability, due_timestamp,
               last_review_timestamp, reps, lapses, state, created_at, ?, kind
        FROM srs_cards WHERE card_id = ?
    """, (c["card_id"], c["doc_path"], c["deck"], c["question"], now_ts, old_id))
    conn.execute("UPDATE srs_reviews SET card_id = ? WHERE card_id = ?", (c["card_id"], old_id))
    conn.execute("UPDATE study_grades SET card_id = ? WHERE card_id = ?", (c["card_id"], old_id))
    conn.execute("DELETE FROM study_item_concepts WHERE card_id = ?", (old_id,))
    conn.execute("DELETE FROM srs_cards WHERE card_id = ?", (old_id,))


def sync_problem_items(store: SpacedRepetitionStore, vault_root: Path, now_ts: int) -> Dict[str, int]:
    vault_root = Path(vault_root)
    problem_items: List[Dict[str, Any]] = []

    for sdir_name in ["20_Concepts", "30_Academic Operations", "60_Projects"]:
        sdir = vault_root / sdir_name
        if not sdir.exists():
            continue
        for root, dirs, files in os.walk(sdir):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for f in sorted(files):
                if not f.endswith(".md") or f.startswith("."):
                    continue
                file_path = Path(root) / f
                try:
                    rel_path = file_path.relative_to(vault_root).as_posix()
                except ValueError:
                    rel_path = file_path.as_posix()

                try:
                    content = file_path.read_text(encoding="utf-8")
                except Exception:
                    continue

                for deck_target, block in PROBLEM_BLOCK_REGEX.findall(content):
                    deck = deck_target.strip() if deck_target and deck_target.strip() else "Problem::General"
                    for q, a in CARD_REGEX.findall(block):
                        q_clean = q.strip()
                        a_clean = a.strip()
                        if not q_clean or not a_clean:
                            continue
                        cid = problem_card_id(rel_path, q_clean)
                        chash = compute_content_hash(q_clean, a_clean)
                        problem_items.append({
                            "card_id": cid,
                            "doc_path": rel_path,
                            "deck": deck,
                            "question": q_clean,
                            "answer": a_clean,
                            "content_hash": chash,
                        })

    inserted = 0
    updated = 0
    unchanged = 0
    pruned = 0

    with store.get_connection() as conn:
        for p in problem_items:
            cid = p["card_id"]
            row = conn.execute("SELECT question, answer, deck, content_hash FROM srs_cards WHERE card_id = ?", (cid,)).fetchone()
            if row is None:
                conn.execute("""
                    INSERT INTO srs_cards (
                        card_id, doc_path, header_path, deck, modality, question, answer,
                        content_hash, difficulty, stability, retrievability, due_timestamp,
                        last_review_timestamp, reps, lapses, state, created_at, updated_at, kind
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    cid, p["doc_path"], "", p["deck"], "problem", p["question"], p["answer"],
                    p["content_hash"], 5.0, 0.0, 1.0, now_ts, None, 0, 0, 0, now_ts, now_ts, "problem"
                ))
                inserted += 1
            else:
                if row["content_hash"] != p["content_hash"] or row["deck"] != p["deck"] or row["question"] != p["question"] or row["answer"] != p["answer"]:
                    conn.execute("""
                        UPDATE srs_cards
                        SET question = ?, answer = ?, deck = ?, content_hash = ?, updated_at = ?
                        WHERE card_id = ?
                    """, (p["question"], p["answer"], p["deck"], p["content_hash"], now_ts, cid))
                    updated += 1
                else:
                    unchanged += 1

        active_cids = [p["card_id"] for p in problem_items]
        if active_cids:
            placeholders = ",".join("?" for _ in active_cids)
            orphan_rows = conn.execute(
                f"SELECT card_id FROM srs_cards WHERE kind = 'problem' AND card_id NOT IN ({placeholders})",
                active_cids
            ).fetchall()
        else:
            orphan_rows = []  # same rule as card sync: an empty scan never prunes

        pruned_cids = [r["card_id"] for r in orphan_rows]
        if pruned_cids:
            ph = ",".join("?" for _ in pruned_cids)
            conn.execute(f"DELETE FROM study_item_concepts WHERE card_id IN ({ph})", pruned_cids)
            conn.execute(f"DELETE FROM srs_reviews WHERE card_id IN ({ph})", pruned_cids)
            conn.execute(f"DELETE FROM srs_cards WHERE card_id IN ({ph})", pruned_cids)
            pruned = len(pruned_cids)

        conn.commit()

    return {"inserted": inserted, "updated": updated, "unchanged": unchanged, "pruned": pruned}


def _build_concept_resolver(vault_root: Path) -> Tuple[Dict[str, str], Dict[str, List[str]], Set[str]]:
    exact_map: Dict[str, str] = {}
    stem_map: Dict[str, List[str]] = {}
    concept_paths: Set[str] = set()

    concepts_dir = vault_root / "20_Concepts"
    if concepts_dir.exists():
        for root, dirs, files in os.walk(concepts_dir):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for f in sorted(files):
                if not f.endswith(".md") or f.startswith("."):
                    continue
                file_path = Path(root) / f
                try:
                    rel_path = file_path.relative_to(vault_root).as_posix()
                except ValueError:
                    rel_path = file_path.as_posix()

                try:
                    header = parse_note_header(file_path)
                except Exception:
                    continue

                if not is_concept_note(rel_path, header.frontmatter):
                    continue

                concept_paths.add(rel_path)
                exact_map[rel_path] = rel_path
                if rel_path.endswith(".md"):
                    exact_map[rel_path[:-3]] = rel_path

                stem = file_path.stem.lower()
                stem_map.setdefault(stem, []).append(rel_path)

    for stem in stem_map:
        stem_map[stem].sort()

    return exact_map, stem_map, concept_paths


def sync_item_concepts(store: SpacedRepetitionStore, vault_root: Path) -> int:
    vault_root = Path(vault_root)
    exact_map, stem_map, concept_paths = _build_concept_resolver(vault_root)

    def resolve_concept(target: str) -> Optional[str]:
        target = target.strip()
        m = re.match(r"^\[\[([^\]|#]+)(?:#[^\]]*)?(?:\|[^\]]*)?\]\]$", target)
        if m:
            target = m.group(1).strip()
        target_norm = target.replace("\\", "/").lstrip("/")
        if target_norm in exact_map:
            return exact_map[target_norm]
        if target_norm + ".md" in exact_map:
            return exact_map[target_norm + ".md"]
        stem = Path(target_norm).stem.lower()
        if stem in stem_map and stem_map[stem]:
            return stem_map[stem][0]
        return None

    links: List[Tuple[str, str, str]] = []
    fm_cache: Dict[str, Dict[str, Any]] = {}

    with store.get_connection() as conn:
        all_cards = conn.execute("SELECT card_id, kind, doc_path, question, answer FROM srs_cards").fetchall()

        for card in all_cards:
            cid = card["card_id"]
            kind = card["kind"]
            doc_path = card["doc_path"]
            q = card["question"] or ""
            a = card["answer"] or ""

            # 1. home
            if kind == "concept":
                links.append((cid, doc_path, "home"))
            elif doc_path in concept_paths:
                links.append((cid, doc_path, "home"))

            # 2. inline
            for wikilink in WIKILINK_REGEX.findall(q + "\n" + a):
                resolved = resolve_concept(wikilink)
                if resolved:
                    links.append((cid, resolved, "inline"))

            # 3. note
            if doc_path not in fm_cache:
                fp = vault_root / doc_path
                if fp.is_file():
                    try:
                        fm_cache[doc_path] = parse_note_header(fp).frontmatter
                    except Exception:
                        fm_cache[doc_path] = {}
                else:
                    fm_cache[doc_path] = {}

            fm = fm_cache[doc_path]
            concepts_val = fm.get("concepts", [])
            if isinstance(concepts_val, str):
                concepts_val = [concepts_val]
            elif not isinstance(concepts_val, list):
                concepts_val = []

            for entry in concepts_val:
                if isinstance(entry, str):
                    resolved = resolve_concept(entry)
                    if resolved:
                        links.append((cid, resolved, "note"))

        conn.execute("DELETE FROM study_item_concepts")
        conn.executemany(
            "INSERT OR IGNORE INTO study_item_concepts (card_id, concept_path, source) VALUES (?, ?, ?)",
            links
        )
        count = conn.execute("SELECT COUNT(*) FROM study_item_concepts").fetchone()[0]
        conn.commit()
        return count


def sync_all(store: SpacedRepetitionStore, vault_root: Path, now_ts: int) -> Dict[str, Any]:
    vault_root = Path(vault_root)
    ensure_study_schema(store)

    ins, upd, unc, prn = store.sync_all_vault(prune_orphans=True)
    cards_res = {"inserted": ins, "updated": upd, "unchanged": unc, "pruned": prn}

    concepts_res = sync_concept_items(store, vault_root, now_ts)
    problems_res = sync_problem_items(store, vault_root, now_ts)
    links_res = sync_item_concepts(store, vault_root)

    return {
        "cards": cards_res,
        "concepts": concepts_res,
        "problems": problems_res,
        "links": links_res,
    }


def load_items(
    store: SpacedRepetitionStore,
    kinds: Optional[Sequence[str]] = None,
    include_suspended: bool = False,
) -> List[Item]:
    with store.get_connection() as conn:
        concept_rows = conn.execute(
            "SELECT card_id, concept_path FROM study_item_concepts ORDER BY card_id, concept_path"
        ).fetchall()
        item_concepts_map: Dict[str, List[str]] = {}
        for r in concept_rows:
            item_concepts_map.setdefault(r["card_id"], []).append(r["concept_path"])

        conditions: List[str] = []
        params: List[Any] = []

        if kinds:
            placeholders = ",".join("?" for _ in kinds)
            conditions.append(f"kind IN ({placeholders})")
            params.extend(kinds)

        if not include_suspended:
            conditions.append("state != -1")

        query = "SELECT * FROM srs_cards"
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY card_id ASC"

        rows = conn.execute(query, params).fetchall()
        items: List[Item] = []

        for row in rows:
            cid = row["card_id"]
            c_tuple = tuple(sorted(item_concepts_map.get(cid, [])))
            items.append(
                Item(
                    card_id=cid,
                    kind=row["kind"],
                    doc_path=row["doc_path"],
                    deck=row["deck"],
                    question=row["question"],
                    state=row["state"],
                    stability=float(row["stability"]),
                    difficulty=float(row["difficulty"]),
                    last_review_ts=row["last_review_timestamp"],
                    due_ts=row["due_timestamp"],
                    reps=row["reps"] or 0,
                    lapses=row["lapses"] or 0,
                    concepts=c_tuple,
                )
            )

        return items
