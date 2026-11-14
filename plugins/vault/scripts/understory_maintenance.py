"""Local, non-repairing diagnostics and recoverable SQLite snapshots."""

import hashlib
import importlib
import json
import os
import shutil
import sqlite3
import tempfile
import time
import uuid
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path


EXCLUDED_DIRECTORIES = {"backups", "artifacts", "scripts", ".git", "__pycache__"}
STORE_SUFFIXES = {".sqlite", ".sqlite3", ".db"}


def _status(statuses):
    values = set(statuses)
    return next((value for value in ("fail", "unknown", "warn") if value in values), "pass")


def _machine_root(vault_root):
    machine = Path(vault_root).resolve() / ".understory"
    if machine.is_symlink():
        raise ValueError("Refusing a symlinked .understory directory")
    return machine


def _safe_child(root, relative):
    relative = Path(relative)
    if relative.is_absolute() or not relative.parts or any(part in {"..", "."} for part in relative.parts):
        raise ValueError("Expected a nonempty relative path without traversal")
    child = root / relative
    for parent in (child, *child.parents):
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError("Refusing a symlink in a source or snapshot path")
    if not child.resolve().is_relative_to(root.resolve()):
        raise ValueError("Path escapes its declared root")
    return child


def discover_stores(vault_root):
    """Find stores on disk, without following links or rediscovering snapshots."""
    machine = _machine_root(vault_root)
    stores = []
    if not machine.is_dir():
        return stores
    for directory, directories, filenames in os.walk(machine, onerror=_raise_scan_error):
        directories[:] = sorted(
            name for name in directories
            if name not in EXCLUDED_DIRECTORIES and not (Path(directory) / name).is_symlink()
        )
        for name in sorted(filenames):
            path = Path(directory) / name
            if path.suffix in STORE_SUFFIXES and not path.is_symlink() and path.is_file():
                stores.append(path)
    return sorted(stores)


def _raise_scan_error(error):
    raise error


def _load_vector_extension(connection):
    try:
        extension = importlib.import_module("sqlite_vec")
        connection.enable_load_extension(True)
        try:
            extension.load(connection)
        finally:
            connection.enable_load_extension(False)
        return None
    except (ImportError, AttributeError, OSError, sqlite3.Error) as error:
        return f"sqlite_vec unavailable: {error}"


@contextmanager
def _read_only(path):
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=1)
    try:
        connection.execute("PRAGMA query_only=ON")
        yield connection
    finally:
        connection.close()


def _check_error(error):
    detail = str(error)
    return {"status": "unknown" if "no such module" in detail.lower() else "fail", "detail": detail}


def _inspect(path):
    report = {"status": "unknown", "classification": "unclassified-preserve"}
    try:
        with _read_only(path) as connection:
            connection.execute("BEGIN")
            schema = connection.execute(
                "SELECT type, name, tbl_name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
            ).fetchall()
            report["schema"] = [list(row) for row in schema]
            report["user_version"] = connection.execute("PRAGMA user_version").fetchone()[0]
            tables = {row[1] for row in schema if row[0] == "table"}
            vector_extension = None
            if any("using vec0" in (row[3] or "").lower() for row in schema):
                vector_extension = _load_vector_extension(connection)
            if vector_extension:
                report["vector_support"] = {"status": "unknown", "detail": vector_extension}
            if tables & {"srs_reviews", "study_grades", "sessions", "predictions", "principle_history"}:
                report["classification"] = "history-preserve"
            elif tables & {"chunks", "daily_summary"}:
                report["classification"] = "derived-with-canonical-sources"
            try:
                result = [row[0] for row in connection.execute("PRAGMA integrity_check")]
                report["integrity"] = {"status": "pass" if result == ["ok"] else "fail", "detail": result}
            except sqlite3.Error as error:
                report["integrity"] = _check_error(error)
            if vector_extension and report["integrity"]["status"] == "pass":
                report["integrity"] = {"status": "unknown", "detail": vector_extension, "sqlite_result": result}
            try:
                violations = connection.execute("PRAGMA foreign_key_check").fetchall()
                report["foreign_keys"] = {"status": "fail" if violations else "pass", "violations": [list(row) for row in violations]}
            except sqlite3.Error as error:
                report["foreign_keys"] = _check_error(error)
            counts = {}
            count_errors = {}
            for name in sorted(tables):
                try:
                    quoted = '"' + name.replace('"', '""') + '"'
                    counts[name] = connection.execute(f"SELECT COUNT(*) FROM {quoted}").fetchone()[0]
                except sqlite3.Error as error:
                    counts[name] = None
                    count_errors[name] = _check_error(error)
            report["table_counts"] = counts
            report["count_errors"] = count_errors
            statuses = [report["integrity"]["status"], report["foreign_keys"]["status"]]
            statuses.extend(check["status"] for check in count_errors.values())
            if vector_extension or not tables:
                statuses.append("unknown")
            if {"study_grades", "srs_reviews"}.issubset(tables):
                try:
                    pending = connection.execute("SELECT COUNT(*) FROM study_grades WHERE status='pending'").fetchone()[0]
                    dangling = connection.execute(
                        "SELECT COUNT(*) FROM study_grades g LEFT JOIN srs_reviews r ON r.review_id=g.review_id "
                        "WHERE g.status='committed' AND r.review_id IS NULL"
                    ).fetchone()[0]
                    report["study"] = {"pending_grades": pending, "dangling_committed_grades": dangling}
                    if dangling:
                        statuses.append("fail")
                    elif pending:
                        statuses.append("warn")
                except sqlite3.Error as error:
                    report["study"] = _check_error(error)
                    statuses.append(report["study"]["status"])
            report["status"] = _status(statuses)
    except (OSError, sqlite3.Error) as error:
        report.update(status="fail", integrity=_check_error(error))
    return report


def _freshness(path, vault_root):
    counts = dict.fromkeys(("current", "changed", "missing", "unreadable", "unsafe"), 0)
    issues = []
    with _read_only(path) as connection:
        rows = connection.execute("SELECT DISTINCT doc_path, content_hash FROM chunks").fetchall()
    for relative, expected_hash in rows:
        try:
            note = _safe_child(vault_root, relative)
            if not note.is_file():
                state = "missing"
            else:
                actual_hash = hashlib.sha256(note.read_bytes()).hexdigest()
                state = "current" if actual_hash == expected_hash else "changed"
        except (ValueError, TypeError):
            state = "unsafe"
        except (OSError, UnicodeError):
            state = "unreadable"
        counts[state] += 1
        if state != "current":
            issues.append({"source": relative, "state": state})
    return {
        "status": "warn" if issues else ("pass" if rows else "unknown"),
        "scope": "Indexed source hashes only; unindexed files are not assessed.",
        "counts": counts, "issues": issues,
    }


def doctor(vault_root):
    """Inspect existing stores only; never invoke sync or engine constructors."""
    root = Path(vault_root).resolve()
    stores = []
    for path in discover_stores(root):
        report = _inspect(path)
        report["path"] = str(path.relative_to(root / ".understory"))
        if "chunks" in report.get("table_counts", {}):
            try:
                report["freshness"] = _freshness(path, root)
            except (OSError, sqlite3.Error) as error:
                report["freshness"] = {"status": "unknown", "detail": str(error)}
            report["status"] = _status([report["status"], report["freshness"]["status"]])
        stores.append(report)
    return {
        "status": _status(store["status"] for store in stores) if stores else "unknown",
        "scope": "Existing SQLite stores; backups, artifacts, scripts and symlinks excluded. No repairs performed.",
        "stores": stores,
    }


def _sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def create_backup(vault_root):
    """Publish a private per-store snapshot; remove partial output on failure."""
    root = Path(vault_root).resolve()
    stores = discover_stores(root)
    if not stores:
        raise ValueError("No stores found; no backup created")
    machine = _machine_root(root)
    backup_root = _safe_child(machine, "backups")
    backup_root.mkdir(mode=0o700, exist_ok=True)
    backup_root.chmod(0o700)
    staging = Path(tempfile.mkdtemp(prefix=".partial-", dir=backup_root))
    try:
        manifest = {
            "schema_version": 1,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "consistency": "per-store-not-cross-store",
            "stores": [],
        }
        for source in stores:
            relative = str(source.relative_to(machine))
            source = _safe_child(machine, relative)
            destination = staging / "stores" / relative
            destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            for parent in destination.parents:
                if parent == staging:
                    break
                parent.chmod(0o700)
            descriptor = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(descriptor)
            started = time.monotonic()

            def progress(status, remaining, total):
                if time.monotonic() - started > 30:
                    raise TimeoutError("SQLite backup exceeded 30 seconds; no snapshot published")

            with _read_only(source) as origin:
                with closing(sqlite3.connect(destination)) as target:
                    origin.backup(target, pages=256, progress=progress, sleep=0.05)
                    target.execute('PRAGMA journal_mode=DELETE')
            inspection = _inspect(destination)
            if inspection["integrity"]["status"] == "fail":
                raise ValueError(f"Snapshot integrity failed for {relative}: {inspection['integrity']}")
            manifest["stores"].append({
                "source": relative, "file": str(destination.relative_to(staging)),
                "sha256": _sha256(destination), "inspection": inspection,
            })
            with destination.open("rb") as handle:
                os.fsync(handle.fileno())
        manifest_path = staging / "manifest.json"
        descriptor = os.open(manifest_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        final = backup_root / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex)
        staging.rename(final)
        descriptor = os.open(backup_root, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        return final
    except BaseException:
        shutil.rmtree(staging)
        raise


def verify_backup(snapshot_dir):
    """Restore copies into a disposable directory, never into a live vault."""
    reports = []
    try:
        supplied = Path(snapshot_dir)
        if supplied.is_symlink():
            raise ValueError("Refusing a symlinked snapshot directory")
        snapshot = supplied.resolve(strict=True)
        manifest_path = _safe_child(snapshot, "manifest.json")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("schema_version") != 1 or manifest.get("consistency") != "per-store-not-cross-store":
            raise ValueError("Unsupported snapshot manifest")
        entries = manifest.get("stores")
        if not isinstance(entries, list) or not entries:
            raise ValueError("Manifest must name at least one store")
        seen_files = set()
        seen_sources = set()
        stored_root = _safe_child(snapshot, "stores")
        actual_files = {
            str(path.relative_to(snapshot)) for path in stored_root.rglob("*")
            if path.suffix in STORE_SUFFIXES and (path.is_file() or path.is_symlink())
        }
        with tempfile.TemporaryDirectory(prefix="understory-restore-") as temporary:
            for entry in entries:
                source = entry["source"]
                relative = entry["file"]
                _safe_child(snapshot, source)
                stored = _safe_child(snapshot, relative)
                if relative != str(Path("stores") / source) or relative in seen_files or source in seen_sources:
                    raise ValueError("Duplicate or inconsistent store paths in manifest")
                seen_files.add(relative)
                seen_sources.add(source)
                if _sha256(stored) != entry["sha256"]:
                    raise ValueError(f"Snapshot checksum mismatch: {relative}")
                restored = Path(temporary) / relative
                restored.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                shutil.copyfile(stored, restored)
                restored.chmod(0o600)
                if _sha256(restored) != entry["sha256"]:
                    raise ValueError(f"Restored checksum mismatch: {relative}")
                inspection = _inspect(restored)
                expected = entry["inspection"]
                for field in ("schema", "user_version"):
                    if inspection.get(field) != expected.get(field):
                        raise ValueError(f"Restored {field} mismatch: {relative}")
                expected_counts = expected["table_counts"]
                actual_counts = inspection["table_counts"]
                if expected_counts.keys() != actual_counts.keys() or any(
                    count is not None and actual_counts[name] is not None and count != actual_counts[name]
                    for name, count in expected_counts.items()
                ):
                    raise ValueError(f"Restored table_counts mismatch: {relative}")
                reports.append({"source": source, **inspection})
        if seen_files != actual_files:
            raise ValueError("Manifest does not cover exactly the stored database files")
        return {"status": _status(report["status"] for report in reports), "restoration": "temporary-directory-only", "stores": reports}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, sqlite3.Error) as error:
        return {"status": "fail", "detail": str(error), "stores": reports}
