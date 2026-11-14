"""Recovery contracts exercised against temporary SQLite databases."""

import hashlib
import importlib
import importlib.util
import json
import sqlite3
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock


class TestUnderstoryMaintenance(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(
            importlib.util.find_spec("understory_maintenance"),
            "Understory recovery and read-only diagnostics are not implemented",
        )
        self.maintenance = importlib.import_module("understory_maintenance")
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.machine = self.root / ".understory"
        self.machine.mkdir()

    def database(self, relative="srs.sqlite", statements=None):
        path = self.machine / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as connection, connection:
            connection.executescript(statements or "CREATE TABLE events (value TEXT); INSERT INTO events VALUES ('retained');")
        return path

    def test_discovers_nested_unknown_stores_but_not_artifacts_or_symlinks(self):
        first = self.database()
        second = self.database("primer/sessions.sqlite")
        self.database("backups/old/stores/copy.sqlite")
        self.database("artifacts/copy.sqlite")
        (self.machine / "alias.sqlite").symlink_to(first)
        (self.machine / "outside").symlink_to(self.root, target_is_directory=True)
        self.assertEqual(self.maintenance.discover_stores(self.root), [second, first])

    def test_missing_understory_does_not_create_it(self):
        self.machine.rmdir()
        report = self.maintenance.doctor(self.root)
        self.assertEqual(report["status"], "unknown")
        self.assertFalse(self.machine.exists())

    def test_doctor_preserves_bytes_and_schema_on_repeated_reads(self):
        path = self.database()
        before = path.read_bytes()
        for attempt in range(2):
            report = self.maintenance.doctor(self.root)
            self.assertEqual(report["stores"][0]["integrity"]["status"], "pass")
            self.assertEqual(report["stores"][0]["classification"], "unclassified-preserve")
            self.assertEqual(report["stores"][0]["user_version"], 0)
        self.assertEqual(path.read_bytes(), before)

    def test_corruption_is_reported_without_repair(self):
        path = self.machine / "broken.sqlite"
        path.write_bytes(b"not a database")
        report = self.maintenance.doctor(self.root)
        self.assertEqual(report["status"], "fail")
        self.assertEqual(path.read_bytes(), b"not a database")

    def test_doctor_reports_pending_and_dangling_committed_grades(self):
        self.database(statements="""
            CREATE TABLE srs_reviews (review_id INTEGER PRIMARY KEY);
            CREATE TABLE study_grades (status TEXT, review_id INTEGER);
            INSERT INTO study_grades VALUES ('pending', NULL), ('committed', 99);
        """)
        store = self.maintenance.doctor(self.root)["stores"][0]
        self.assertEqual(store["classification"], "history-preserve")
        self.assertEqual(store["study"]["pending_grades"], 1)
        self.assertEqual(store["study"]["dangling_committed_grades"], 1)
        self.assertEqual(store["status"], "fail")

    def test_freshness_checks_current_changed_missing_and_unsafe_sources(self):
        note = self.root / "note.md"
        note.write_text("current\n", encoding="utf-8")
        self.database("vectors.sqlite", "CREATE TABLE chunks (doc_path TEXT, content_hash TEXT);")
        with closing(sqlite3.connect(self.machine / "vectors.sqlite")) as connection, connection:
            connection.executemany("INSERT INTO chunks VALUES (?, ?)", [
                ("note.md", hashlib.sha256(note.read_bytes()).hexdigest()),
                ("note.md", "old"), ("gone.md", "old"), ("../outside.md", "old"),
            ])
        report = self.maintenance.doctor(self.root)
        freshness = report["stores"][0]["freshness"]
        self.assertEqual(freshness["counts"], {"current": 1, "changed": 1, "missing": 1, "unreadable": 0, "unsafe": 1})
        self.assertNotIn("current\n", json.dumps(report))
        self.assertNotEqual(report["status"], "pass")

    def test_symlinked_note_is_not_read(self):
        (self.root / "note.md").symlink_to(Path(__file__))
        self.database("vectors.sqlite", "CREATE TABLE chunks (doc_path TEXT, content_hash TEXT); INSERT INTO chunks VALUES ('note.md', 'old');")
        report = self.maintenance.doctor(self.root)
        self.assertEqual(report["stores"][0]["freshness"]["counts"]["unsafe"], 1)

    def test_snapshot_captures_committed_wal_and_does_not_commit_transaction(self):
        path = self.database()
        connection = sqlite3.connect(path)
        self.addCleanup(connection.close)
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("INSERT INTO events VALUES ('wal-committed')")
        connection.commit()
        connection.execute("INSERT INTO events VALUES ('not-committed')")
        before = {suffix: Path(str(path) + suffix).read_bytes() for suffix in ("", "-wal")}
        snapshot = self.maintenance.create_backup(self.root)
        with closing(sqlite3.connect(snapshot / "stores/srs.sqlite")) as restored:
            self.assertEqual(restored.execute("SELECT value FROM events").fetchall(), [("retained",), ("wal-committed",)])
        self.assertEqual({suffix: Path(str(path) + suffix).read_bytes() for suffix in ("", "-wal")}, before)

    def test_snapshot_permissions_manifest_and_isolated_restore(self):
        path = self.database("primer/sessions.sqlite")
        original = path.read_bytes()
        snapshot = self.maintenance.create_backup(self.root)
        manifest = json.loads((snapshot / "manifest.json").read_text())
        self.assertEqual(manifest["schema_version"], 1)
        self.assertEqual(manifest["consistency"], "per-store-not-cross-store")
        self.assertEqual(manifest["stores"][0]["source"], "primer/sessions.sqlite")
        for entry in snapshot.rglob("*"):
            self.assertEqual(stat.S_IMODE(entry.stat().st_mode), 0o700 if entry.is_dir() else 0o600)
        self.assertEqual(stat.S_IMODE(snapshot.stat().st_mode), 0o700)
        report = self.maintenance.verify_backup(snapshot)
        self.assertEqual(report["status"], "pass")
        self.assertEqual(path.read_bytes(), original)

    def test_repeated_backups_do_not_overwrite_or_discover_previous_copies(self):
        self.database()
        first = self.maintenance.create_backup(self.root)
        first_manifest = (first / "manifest.json").read_bytes()
        second = self.maintenance.create_backup(self.root)
        self.assertNotEqual(first, second)
        self.assertEqual((first / "manifest.json").read_bytes(), first_manifest)
        self.assertEqual(len(self.maintenance.discover_stores(self.root)), 1)

    def test_backup_aborts_and_cleans_partial_output_on_corrupt_source(self):
        self.database()
        (self.machine / "z-broken.sqlite").write_bytes(b"broken")
        with self.assertRaises((ValueError, sqlite3.DatabaseError)):
            self.maintenance.create_backup(self.root)
        self.assertEqual(list((self.machine / "backups").iterdir()), [])

    def test_empty_vault_cannot_produce_a_successful_backup(self):
        with self.assertRaises(ValueError):
            self.maintenance.create_backup(self.root)
        self.assertFalse((self.machine / "backups").exists())

    def test_tampered_or_missing_snapshot_file_fails_verification(self):
        self.database()
        snapshot = self.maintenance.create_backup(self.root)
        stored = snapshot / "stores/srs.sqlite"
        stored.write_bytes(b"tampered")
        self.assertEqual(self.maintenance.verify_backup(snapshot)["status"], "fail")
        stored.unlink()
        self.assertEqual(self.maintenance.verify_backup(snapshot)["status"], "fail")

    def test_manifest_traversal_duplicate_and_empty_store_lists_are_rejected(self):
        self.database()
        snapshot = self.maintenance.create_backup(self.root)
        manifest_path = snapshot / "manifest.json"
        original = json.loads(manifest_path.read_text())
        for stores in ([], [original["stores"][0]] * 2, [{**original["stores"][0], "file": "../srs.sqlite"}]):
            manifest_path.write_text(json.dumps({**original, "stores": stores}))
            self.assertEqual(self.maintenance.verify_backup(snapshot)["status"], "fail")

    def test_symlinked_snapshot_file_is_rejected_even_with_matching_bytes(self):
        path = self.database()
        snapshot = self.maintenance.create_backup(self.root)
        stored = snapshot / "stores/srs.sqlite"
        stored.unlink()
        stored.symlink_to(path)
        self.assertEqual(self.maintenance.verify_backup(snapshot)["status"], "fail")

    def test_unknown_virtual_module_is_incomplete_not_healthy_or_corrupt(self):
        path = self.database(statements="CREATE TABLE vec_chunks (chunk_id TEXT);")
        with closing(sqlite3.connect(path)) as connection, connection:
            connection.execute("PRAGMA writable_schema=ON")
            connection.execute("UPDATE sqlite_master SET sql='CREATE VIRTUAL TABLE vec_chunks USING vec0(chunk_id text primary key, embedding float[384])' WHERE name='vec_chunks'")
        with mock.patch.object(self.maintenance, "_load_vector_extension", return_value="sqlite_vec unavailable"):
            store = self.maintenance.doctor(self.root)["stores"][0]
            self.assertEqual(store["integrity"]["status"], "unknown")
            self.assertEqual(store["status"], "unknown")

    def test_unknown_vector_support_stays_unknown_after_restore_drill(self):
        path = self.database(statements="CREATE TABLE vec_chunks (chunk_id TEXT);")
        with closing(sqlite3.connect(path)) as connection, connection:
            connection.execute("PRAGMA writable_schema=ON")
            connection.execute("UPDATE sqlite_master SET sql='CREATE VIRTUAL TABLE vec_chunks USING vec0(chunk_id text primary key, embedding float[384])' WHERE name='vec_chunks'")
        with mock.patch.object(self.maintenance, "_load_vector_extension", return_value="sqlite_vec unavailable"):
            snapshot = self.maintenance.create_backup(self.root)
            self.assertEqual(self.maintenance.verify_backup(snapshot)["status"], "unknown")

    def test_symlinked_backup_directory_cannot_redirect_sensitive_data(self):
        self.database()
        (self.machine / "backups").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.maintenance.create_backup(self.root)
        self.assertFalse(list(self.root.glob(".partial-*")))

    def test_backup_timeout_does_not_publish_partial_snapshot(self):
        self.database()
        with mock.patch.object(self.maintenance.time, "monotonic", side_effect=[0, 31]):
            with self.assertRaises(TimeoutError):
                self.maintenance.create_backup(self.root)
        self.assertEqual(list((self.machine / "backups").iterdir()), [])

    def test_manifest_cannot_omit_a_store_present_in_the_snapshot(self):
        self.database()
        self.database("primer/sessions.sqlite")
        snapshot = self.maintenance.create_backup(self.root)
        manifest_path = snapshot / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["stores"].pop()
        manifest_path.write_text(json.dumps(manifest))
        self.assertEqual(self.maintenance.verify_backup(snapshot)["status"], "fail")

    def test_declared_foreign_key_violation_is_reported(self):
        self.database(statements="""
            CREATE TABLE parent (id INTEGER PRIMARY KEY);
            CREATE TABLE child (parent_id INTEGER REFERENCES parent(id));
            INSERT INTO child VALUES (99);
        """)
        store = self.maintenance.doctor(self.root)["stores"][0]
        self.assertEqual(store["foreign_keys"]["status"], "fail")
        self.assertEqual(store["status"], "fail")

    def test_restoration_checks_schema_and_counts_not_only_file_hashes(self):
        self.database()
        snapshot = self.maintenance.create_backup(self.root)
        manifest_path = snapshot / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["stores"][0]["inspection"]["table_counts"]["events"] = 99
        manifest_path.write_text(json.dumps(manifest))
        report = self.maintenance.verify_backup(snapshot)
        self.assertEqual(report["status"], "fail")
        self.assertIn("table_counts mismatch", report["detail"])

    def test_cli_doctor_is_read_only_and_has_explicit_exit_codes(self):
        path = self.database()
        before = path.read_bytes()
        command = Path(self.maintenance.__file__).with_name("understory_cli.py")
        self.assertTrue(command.exists(), "Maintenance CLI is not implemented")
        result = subprocess.run([sys.executable, str(command), "doctor", "--vault", str(self.root), "--json"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "pass")
        self.assertEqual(path.read_bytes(), before)
        path.write_bytes(b"broken")
        result = subprocess.run([sys.executable, str(command), "doctor", "--vault", str(self.root), "--json"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "fail")
        path.unlink()
        result = subprocess.run([sys.executable, str(command), "doctor", "--vault", str(self.root), "--json"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertFalse(path.exists())

    def test_cli_backup_and_verify_work_end_to_end(self):
        self.database()
        command = Path(self.maintenance.__file__).with_name("understory_cli.py")
        self.assertTrue(command.exists(), "Maintenance CLI is not implemented")
        result = subprocess.run([sys.executable, str(command), "backup", "--vault", str(self.root), "--json"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["verification"], "not-yet-run")
        result = subprocess.run([sys.executable, str(command), "verify-backup", report["snapshot"], "--json"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["restoration"], "temporary-directory-only")

    def test_newly_available_vector_support_can_complete_an_incomplete_drill(self):
        path = self.database()
        with closing(sqlite3.connect(path)) as connection, connection:
            reason = self.maintenance._load_vector_extension(connection)
            if reason:
                self.skipTest(reason)
            connection.execute("CREATE VIRTUAL TABLE vec_chunks USING vec0(chunk_id text primary key, embedding float[2])")
        with mock.patch.object(self.maintenance, "_load_vector_extension", return_value="sqlite_vec unavailable"):
            snapshot = self.maintenance.create_backup(self.root)
            self.assertEqual(self.maintenance.verify_backup(snapshot)["status"], "unknown")
        self.assertEqual(self.maintenance.verify_backup(snapshot)["status"], "pass")

    def test_scan_permission_failure_is_not_silently_treated_as_empty(self):
        self.database()

        def denied_walk(path, **kwargs):
            if "onerror" in kwargs:
                kwargs["onerror"](PermissionError("scan denied"))
            return iter(())

        with mock.patch.object(self.maintenance.os, "walk", side_effect=denied_walk):
            with self.assertRaises(PermissionError):
                self.maintenance.discover_stores(self.root)


if __name__ == "__main__":
    unittest.main()
