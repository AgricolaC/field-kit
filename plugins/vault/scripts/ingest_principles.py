#!/usr/bin/env python3
"""
ingest_principles —— L2 Principle Extraction Module.

Extracts principles, claims, decisions, and open questions from vault markdown notes
and indexes them into principles.sqlite without creating intermediate notes.
Merges existing vs new principles with versioned history and soft-deletion.

Usage:
    python ingest_principles.py "notes/strategy.md" --vault "<VAULT_ROOT>"
    python ingest_principles.py --all --vault "<VAULT_ROOT>"
"""
import argparse
import difflib
import json
import re
import sqlite3
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import graphify_common as gc
import vault_root
from frontmatter import strip_frontmatter

# ───────────────────────────────────────────
# Prompt
# ───────────────────────────────────────────

# Blacklist: Skip raw conversational logs, clip dumps, or templates
INGEST_BLACKLIST = (
    "daily", "daily-report", "untitled", "linear issues/",
    "templates/", ".trash/", "clippings", "clipping",
    "chatlog", "transcript", "meeting-notes",
)

MIN_CONTENT_CHARS = 100  # Skip documents shorter than this

VALID_TYPES = {"principle", "claim", "decision", "question"}
VALID_SCOPES = {"global", "local", "project", "personal"}

QUESTION_MARKERS = ("?", "why", "how", "what", "whether", "todo", "open question")
DECISION_VERBS = ("decided", "adopt", "choose", "agreed", "plan to", "will use", "commit to", "standardize")
PRINCIPLE_KEYWORDS = ("principle", "rule", "standard", "must", "prohibit", "forbidden", "should", "prefer", "priority", "always", "never")
INVARIANT_KEYWORDS = ("invariant", "core invariant", "guardrail", "guardrails", "must always", "strictly", "cannot", "mandate", "contract")

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"
LATEST_SCHEMA_VERSION = 3


def get_schema_version(conn: sqlite3.Connection) -> int:
    return int(conn.execute("PRAGMA user_version").fetchone()[0])


def _set_schema_version(conn: sqlite3.Connection, version: int) -> None:
    conn.execute(f"PRAGMA user_version = {int(version)}")


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return bool(row)


def _list_migration_files() -> list[tuple[int, Path]]:
    if not MIGRATIONS_DIR.exists():
        return []
    migrations = []
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        match = re.match(r"^(\d+)_", path.name)
        if match:
            migrations.append((int(match.group(1)), path))
    migrations.sort(key=lambda item: item[0])
    return migrations


def _run_migrations(conn: sqlite3.Connection) -> None:
    current = get_schema_version(conn)
    for version, path in _list_migration_files():
        if version <= current:
            continue
        sql = path.read_text(encoding="utf-8")
        conn.executescript(sql)
        _set_schema_version(conn, version)
        conn.commit()


def init_database(db_path: Path):
    """Initializes sqlite database idempotently via migrations."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        _run_migrations(conn)
        _ensure_indexes(conn)
        conn.commit()
    finally:
        conn.close()


def _ensure_indexes(conn: sqlite3.Connection):
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_principles_doc_path ON principles(doc_path)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_principles_type ON principles(type)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_principles_deleted_at ON principles(deleted_at)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_history_principle_id ON principle_history(principle_id)"
    )


# ───────────────────────────────────────────
# Principle Extraction: LLM + Rule Fallback
# ───────────────────────────────────────────

def _normalize(items: list[dict]) -> list[dict]:
    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        ptype = it.get("type", "claim")
        if ptype not in VALID_TYPES:
            ptype = "claim"
        scope = it.get("scope", "local")
        if scope not in VALID_SCOPES:
            scope = "local"
        content = str(it.get("content", "")).strip()[:200]
        if not content:
            continue
        conf = it.get("confidence", 0.7)
        try:
            conf = max(0.0, min(1.0, float(conf)))
        except (ValueError, TypeError):
            conf = 0.7
        out.append({"type": ptype, "content": content, "confidence": conf, "scope": scope})
    return out

SKIP_PATTERNS = [
    re.compile(r"(doc|report|data)?\s*(generated|created|updated|exported)\s*at[:\s]*\d{4}", re.I),
    re.compile(r"(date[-_]?(created|updated|published|modified)|created|updated)\s*:\s*\d{4}", re.I),
    re.compile(r"\[\[\d{4}-\d{2}-\d{2}.*?\]\]"),
    re.compile(r"^\s*\d{4}[-/]\d{1,2}[-/]?\d{0,2}\s*$"),
    re.compile(r"^(type|status|tags|aliases|uid|domain|topics|sources|pursuit)\s*:", re.I),
]

ANCHOR_PATTERNS = [
    (re.compile(r"^(?:[-*]|\d+\.)\s+\*{0,2}(?:core\s+)?invariant(?:\s*\d+)?(?:\s*\([^)]+\))?\*{0,2}\s*:\s*(.*)", re.I), "principle", 0.85),
    (re.compile(r"^(?:[-*]|\d+\.)\s+\*{0,2}principle(?:\s+\d+)?\*{0,2}\s*:\s*(.*)", re.I), "principle", 0.85),
    (re.compile(r"^(?:[-*]|\d+\.)\s+\*{0,2}(?:guardrail|guardrails)\*{0,2}\s*:\s*(.*)", re.I), "principle", 0.80),
    (re.compile(r"^(?:[-*]|\d+\.)\s+\*{0,2}(?:rule(?:\s*\d+)?|bridging\s+rule)\*{0,2}\s*:\s*(.*)", re.I), "principle", 0.80),
    (re.compile(r"^(?:[-*]|\d+\.)\s+\*{0,2}(?:decision(?:\s*\d+)?|adr|architectural\s+decision)\*{0,2}\s*:\s*(.*)", re.I), "decision", 0.75),
    (re.compile(r"^(?:[-*]|\d+\.)\s+\*{0,2}(?:open\s+question|unresolved\s+question)\*{0,2}\s*:\s*(.*)", re.I), "question", 0.70),
    (re.compile(r"^#+\s+(?:principle\s+\d+|core\s+invariants?|architectural\s+invariants?)[:\s*]*(.*)", re.I), "principle", 0.80),
]

EXCLUDE_PATTERNS = [
    re.compile(r"standard\s+(?:deviation|error|normal|basis|euclidean|form|scaler)", re.I),
    re.compile(r"decision\s+boundar(?:y|ies)", re.I),
    re.compile(r"(?:presentation\s+slides|homework|submission|exam\s+rules|grading|exam\s+topics)", re.I),
    re.compile(r"^(?:📄|source:|reference:|author:|date[-_]?\w*:|status:|tags:|uid:|domain:|topics:|pursuit:)", re.I),
    re.compile(r"(\\\w+|[$]{1,2})"),
]

SECTION_PATTERN = re.compile(r"^#+\s+.*(?:principles?|invariants?|guardrails?|operating\s+contract|core\s+rules).*", re.I)


def _is_record_content(sentence: str) -> bool:
    """Detects purely temporal log lines or metadata that should not be extracted."""
    return any(p.search(sentence) for p in SKIP_PATTERNS) or any(p.search(sentence) for p in EXCLUDE_PATTERNS)


def _rule_based_extract(title: str, content: str) -> list[dict]:
    """
    High-precision rule-based extraction. Offline by construction: no model call, no network.
    Requires structural anchors (Core Invariant:, Principle N:, Guardrails:, Rule:) or explicit
    membership within an invariant/principle section to avoid false positives on math notes.
    """
    body = strip_frontmatter(content)
    results = []
    seen = set()
    in_principles_section = False

    for line in body.splitlines():
        s = line.strip()
        if not s or len(s) < 10:
            continue

        if s.startswith("#"):
            in_principles_section = bool(SECTION_PATTERN.match(s))
            if in_principles_section:
                m = re.match(r"^#+\s+(?:principle\s+\d+|core\s+invariants?|architectural\s+invariants?)[:\s*]*(.*)", s, re.I)
                if m:
                    h_text = m.group(1).strip()
                    if len(h_text) >= 6:
                        key = h_text[:40].lower()
                        if key not in seen:
                            seen.add(key)
                            results.append({"type": "principle", "content": h_text[:120], "confidence": 0.80, "scope": "local"})
            continue

        if any(p.search(s) for p in EXCLUDE_PATTERNS) or _is_record_content(s):
            continue

        matched = False
        for pat, ptype, conf in ANCHOR_PATTERNS:
            m = pat.match(s)
            if m:
                c_text = m.group(1).strip() if m.groups() else s
                c_text = gc.clean_markdown(re.sub(r"^\*{1,2}|\*{1,2}$", "", c_text)).strip()
                if 10 <= len(c_text) <= 160:
                    key = c_text[:40].lower()
                    if key not in seen:
                        seen.add(key)
                        results.append({"type": ptype, "content": c_text[:120], "confidence": conf, "scope": "local"})
                        matched = True
                        break

        if not matched and in_principles_section and re.match(r"^(\d+\.|[-*])\s+", s):
            clean_raw = re.sub(r"^(\d+\.|[-*])\s+", "", s).strip()
            m_bold = re.match(r"^\*\*([^*]+)\*\*[:\s]+(.*)", clean_raw)
            if m_bold:
                lead = gc.clean_markdown(m_bold.group(1)).strip()
                rest = gc.clean_markdown(m_bold.group(2)).strip()
                if len(lead) >= 3 and len(rest) >= 10:
                    text = f"{lead}: {rest}"
                    key = text[:40].lower()
                    if key not in seen and 12 <= len(text) <= 160:
                        seen.add(key)
                        results.append({"type": "principle", "content": text[:120], "confidence": 0.75, "scope": "local"})
            elif any(w in clean_raw.lower() for w in ("must always", "strictly", "cannot", "never")):
                clean = gc.clean_markdown(clean_raw)
                key = clean[:40].lower()
                if key not in seen and 12 <= len(clean) <= 160:
                    seen.add(key)
                    results.append({"type": "principle", "content": clean[:120], "confidence": 0.70, "scope": "local"})

        if len(results) >= 25:
            break

    return results
def extract_principles(title: str, content: str) -> tuple[list[dict], str]:
    """Returns (principles, method). Extraction is rule-based and fully offline."""
    return _rule_based_extract(title, content), "rule"


def _record_history(conn, principle_id: int, version: int, content: str, change_type: str):
    conn.execute(
        "INSERT INTO principle_history(principle_id, version, content, change_type) "
        "VALUES (?,?,?,?)",
        (principle_id, version, content, change_type),
    )


# ───────────────────────────────────────────
# Intelligent Merge & History Tracking
# ───────────────────────────────────────────

def _text_similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b).ratio()


def prune_history(conn, retention_days: int = 90) -> int:
    """Removes history deletion records older than retention period."""
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM principle_history WHERE change_type='delete' AND changed_at < datetime('now', ?)",
        (f"-{retention_days} days",)
    )
    return cur.rowcount


def prune_deleted_principles(conn, retention_days: int = 90) -> int:
    """Physically removes soft-deleted principles older than retention period."""
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM principles WHERE deleted_at IS NOT NULL AND deleted_at < datetime('now', ?)",
        (f"-{retention_days} days",)
    )
    return cur.rowcount


def merge_doc_principles(conn, doc_path: str, doc_title: str, new_principles: list[dict]):
    """
    Intelligently merges new and old principles for a document:
      similarity > 0.92  -> update content in-place (record history)
      0.80 - 0.92        -> old principle superseded, new principle version + 1
      < 0.80             -> new distinct principle
      unmatched old      -> soft delete (deleted_at)
    """
    cur = conn.cursor()
    cur.execute(
        "SELECT id, content, version FROM principles WHERE doc_path=? AND deleted_at IS NULL",
        (doc_path,),
    )
    old = [{"id": r[0], "content": r[1], "version": r[2]} for r in cur.fetchall()]
    matched_old_ids = set()
    stats = {"updated": 0, "superseded": 0, "inserted": 0, "deleted": 0}
    now = gc.now_iso()

    sim_fn, sim_method = _text_similarity, "text_edit"
    stats["sim_method"] = sim_method

    for np_ in new_principles:
        best_id, best_ver, best_sim = None, 1, 0.0
        for o in old:
            if o["id"] in matched_old_ids:
                continue
            sim = sim_fn(np_["content"], o["content"])
            if sim > best_sim:
                best_id, best_ver, best_sim = o["id"], o["version"], sim

        if best_sim > 0.92 and best_id is not None:
            cur.execute(
                "UPDATE principles SET content=?, confidence=?, scope=?, type=?, updated_at=? WHERE id=?",
                (np_["content"], np_["confidence"], np_["scope"], np_["type"], now, best_id),
            )
            _record_history(conn, best_id, best_ver, np_["content"], "update")
            matched_old_ids.add(best_id)
            stats["updated"] += 1
        elif best_sim >= 0.80 and best_id is not None:
            cur.execute(
                "INSERT INTO principles(doc_path, doc_title, type, content, confidence, scope, version) "
                "VALUES (?,?,?,?,?,?,?)",
                (doc_path, doc_title, np_["type"], np_["content"], np_["confidence"],
                 np_["scope"], best_ver + 1),
            )
            new_id = cur.lastrowid
            cur.execute("UPDATE principles SET superseded_by=?, deleted_at=? WHERE id=?",
                        (new_id, now, best_id))
            _record_history(conn, best_id, best_ver, "", "supersede")
            _record_history(conn, new_id, best_ver + 1, np_["content"], "create")
            matched_old_ids.add(best_id)
            stats["superseded"] += 1
        else:
            cur.execute(
                "INSERT INTO principles(doc_path, doc_title, type, content, confidence, scope, version) "
                "VALUES (?,?,?,?,?,?,1)",
                (doc_path, doc_title, np_["type"], np_["content"], np_["confidence"], np_["scope"]),
            )
            new_id = cur.lastrowid
            _record_history(conn, new_id, 1, np_["content"], "create")
            stats["inserted"] += 1

    # Unmatched old principles -> soft delete
    for o in old:
        if o["id"] not in matched_old_ids:
            cur.execute("UPDATE principles SET deleted_at=? WHERE id=?", (now, o["id"]))
            _record_history(conn, o["id"], o["version"], "", "delete")
            stats["deleted"] += 1

    return stats


# ───────────────────────────────────────────
# Ingestion Pipeline
# ───────────────────────────────────────────

def _is_blacklisted(rel_path: str) -> bool:
    low = rel_path.lower().replace("\\", "/")
    return any(k in low for k in INGEST_BLACKLIST)


def _cleanup_blacklisted_doc(db_path: Path, rel: str) -> int:
    """Soft-deletes principles from a blacklisted document."""
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, version FROM principles WHERE doc_path=? AND deleted_at IS NULL", (rel,))
        rows = cur.fetchall()
        if not rows:
            return 0
        now = gc.now_iso()
        for pid, ver in rows:
            cur.execute("UPDATE principles SET deleted_at=? WHERE id=?", (now, pid))
            _record_history(conn, pid, ver, "", "delete")
        cur.execute("UPDATE doc_meta SET ingest_status='skipped', principle_count=0 WHERE doc_path=?", (rel,))
        conn.commit()
        return len(rows)
    finally:
        conn.close()


def ingest_single(doc_path, vault_path: Path, force: bool = False, logger=None) -> dict:
    vault_path = Path(vault_path)
    db_path = gc.get_principles_db(vault_path)
    init_database(db_path)

    p = Path(doc_path)
    if not p.is_absolute():
        p = vault_path / doc_path
    if not p.exists():
        return {"status": "error", "doc_path": str(doc_path), "message": "file not found"}

    rel = str(p.relative_to(vault_path)).replace("\\", "/")
    if _is_blacklisted(rel):
        cleaned = _cleanup_blacklisted_doc(db_path, rel)
        return {"status": "skipped", "doc_path": rel, "message": "blacklisted",
                "cleaned": cleaned, "principles_count": 0}

    try:
        content = p.read_text(encoding="utf-8")
    except Exception as e:
        return {"status": "error", "doc_path": rel, "message": f"read failed: {e}"}

    clean = gc.clean_markdown(content)
    if len(clean) < MIN_CONTENT_CHARS:
        _update_doc_meta(db_path, rel, p.stem, gc.content_hash(content), len(clean), 0, "skipped")
        return {"status": "skipped", "doc_path": rel, "message": "content too short", "principles_count": 0}

    chash = gc.content_hash(content)
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        cur.execute("SELECT content_hash FROM doc_meta WHERE doc_path=?", (rel,))
        row = cur.fetchone()
        if row and row[0] == chash and not force:
            return {"status": "skipped", "doc_path": rel, "message": "unchanged (hash match)",
                    "principles_count": 0}

        principles, method = extract_principles(p.stem, content)
        stats = merge_doc_principles(conn, rel, p.stem, principles)

        cur.execute("SELECT COUNT(*) FROM principles WHERE doc_path=? AND deleted_at IS NULL", (rel,))
        active_count = cur.fetchone()[0]

        cdate, csrc = gc.get_content_date(p)
        cdate_s = cdate.isoformat() if cdate else None

        cur.execute(
            "INSERT INTO doc_meta(doc_path, doc_title, content_hash, word_count, principle_count, "
            "last_ingested_at, ingest_status, content_date, content_date_source) VALUES (?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(doc_path) DO UPDATE SET content_hash=excluded.content_hash, "
            "word_count=excluded.word_count, principle_count=excluded.principle_count, "
            "last_ingested_at=excluded.last_ingested_at, ingest_status=excluded.ingest_status, "
            "content_date=excluded.content_date, content_date_source=excluded.content_date_source",
            (rel, p.stem, chash, len(clean), active_count, gc.now_iso(), "success", cdate_s, csrc),
        )
        conn.commit()
    finally:
        conn.close()

    if logger:
        logger.info(f"ingest {rel}: method={method} extracted={len(principles)} "
                    f"merge={stats} active={active_count}")
    return {
        "status": "ok", "doc_path": rel, "method": method,
        "principles_count": active_count, "extracted": len(principles), "merge": stats,
    }


def _update_doc_meta(db_path, rel, title, chash, wc, pc, status):
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            "INSERT INTO doc_meta(doc_path, doc_title, content_hash, word_count, principle_count, "
            "last_ingested_at, ingest_status) VALUES (?,?,?,?,?,?,?) "
            "ON CONFLICT(doc_path) DO UPDATE SET content_hash=excluded.content_hash, "
            "word_count=excluded.word_count, principle_count=excluded.principle_count, "
            "last_ingested_at=excluded.last_ingested_at, ingest_status=excluded.ingest_status",
            (rel, title, chash, wc, pc, gc.now_iso(), status),
        )
        conn.commit()
    finally:
        conn.close()


def ingest_all(vault_path: Path, force: bool = False, limit: int | None = None) -> dict:
    vault_path = Path(vault_path)
    logger = gc.setup_logger("ingest", vault_path)
    files = gc.list_vault_markdown(vault_path)
    files = [f for f in files if not _is_blacklisted(str(f.relative_to(vault_path)))]
    if limit:
        files = files[:limit]

    total = len(files)
    processed = skipped = errors = 0
    logger.info(f"ingest_all start: {total} candidate docs (force={force})")
    for i, f in enumerate(files, 1):
        res = ingest_single(f, vault_path, force=force, logger=logger)
        st = res.get("status")
        if st == "ok":
            processed += 1
        elif st == "skipped":
            skipped += 1
        else:
            errors += 1
        if i % 50 == 0:
            logger.info(f"progress {i}/{total} processed={processed} skipped={skipped} errors={errors}")
    gc.rotate_logs(vault_path)

    try:
        db_path = gc.get_principles_db(vault_path)
        conn = sqlite3.connect(str(db_path))
        try:
            h = prune_history(conn)
            d = prune_deleted_principles(conn)
            conn.commit()
            logger.info(f"pruned history={h} deleted_principles={d}")
        finally:
            conn.close()
    except Exception as e:
        logger.warning(f"prune failed: {e}")
    summary = {"status": "ok", "total": total, "processed": processed,
               "skipped": skipped, "errors": errors}
    logger.info(f"ingest_all done: {summary}")
    return summary


def main():
    parser = argparse.ArgumentParser(description="Extract principles from Obsidian notes")
    parser.add_argument("doc", nargs="?", help="Path to markdown document (relative or absolute)")
    parser.add_argument("--vault", help="Path to vault root")
    parser.add_argument("--all", action="store_true", help="Process all documents in vault")
    parser.add_argument("--force", action="store_true", help="Force reprocessing ignoring content hash")
    parser.add_argument("--limit", type=int, help="Limit number of documents processed (debug)")
    args = parser.parse_args()

    vault = vault_root.require(args.vault)

    if args.all:
        print(json.dumps(ingest_all(vault, force=args.force, limit=args.limit), ensure_ascii=False))
    elif args.doc:
        logger = gc.setup_logger("ingest", vault)
        print(json.dumps(ingest_single(args.doc, vault, force=args.force, logger=logger),
                         ensure_ascii=False))
    else:
        print(json.dumps({"status": "error", "message": "Specify doc path or --all"}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
