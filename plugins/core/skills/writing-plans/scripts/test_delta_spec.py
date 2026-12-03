#!/usr/bin/env python3
"""Unit and red-team tests for delta-spec and plan-file opt-in wiring (ADR-0041 Wave 3)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parent
DELTA_SPEC = SCRIPTS_DIR / "delta-spec"
PLAN_FILE = SCRIPTS_DIR.parents[1] / "delegate" / "scripts" / "plan-file"

import importlib.machinery
import importlib.util

_loader = importlib.machinery.SourceFileLoader("delta_spec_mod", str(DELTA_SPEC))
_spec = importlib.util.spec_from_loader("delta_spec_mod", _loader)
assert _spec is not None
delta_spec = importlib.util.module_from_spec(_spec)
_loader.exec_module(delta_spec)


CANONICAL_AUTH = """# Auth Specification

## Requirements

### Requirement: Login Flow
Users can sign in with email and password.

#### Scenario: Valid credentials
- Given a registered user
- When they submit valid credentials
- Then a session token is issued

#### Scenario: Invalid password
- Given a registered user
- When they submit a wrong password
- Then access is denied

### Requirement: Legacy Token
Old v1 tokens are accepted.

#### Scenario: V1 header
- Given an X-V1-Token header
- When calling the API
- Then the request succeeds

## Notes

Keep trailing section separated.
"""


class DeltaSpecTests(unittest.TestCase):
    def _run_delta(self, root: Path, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(DELTA_SPEC), *args, "--root", str(root)],
            capture_output=True,
            text=True,
        )

    def _setup_repo(self, root: Path, delta_md: str, slug: str = "feat-auth") -> None:
        domains = root / "docs" / "specs" / "domains"
        changes = root / "docs" / "specs" / "changes" / slug
        domains.mkdir(parents=True)
        changes.mkdir(parents=True)
        (domains / "auth.md").write_text(CANONICAL_AUTH)
        (changes / "auth.md").write_text(delta_md)

    def test_validate_and_archive_full_lifecycle(self) -> None:
        delta_md = """## RENAMED Requirements
- FROM: ### Requirement: Legacy Token
- TO: ### Requirement: V1 Token

## REMOVED Requirements
### Requirement: V1 Token
- Reason: Deprecated in favor of JWT.

## MODIFIED Requirements
### Requirement: Login Flow
Users sign in with email, password, and optional MFA.

#### Scenario: Valid credentials
- Given a registered user
- When they submit valid credentials
- Then a JWT is issued

#### Scenario: Invalid password
- Given a registered user
- When they submit a wrong password
- Then access is denied and logged

## ADDED Requirements
### Requirement: Logout
Users can revoke their active session.

#### Scenario: Explicit logout
- Given an active session
- When the user logs out
- Then the token is revoked
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._setup_repo(root, delta_md)
            v = self._run_delta(root, "validate", "feat-auth")
            self.assertEqual(v.returncode, 0, v.stderr)

            a = self._run_delta(root, "archive", "feat-auth", "--date", "2026-12-03")
            self.assertEqual(a.returncode, 0, a.stderr)

            canonical = (root / "docs" / "specs" / "domains" / "auth.md").read_text()
            self.assertNotIn("### Requirement: Legacy Token", canonical)
            self.assertNotIn("### Requirement: V1 Token", canonical)
            self.assertIn("optional MFA", canonical)
            self.assertIn("### Requirement: Logout", canonical)
            self.assertIn("\n\n## Notes\n", canonical)
            self.assertFalse((root / "docs" / "specs" / "changes" / "feat-auth").exists())
            self.assertTrue((root / "docs" / "specs" / "archive" / "2026-12-03-feat-auth" / "auth.md").is_file())

    def test_redteam_silent_scenario_drop_fails_closed(self) -> None:
        delta_md = """## MODIFIED Requirements
### Requirement: Login Flow
#### Scenario: Valid credentials
- Given a registered user
- When they submit valid credentials
- Then a JWT is issued
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._setup_repo(root, delta_md)
            v = self._run_delta(root, "validate", "feat-auth")
            self.assertNotEqual(v.returncode, 0)
            self.assertIn("drops canonical scenario(s) ['Invalid password']", v.stderr)

            delta_ok = delta_md + "\n- Removed scenario: Invalid password: merged into rate limiter\n"
            (root / "docs" / "specs" / "changes" / "feat-auth" / "auth.md").write_text(delta_ok)
            v2 = self._run_delta(root, "validate", "feat-auth")
            self.assertEqual(v2.returncode, 0, v2.stderr)

    def test_redteam_cross_section_duplicates_and_dangling_rename_fail(self) -> None:
        delta_md = """## RENAMED Requirements
- FROM: ### Requirement: Legacy Token

## REMOVED Requirements
### Requirement: Login Flow
- Reason: replaced

## MODIFIED Requirements
### Requirement: Login Flow
#### Scenario: Valid credentials
- Given x

## ADDED Requirements
### Requirement: Logout
#### Scenario: S1
- Given a

### Requirement: Logout
#### Scenario: S2
- Given b
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._setup_repo(root, delta_md)
            v = self._run_delta(root, "validate", "feat-auth")
            self.assertNotEqual(v.returncode, 0)
            self.assertIn("missing matching TO:", v.stderr)
            self.assertIn("cannot appear in both REMOVED and MODIFIED", v.stderr)
            self.assertIn("duplicate ADDED requirement 'Logout'", v.stderr)

    def test_redteam_archive_date_traversal_and_atomic_rollback(self) -> None:
        delta_md = """## ADDED Requirements
### Requirement: Logout
#### Scenario: Explicit logout
- Given an active session
- When logging out
- Then token is revoked
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._setup_repo(root, delta_md)
            bad = self._run_delta(root, "archive", "feat-auth", "--date", "../../evil")
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("invalid --date", bad.stderr)

            # Simulate shutil.move failure to verify canonical domain spec rollback
            with mock.patch.object(delta_spec.shutil, "move", side_effect=OSError("disk full")):
                _, _, errs = delta_spec.archive_change(root, "feat-auth", archive_date="2026-12-03")
            self.assertTrue(errs)
            self.assertIn("rolled back", errs[0])
            self.assertEqual((root / "docs" / "specs" / "domains" / "auth.md").read_text(), CANONICAL_AUTH)
            self.assertTrue((root / "docs" / "specs" / "changes" / "feat-auth").is_dir())

    def test_plan_file_auto_validates_and_archives_with_date_prefixed_plan(self) -> None:
        delta_md = """## ADDED Requirements
### Requirement: Logout
#### Scenario: Explicit logout
- Given an active session
- When logging out
- Then token is revoked
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._setup_repo(root, delta_md, slug="feat-auth")
            plan_obj = {
                "goal": "Add logout",
                "budget": {"spawns": 1},
                "roles": [{
                    "name": "impl", "agent": "implementer", "model": "inherit",
                    "write_scope": ["src/"], "deliverable": "logout",
                }],
            }
            plan_md = (
                "# Logout Plan\n\n### Task 1: Logout\n- **Write scope**: `[\"src/auth.py\"]`\n"
                "- **Done**: `true`\n\n"
                f"```json plan\n{json.dumps(plan_obj)}\n```\n"
            )
            plan_path = root / "2026-12-03-feat-auth.md"
            plan_path.write_text(plan_md)
            env = os.environ.copy()
            env["FIELD_KIT_STATE"] = str(root / ".state")

            r1 = subprocess.run(
                [sys.executable, str(PLAN_FILE), str(plan_path)],
                cwd=str(root), env=env, capture_output=True, text=True,
            )
            self.assertEqual(r1.returncode, 0, r1.stderr)

            r2 = subprocess.run(
                [sys.executable, str(PLAN_FILE), str(plan_path), "--close"],
                cwd=str(root), env=env, capture_output=True, text=True,
            )
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertIn("### Requirement: Logout", (root / "docs" / "specs" / "domains" / "auth.md").read_text())
            self.assertFalse((root / "docs" / "specs" / "changes" / "feat-auth").exists())


if __name__ == "__main__":
    unittest.main()
