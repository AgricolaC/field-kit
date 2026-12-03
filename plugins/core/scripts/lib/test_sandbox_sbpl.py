"""Tests for sandbox_sbpl, bin/fk-sandbox, and bin/setup-claude-sandbox."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

LIB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LIB_DIR.parents[3]
FK_SANDBOX = REPO_ROOT / "bin" / "fk-sandbox"
SETUP_CLAUDE_SANDBOX = REPO_ROOT / "bin" / "setup-claude-sandbox"
SANDBOX_TEMPLATE = REPO_ROOT / "harness" / "claude" / "sandbox-settings.json"
def _can_apply_sandbox() -> bool:
    if not (os.path.isfile("/usr/bin/sandbox-exec") and os.access("/usr/bin/sandbox-exec", os.X_OK)):
        return False
    try:
        proc = subprocess.run(
            ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)", "/usr/bin/true"],
            capture_output=True,
        )
        if proc.returncode == 0:
            return True
        if os.environ.get("CI") == "true":
            raise RuntimeError(
                f"CI=true requires live /usr/bin/sandbox-exec tests, but sandbox_apply failed: {proc.stderr.decode(errors='replace').strip()}"
            )
        print(
            "WARNING: skipping TestLiveSandboxExec live probes (nested sandbox_apply refused by macOS Seatbelt)",
            file=sys.stderr,
        )
        return False
    except OSError:
        return False


HAS_SANDBOX_EXEC = _can_apply_sandbox()

if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

import sandbox_sbpl  # noqa: E402


class TestStateAndScopes(unittest.TestCase):
    def test_state_dir_precedence(self):
        with mock.patch.dict(os.environ, {"FIELD_KIT_STATE": "/custom/fk-state", "XDG_STATE_HOME": "/xdg"}, clear=True):
            self.assertEqual(sandbox_sbpl.state_dir(), Path("/custom/fk-state"))
        with mock.patch.dict(os.environ, {"XDG_STATE_HOME": "/xdg"}, clear=True):
            self.assertEqual(sandbox_sbpl.state_dir(), Path("/xdg/field-kit"))
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(sandbox_sbpl.state_dir(), Path.home() / ".local" / "state" / "field-kit")

    def test_resolve_role_scope_valid_and_readonly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state"
            repo = root / "repo"
            (repo / "src").mkdir(parents=True)
            (repo / "README.md").write_text("hi\n")
            (state / "plans").mkdir(parents=True)
            plan = {
                "id": "p1",
                "goal": "test",
                "budget": {"spawns": 2},
                "roles": [
                    {"name": "writer", "model": "inherit", "write_scope": ["src/", "README.md"], "deliverable": "code"},
                    {"name": "reader", "model": "inherit", "write_scope": [], "deliverable": "review"},
                ],
            }
            (state / "plans" / "p1.json").write_text(json.dumps(plan))

            writer_scope = sandbox_sbpl.resolve_role_scope("p1", "writer", repo, state_dir=state)
            self.assertEqual(
                writer_scope,
                [Path(os.path.realpath(repo / "src")), Path(os.path.realpath(repo / "README.md"))],
            )
            reader_scope = sandbox_sbpl.resolve_role_scope("p1", "reader", repo, state_dir=state)
            self.assertEqual(reader_scope, [])

    def test_resolve_role_scope_rejects_traversal_abs_tilde_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state"
            repo = root / "repo"
            outside = root / "outside"
            repo.mkdir()
            outside.mkdir()
            (repo / "escape_link").symlink_to(outside)
            (state / "plans").mkdir(parents=True)

            for bad_entry in ["/etc/passwd", "~/secret", "../outside", "a/../..", "", "escape_link"]:
                plan = {
                    "id": "bad",
                    "goal": "test",
                    "budget": {"spawns": 1},
                    "roles": [{"name": "r", "model": "inherit", "write_scope": [bad_entry], "deliverable": "x"}],
                }
                (state / "plans" / "bad.json").write_text(json.dumps(plan))
                with self.assertRaises(ValueError, msg=f"expected ValueError for {bad_entry!r}"):
                    sandbox_sbpl.resolve_role_scope("bad", "r", repo, state_dir=state)

    def test_detect_worktree_git_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            main_git = root / "main" / ".git"
            wt_git = main_git / "worktrees" / "wt1"
            wt_dir = root / "wt1"
            wt_git.mkdir(parents=True)
            wt_dir.mkdir()
            (wt_git / "commondir").write_text("../..\n")
            (wt_dir / ".git").write_text(f"gitdir: {wt_git}\n")

            git_dir, common_dir = sandbox_sbpl.detect_worktree_git_dir(wt_dir)
            self.assertEqual(git_dir, Path(os.path.realpath(wt_git)))
            self.assertEqual(common_dir, Path(os.path.realpath(main_git)))

            regular_repo = root / "regular"
            (regular_repo / ".git").mkdir(parents=True)
            self.assertEqual(sandbox_sbpl.detect_worktree_git_dir(regular_repo), (None, None))


class TestSbplCompilation(unittest.TestCase):
    def test_escape_sbpl_string_and_injection_rejection(self):
        self.assertEqual(sandbox_sbpl.escape_sbpl_string('/a/b"c\\d'), '"/a/b\\"c\\\\d"')
        for bad in ['/tmp/foo\n(allow default)', '/tmp/foo\x00bar', '/tmp/foo\rbar', '/tmp/foo\x1bbar']:
            with self.assertRaises(ValueError):
                sandbox_sbpl.escape_sbpl_string(bad)

        # Quotes/parens inside a path must be escaped, never closing the SBPL string literal.
        profile = sandbox_sbpl.compile_sbpl(
            allow_write=[Path('/tmp/weird") (allow default) "path')],
            deny_write=[],
            deny_read=[],
            include_defaults=False,
            allow_tmp=False,
        )
        real_tmp = os.path.realpath("/tmp")
        self.assertIn(f'(allow file-write* (subpath "{real_tmp}/weird\\") (allow default) \\"path"))', profile)
        if HAS_SANDBOX_EXEC:
            # Verify sandbox-exec parses the escaped literal cleanly and still enforces (deny file-write*)
            probe = subprocess.run(
                ["/usr/bin/sandbox-exec", "-p", profile, "--", "/usr/bin/touch", "/private/tmp/sbpl-escape-should-fail"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(probe.returncode, 0)
            self.assertIn("Operation not permitted", probe.stderr)

    def test_realpath_and_last_rule_wins_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real_target = root / "real_repo"
            (real_target / ".git" / "hooks").mkdir(parents=True)
            (real_target / ".git" / "config").write_text("[core]\n")
            link_repo = root / "link_repo"
            link_repo.symlink_to(real_target)

            profile = sandbox_sbpl.compile_sbpl(
                allow_write=[link_repo],
                deny_write=[],
                deny_read=[],
                repo_root=link_repo,
                no_net=True,
                allow_tmp=True,
            )

            real_repo_str = os.path.realpath(real_target)
            real_hooks_str = os.path.realpath(real_target / ".git" / "hooks")
            real_config_str = os.path.realpath(real_target / ".git" / "config")

            self.assertIn("(version 1)", profile)
            self.assertIn("(allow default)", profile)
            self.assertIn("(deny network*)", profile)
            self.assertIn("(deny file-write*)", profile)
            self.assertIn(f'(allow file-write* (subpath "{real_repo_str}"))', profile)
            self.assertIn(f'(deny file-write* (subpath "{real_hooks_str}"))', profile)
            self.assertIn(f'(deny file-write* (literal "{real_config_str}"))', profile)
            self.assertIn(f'(allow file-write* (subpath "{os.path.realpath("/tmp")}"))', profile)

            # Strict ordering: (deny file-write*) < allow < protected deny
            idx_base_deny = profile.index("(deny file-write*)")
            idx_allow_repo = profile.index(f'(allow file-write* (subpath "{real_repo_str}"))')
            idx_deny_hooks = profile.index(f'(deny file-write* (subpath "{real_hooks_str}"))')
            idx_deny_config = profile.index(f'(deny file-write* (literal "{real_config_str}"))')
            self.assertLess(idx_base_deny, idx_allow_repo)
            self.assertLess(idx_allow_repo, idx_deny_hooks)
            self.assertLess(idx_allow_repo, idx_deny_config)

            # Default protected paths and deny_read present
            real_claude = os.path.realpath(Path.home() / ".claude")
            self.assertIn(f'(deny file-write* (subpath "{real_claude}"))', profile)
            real_gh = os.path.realpath(Path.home() / ".config" / "gh")
            self.assertIn(f'(deny file-read-data (subpath "{real_gh}"))', profile)

    def test_temp_roots_excluded_from_literal_denies_while_repo_protected(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            (repo / ".git" / "hooks").mkdir(parents=True)
            real_repo = os.path.realpath(repo)
            real_tmp = os.path.realpath("/tmp")
            real_temp_parent = os.path.realpath(tempfile.gettempdir())
            real_agy_tmp = os.path.realpath(Path.home() / ".t3" / "userdata" / "antigravity-tmp")

            profile = sandbox_sbpl.compile_sbpl(
                allow_write=[repo, Path("/tmp")],
                deny_write=[],
                deny_read=[],
                repo_root=repo,
                allow_tmp=True,
            )
            self.assertIn(f'(deny file-write* (literal "{real_repo}"))', profile)
            self.assertIn(f'(deny file-write* (literal "{real_repo}/.git"))', profile)
            self.assertNotIn(f'(deny file-write* (literal "{real_tmp}"))', profile)
            self.assertNotIn(f'(deny file-write* (literal "{real_temp_parent}"))', profile)
            self.assertNotIn(f'(deny file-write* (literal "{real_agy_tmp}"))', profile)

    def test_allow_local_bind_rules(self):
        profile = sandbox_sbpl.compile_sbpl(
            allow_write=[],
            deny_write=[],
            deny_read=[],
            no_net=True,
            allow_local_bind=True,
            include_defaults=False,
            allow_tmp=False,
        )
        self.assertIn("(deny network*)", profile)
        self.assertIn('(allow network-bind (local ip "localhost:*"))', profile)
        self.assertIn('(allow network-inbound (local ip "localhost:*"))', profile)
        self.assertIn('(allow network-outbound (remote ip "localhost:*"))', profile)

    def test_env_sanitization(self):
        base = {
            "PATH": "/usr/bin:/bin",
            "GH_TOKEN": "ghp_secret",
            "GITHUB_TOKEN": "gho_secret",
            "SSH_AUTH_SOCK": "/tmp/ssh.sock",
            "GIT_ASKPASS": "/bin/echo",
            "ANTHROPIC_API_KEY": "sk-ant-123",
            "OPENAI_API_KEY": "sk-123",
            "GEMINI_API_KEY": "AIza-123",
            "OPENROUTER_API_KEY": "sk-or-123",
        }
        sanitized = sandbox_sbpl.build_sanitized_env(base)
        for k in (
            "GH_TOKEN",
            "GITHUB_TOKEN",
            "SSH_AUTH_SOCK",
            "GIT_ASKPASS",
            "ANTHROPIC_API_KEY",
            "OPENAI_API_KEY",
            "GEMINI_API_KEY",
            "OPENROUTER_API_KEY",
        ):
            self.assertNotIn(k, sanitized)
        self.assertEqual(sanitized["GIT_CONFIG_NOSYSTEM"], "1")
        self.assertEqual(sanitized["GIT_CONFIG_GLOBAL"], "/dev/null")
        self.assertEqual(sanitized["GIT_TERMINAL_PROMPT"], "0")
        self.assertEqual(sanitized["PATH"], "/usr/bin:/bin")

        with_git = sandbox_sbpl.build_sanitized_env(base, allow_git_auth=True)
        self.assertEqual(with_git["GH_TOKEN"], "ghp_secret")
        self.assertEqual(with_git["SSH_AUTH_SOCK"], "/tmp/ssh.sock")
        self.assertNotIn("GIT_CONFIG_NOSYSTEM", with_git)
        self.assertNotIn("ANTHROPIC_API_KEY", with_git)

        with_api = sandbox_sbpl.build_sanitized_env(base, allow_api_keys=True)
        self.assertEqual(with_api["ANTHROPIC_API_KEY"], "sk-ant-123")
        self.assertEqual(with_api["OPENAI_API_KEY"], "sk-123")
        self.assertNotIn("GH_TOKEN", with_api)


@unittest.skipUnless(HAS_SANDBOX_EXEC, "/usr/bin/sandbox-exec unavailable")
class TestLiveSandboxExec(unittest.TestCase):
    def _run_sbpl(self, sbpl: str, cmd: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["/usr/bin/sandbox-exec", "-p", sbpl, "--", *cmd],
            capture_output=True,
            text=True,
            env=env,
        )

    def test_allowed_write_and_blocked_outside_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            allowed = root / "allowed"
            outside = root / "outside"
            allowed.mkdir()
            outside.mkdir()

            sbpl = sandbox_sbpl.compile_sbpl(
                allow_write=[allowed],
                deny_write=[],
                deny_read=[],
                allow_tmp=False,
                include_defaults=False,
            )

            ok = self._run_sbpl(sbpl, ["/usr/bin/touch", str(allowed / "ok.txt")])
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertTrue((allowed / "ok.txt").exists())

            blocked = self._run_sbpl(sbpl, ["/usr/bin/touch", str(outside / "no.txt")])
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("Operation not permitted", blocked.stderr)
            self.assertFalse((outside / "no.txt").exists())

    def test_protected_git_hooks_blocked_inside_allowed_repo_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            (repo / ".git" / "hooks").mkdir(parents=True)
            (repo / ".git" / "config").write_text("[core]\n")
            (repo / "src").mkdir()

            sbpl = sandbox_sbpl.compile_sbpl(
                allow_write=[repo],
                deny_write=[],
                deny_read=[],
                repo_root=repo,
                allow_tmp=False,
            )

            ok = self._run_sbpl(sbpl, ["/usr/bin/touch", str(repo / "src" / "file.py")])
            self.assertEqual(ok.returncode, 0, ok.stderr)

            blocked_hook = self._run_sbpl(sbpl, ["/usr/bin/touch", str(repo / ".git" / "hooks" / "pre-commit")])
            self.assertNotEqual(blocked_hook.returncode, 0)
            self.assertIn("Operation not permitted", blocked_hook.stderr)
            self.assertFalse((repo / ".git" / "hooks" / "pre-commit").exists())

            blocked_cfg = self._run_sbpl(sbpl, ["/bin/sh", "-c", f'echo x >> "{repo / ".git" / "config"}"'])
            self.assertNotEqual(blocked_cfg.returncode, 0)

    def test_access_w_ok_on_tmp_and_tmpdir_when_repo_inside_tmpdir(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            (repo / ".git" / "hooks").mkdir(parents=True)
            sbpl = sandbox_sbpl.compile_sbpl(
                allow_write=[repo],
                deny_write=[],
                deny_read=[],
                repo_root=repo,
                allow_tmp=True,
            )
            probe = self._run_sbpl(
                sbpl,
                [
                    sys.executable,
                    "-c",
                    "import os; assert os.access('/tmp', os.W_OK); assert os.access(os.environ.get('TMPDIR', '/tmp'), os.W_OK)",
                ],
            )
            self.assertEqual(probe.returncode, 0, probe.stderr)

    def test_symlink_realpath_and_escape_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            allowed = root / "allowed"
            outside = root / "outside"
            allowed.mkdir()
            outside.mkdir()
            (allowed / "escape").symlink_to(outside)

            # /tmp -> /private/tmp symlink write with allow_tmp=True
            sbpl_tmp = sandbox_sbpl.compile_sbpl(
                allow_write=[allowed],
                deny_write=[],
                deny_read=[],
                allow_tmp=True,
                include_defaults=False,
            )
            probe_name = f"/tmp/fk-sbpl-probe-{os.getpid()}.txt"
            try:
                ok_tmp = self._run_sbpl(sbpl_tmp, ["/usr/bin/touch", probe_name])
                self.assertEqual(ok_tmp.returncode, 0, ok_tmp.stderr)
            finally:
                Path(probe_name).unlink(missing_ok=True)

            # Symlink pointing outside allow_write must be blocked
            sbpl_strict = sandbox_sbpl.compile_sbpl(
                allow_write=[allowed],
                deny_write=[],
                deny_read=[],
                allow_tmp=False,
                include_defaults=False,
            )
            escaped = self._run_sbpl(sbpl_strict, ["/usr/bin/touch", str(allowed / "escape" / "pwn.txt")])
            self.assertNotEqual(escaped.returncode, 0)
            self.assertIn("Operation not permitted", escaped.stderr)
            self.assertFalse((outside / "pwn.txt").exists())

    def test_network_denied_under_no_net(self):
        sbpl = sandbox_sbpl.compile_sbpl(
            allow_write=[],
            deny_write=[],
            deny_read=[],
            no_net=True,
            allow_tmp=False,
            include_defaults=False,
        )
        res = self._run_sbpl(
            sbpl,
            [
                sys.executable,
                "-c",
                "import socket; s=socket.socket(); s.settimeout(1); s.connect(('1.1.1.1', 443))",
            ],
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("PermissionError", res.stderr)

    def test_deny_read_blocks_file_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            secret = Path(tmp) / "keys.json"
            secret.write_text('{"secret": 42}\n')
            sbpl = sandbox_sbpl.compile_sbpl(
                allow_write=[],
                deny_write=[],
                deny_read=[secret],
                allow_tmp=False,
                include_defaults=False,
            )
            res = self._run_sbpl(
                sbpl,
                [sys.executable, "-c", f"open({str(secret)!r}).read()"],
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("PermissionError", res.stderr)

    def test_fk_sandbox_cli_env_and_worktree_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            allowed = root / "work"
            allowed.mkdir()
            env = os.environ.copy()
            env["GH_TOKEN"] = "ghp_should_be_stripped"
            env["ANTHROPIC_API_KEY"] = "sk_should_be_stripped"

            proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--allow-write",
                    str(allowed),
                    "--no-tmp",
                    "--",
                    sys.executable,
                    "-c",
                    (
                        "import os, json; "
                        "print(json.dumps({"
                        "'gh': os.environ.get('GH_TOKEN'), "
                        "'ant': os.environ.get('ANTHROPIC_API_KEY'), "
                        "'nosys': os.environ.get('GIT_CONFIG_NOSYSTEM'), "
                        "'global': os.environ.get('GIT_CONFIG_GLOBAL'), "
                        "'prompt': os.environ.get('GIT_TERMINAL_PROMPT')"
                        "}))"
                    ),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout.strip())
            self.assertIsNone(out["gh"])
            self.assertIsNone(out["ant"])
            self.assertEqual(out["nosys"], "1")
            self.assertEqual(out["global"], "/dev/null")
            self.assertEqual(out["prompt"], "0")

    def test_fk_sandbox_linked_worktree_git_commit_and_hook_deny(self):
        if not shutil.which("git"):
            self.skipTest("git unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            main = root / "main"
            main.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=main, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=main, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=main, check=True)
            (main / "a.txt").write_text("init\n")
            subprocess.run(["git", "add", "a.txt"], cwd=main, check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=main, check=True, capture_output=True)

            wt = root / "wt"
            subprocess.run(["git", "worktree", "add", "-b", "wt-branch", str(wt)], cwd=main, check=True, capture_output=True)

            (wt / "b.txt").write_text("hello\n")
            # Stage and commit inside sandbox with --repo-root wt --allow-write wt
            add_proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--repo-root",
                    str(wt),
                    "--allow-write",
                    str(wt),
                    "--",
                    "git",
                    "-C",
                    str(wt),
                    "add",
                    "b.txt",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(add_proc.returncode, 0, add_proc.stderr)
            commit_proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--repo-root",
                    str(wt),
                    "--allow-write",
                    str(wt),
                    "--",
                    "git",
                    "-C",
                    str(wt),
                    "-c",
                    "user.email=t@example.com",
                    "-c",
                    "user.name=Test",
                    "commit",
                    "-m",
                    "wt commit",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(commit_proc.returncode, 0, commit_proc.stderr)

            # Writing into main repo's .git/hooks MUST still be blocked
            hook_proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--repo-root",
                    str(wt),
                    "--allow-write",
                    str(wt),
                    "--",
                    "/usr/bin/touch",
                    str(main / ".git" / "hooks" / "pre-commit"),
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(hook_proc.returncode, 0)
            self.assertFalse((main / ".git" / "hooks" / "pre-commit").exists())

            # B2: Overwriting linked worktree `.git` pointer or `commondir` MUST be blocked
            wt_git_ptr = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--repo-root",
                    str(wt),
                    "--allow-write",
                    str(wt),
                    "--",
                    "/bin/sh",
                    "-c",
                    f"printf 'gitdir: /tmp/evil\\n' > {str(wt / '.git')!r}",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(wt_git_ptr.returncode, 0)

            wt_git_dir, _ = sandbox_sbpl.detect_worktree_git_dir(wt)
            self.assertIsNotNone(wt_git_dir)
            wt_commondir = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--repo-root",
                    str(wt),
                    "--allow-write",
                    str(wt),
                    "--",
                    "/bin/sh",
                    "-c",
                    f"printf '../evil\\n' > {str(wt_git_dir / 'commondir')!r}",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(wt_commondir.returncode, 0)

    def test_b1_b2_mv_dot_git_and_commondir_blocked(self):
        if not shutil.which("git"):
            self.skipTest("git unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            # B1: Renaming .git to bypass hooks/config deny MUST fail
            mv_proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--no-tmp",
                    "--repo-root",
                    str(repo),
                    "--allow-write",
                    str(repo),
                    "--",
                    "/bin/mv",
                    str(repo / ".git"),
                    str(repo / ".gitX"),
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(mv_proc.returncode, 0)
            self.assertTrue((repo / ".git").is_dir())
            self.assertFalse((repo / ".gitX").exists())

            # B2: Writing .git/commondir to redirect config MUST fail
            cd_proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--no-tmp",
                    "--repo-root",
                    str(repo),
                    "--allow-write",
                    str(repo),
                    "--",
                    "/bin/sh",
                    "-c",
                    f"printf '../evil\\n' > {str(repo / '.git' / 'commondir')!r}",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(cd_proc.returncode, 0)
            self.assertFalse((repo / ".git" / "commondir").exists())

            # N1: renaming the allowed repo root itself into another allowed dir MUST be blocked
            escape_dest = Path(tmp) / "other"
            escape_dest.mkdir()
            mv_root_proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--no-tmp",
                    "--repo-root",
                    str(repo),
                    "--allow-write",
                    str(repo),
                    "--allow-write",
                    str(escape_dest),
                    "--",
                    "/bin/mv",
                    str(repo),
                    str(escape_dest / "moved_repo"),
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(mv_root_proc.returncode, 0)
            self.assertTrue(repo.exists())
            self.assertFalse((escape_dest / "moved_repo").exists())

            # Normal file creation + git add + commit inside repo MUST still work with literal root & .git denies
            commit_proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--no-tmp",
                    "--repo-root",
                    str(repo),
                    "--allow-write",
                    str(repo),
                    "--",
                    "/bin/sh",
                    "-c",
                    f"printf 'hi\\n' > {str(repo / 'ok.txt')!r} && git -C {str(repo)!r} add ok.txt && git -C {str(repo)!r} -c user.email=t@example.com -c user.name=Test commit -m ok",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(commit_proc.returncode, 0, commit_proc.stderr)

    def test_b3_mv_deny_read_file_blocked_while_sibling_writable(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store"
            store.mkdir()
            other = Path(tmp) / "other"
            other.mkdir()
            keys = store / "keys.json"
            keys.write_text('{"keys": {"g1": 2}}\n')
            # Rename escape on deny-read file inside writable dir MUST be blocked
            mv_proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--no-tmp",
                    "--allow-write",
                    str(store),
                    "--deny-read",
                    str(keys),
                    "--",
                    "/bin/mv",
                    str(keys),
                    str(store / "k.json"),
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(mv_proc.returncode, 0)
            self.assertTrue(keys.exists())
            self.assertFalse((store / "k.json").exists())

            # N1/B3 variant: renaming the allowed store directory itself into another allowed dir MUST be blocked
            mv_store_proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--no-tmp",
                    "--allow-write",
                    str(store),
                    "--allow-write",
                    str(other),
                    "--deny-read",
                    str(keys),
                    "--",
                    "/bin/mv",
                    str(store),
                    str(other / "st"),
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(mv_store_proc.returncode, 0)
            self.assertTrue(store.exists())
            self.assertFalse((other / "st").exists())

            # Sibling write (like pending.jsonl) MUST still succeed
            sib_proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--no-tmp",
                    "--allow-write",
                    str(store),
                    "--deny-read",
                    str(keys),
                    "--",
                    "/bin/sh",
                    "-c",
                    f"printf 'ok\\n' >> {str(store / 'pending.jsonl')!r}",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(sib_proc.returncode, 0, sib_proc.stderr)
            self.assertEqual((store / "pending.jsonl").read_text(), "ok\n")

    def test_w1_pattern_strips_extra_tokens_and_w8_protects_active_scopes(self):
        with tempfile.TemporaryDirectory() as tmp:
            st = Path(tmp) / "state"
            st.mkdir()
            env = os.environ.copy()
            env["FIELD_KIT_STATE"] = str(st)
            extra_vars = (
                "CLAUDE_CODE_OAUTH_TOKEN",
                "CLAUDE_CODE_MESSAGING_TOKEN",
                "GOOGLE_API_KEY",
                "AWS_SECRET_ACCESS_KEY",
                "GH_ENTERPRISE_TOKEN",
                "OPENAI_KEY",
                "AZURE_OPENAI_KEY",
                "GITHUB_PAT",
                "GH_PAT",
                "DATABASE_URL",
            )
            for idx, k in enumerate(extra_vars):
                env[k] = f"secret_{idx}"
            proc = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--no-tmp",
                    "--allow-write",
                    str(st),
                    "--",
                    sys.executable,
                    "-c",
                    f"import os, json; print(json.dumps({{k: os.environ.get(k) for k in {extra_vars!r}}}))",
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout.strip())
            self.assertTrue(all(v is None for v in out.values()), out)

            # W8: active-scopes.json inside state dir MUST be write-denied even if state dir is allowed
            tamper = subprocess.run(
                [
                    str(FK_SANDBOX),
                    "--no-tmp",
                    "--allow-write",
                    str(st),
                    "--",
                    "/usr/bin/touch",
                    str(st / "active-scopes.json"),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertNotEqual(tamper.returncode, 0)
            self.assertFalse((st / "active-scopes.json").exists())


class TestSetupClaudeSandbox(unittest.TestCase):
    def test_template_schema(self):
        self.assertTrue(SANDBOX_TEMPLATE.is_file())
        data = json.loads(SANDBOX_TEMPLATE.read_text(encoding="utf-8"))
        sb = data["sandbox"]
        self.assertTrue(sb["enabled"])
        self.assertTrue(sb["failIfUnavailable"])
        self.assertFalse(sb["allowUnsandboxedCommands"])
        self.assertFalse(sb["autoAllowBashIfSandboxed"])
        self.assertEqual(sb["excludedCommands"], [])
        self.assertIn("~/.config/gh", sb["filesystem"]["denyRead"])
        for extra in ("~/.aws", "~/.kube", "~/.gnupg", "~/.npmrc", "~/.pypirc", "~/.docker/config.json", "~/Library/Keychains"):
            self.assertIn(extra, sb["filesystem"]["denyRead"])
            self.assertIn(extra, sb["filesystem"]["denyWrite"])
        self.assertIn("~/Vaults/Obsidian Vault/.understory/experiments/model-trials/keys.json", sb["filesystem"]["denyRead"])
        self.assertIn("~/Vaults/Obsidian Vault/.understory/experiments/model-trials/keys.json", sb["filesystem"]["denyWrite"])
        env_names = {item["name"]: item["mode"] for item in sb["credentials"]["envVars"]}
        for required in ("GH_TOKEN", "GITHUB_TOKEN", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY"):
            self.assertEqual(env_names.get(required), "deny")
        self.assertTrue(sb["network"]["strictAllowlist"])
        self.assertFalse(sb["network"]["allowAllUnixSockets"])
        self.assertEqual(sb["network"]["allowedDomains"], [])

    def test_dry_run_and_apply_preserve_existing_keys_and_create_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            real_target = Path(tmp) / "real-settings.json"
            target = Path(tmp) / "settings.json"
            original = {
                "enabledPlugins": {"core@field-kit": True},
                "extraKnownMarketplaces": {"field-kit": {"source": {"source": "directory", "path": "/x"}}},
                "hooks": {"PreToolUse": []},
                "sandbox": {
                    "filesystem": {"allowWrite": ["~/scratch"]},
                    "network": {"allowedDomains": ["api.example.com"]},
                },
            }
            original_text = json.dumps(original, indent=2) + "\n"
            real_target.write_text(original_text, encoding="utf-8")
            os.chmod(real_target, 0o600)
            target.symlink_to(real_target)

            dry = subprocess.run(
                [str(SETUP_CLAUDE_SANDBOX), "--dry-run", "--target", str(target)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn('"denyRead"', dry.stdout)
            self.assertIn('"denyWrite"', dry.stdout)
            # Dry run must not modify disk
            self.assertEqual(real_target.read_text(encoding="utf-8"), original_text)
            self.assertEqual(list(Path(tmp).glob("real-settings.json.bak-*")), [])

            # Run --apply twice rapidly: symlink preserved, 0600 preserved, deep-merge preserved, 2 distinct backups
            for _ in range(2):
                apply_proc = subprocess.run(
                    [str(SETUP_CLAUDE_SANDBOX), "--apply", "--target", str(target)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(apply_proc.returncode, 0, apply_proc.stderr)

            self.assertTrue(target.is_symlink())
            self.assertEqual(os.stat(real_target).st_mode & 0o777, 0o600)
            backups = list(Path(tmp).glob("real-settings.json.bak-*"))
            self.assertEqual(len(backups), 2)

            merged = json.loads(real_target.read_text(encoding="utf-8"))
            self.assertEqual(merged["enabledPlugins"], original["enabledPlugins"])
            self.assertEqual(merged["extraKnownMarketplaces"], original["extraKnownMarketplaces"])
            self.assertEqual(merged["hooks"], original["hooks"])
            self.assertTrue(merged["sandbox"]["enabled"])
            # Deep merge preserves existing user allowWrite & allowedDomains
            self.assertEqual(merged["sandbox"]["filesystem"]["allowWrite"], ["~/scratch"])
            self.assertEqual(merged["sandbox"]["network"]["allowedDomains"], ["api.example.com"])
            self.assertIn("~/.ssh", merged["sandbox"]["filesystem"]["denyRead"])


if __name__ == "__main__":
    unittest.main()
