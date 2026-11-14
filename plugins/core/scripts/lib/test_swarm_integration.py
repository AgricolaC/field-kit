import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[2] / "skills/swarm-orchestrator/scripts/integrate-task"


class SwarmIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp.name)
        self.git("init", "-q", "-b", "codex/integration")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        (self.repo / "base.txt").write_text("base\n")
        self.commit("base")
        self.base = self.git("rev-parse", "HEAD").stdout.strip()

    def tearDown(self):
        self.temp.cleanup()

    def git(self, *args, check=True):
        return subprocess.run(
            ["git", *args], cwd=self.repo, text=True, capture_output=True, check=check
        )

    def commit(self, message):
        self.git("add", "--all")
        self.git("commit", "-qm", message)

    def branch_change(self, branch, filename, content):
        self.git("switch", "-qc", branch, self.base)
        (self.repo / filename).write_text(content)
        self.commit(branch)

    def integrate(self, task_ref, *args):
        return subprocess.run(
            [str(SCRIPT), task_ref, *args], cwd=self.repo, text=True, capture_output=True
        )

    def test_merges_sibling_task_without_losing_integrated_changes(self):
        self.branch_change("codex/task-a", "a.txt", "A\n")
        self.git("switch", "codex/integration")
        result_a = self.integrate("codex/task-a", "--base", self.base)
        self.assertEqual(result_a.returncode, 0, result_a.stderr)

        self.branch_change("codex/task-b", "b.txt", "B\n")
        self.git("switch", "codex/integration")
        result_b = self.integrate("codex/task-b", "--base", self.base)
        self.assertEqual(result_b.returncode, 0, result_b.stderr)
        self.assertEqual((self.repo / "a.txt").read_text(), "A\n")
        self.assertEqual((self.repo / "b.txt").read_text(), "B\n")
        self.assertNotEqual(self.git("rev-parse", "HEAD").stdout.strip(), self.base)

    def test_fast_forwards_when_task_is_ahead(self):
        self.git("switch", "-qc", "codex/task", "HEAD")
        (self.repo / "task.txt").write_text("task\n")
        self.commit("task")
        task_head = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("switch", "codex/integration")

        result = self.integrate("codex/task", "--base", self.base)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.strip(), task_head)

    def test_conflict_is_reported_and_worktree_is_preserved(self):
        (self.repo / "shared.txt").write_text("integration\n")
        self.commit("integration edit")
        integration_head = self.git("rev-parse", "HEAD").stdout.strip()
        self.branch_change("codex/task", "shared.txt", "task\n")
        self.git("switch", "codex/integration")

        result = self.integrate("codex/task", "--base", self.base)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("conflict", (result.stdout + result.stderr).lower())
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.strip(), integration_head)
        self.assertTrue((self.repo / "shared.txt").exists())
        self.assertEqual(self.git("rev-parse", "--verify", "-q", "MERGE_HEAD", check=False).returncode, 0)
        self.assertRegex(self.git("status", "--short").stdout, r"(?:UU|AA) shared\.txt")

    def test_dirty_worktree_is_refused_without_changes(self):
        self.branch_change("codex/task", "task.txt", "task\n")
        self.git("switch", "codex/integration")
        (self.repo / "uncommitted.txt").write_text("keep\n")

        result = self.integrate("codex/task")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("clean", result.stderr.lower())
        self.assertEqual((self.repo / "uncommitted.txt").read_text(), "keep\n")

    def test_base_must_be_ancestor_of_both_branches(self):
        self.branch_change("codex/task", "task.txt", "task\n")
        self.git("switch", "codex/integration")
        self.git("switch", "--orphan", "codex/other-line")
        (self.repo / "other.txt").write_text("other\n")
        self.commit("other line")
        other_base = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("switch", "codex/integration")

        result = self.integrate("codex/task", "--base", other_base)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("base", result.stderr.lower())


if __name__ == "__main__":
    unittest.main()
