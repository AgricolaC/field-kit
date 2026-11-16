"""core:delegate's plan-file and board scripts."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).parents[2] / "skills" / "delegate" / "scripts"

PLAN_DOC = """# Parser rewrite

```json plan
{"goal": "rewrite the parser", "budget": {"spawns": 4}, "roles": [
  {"name": "impl", "agent": "implementer", "model": "hydrogen", "effort": "high",
   "write_scope": ["src/parser/"], "skills": ["craft:tdd"], "deliverable": "diff and Done output"},
  {"name": "rev", "agent": "reviewer", "model": "fable", "max": 2, "write_scope": [], "deliverable": "findings"}]}
```
"""


class DelegateScriptsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.state = self.dir / "state"
        self.env = {**os.environ, "FIELD_KIT_STATE": str(self.state)}
        self.repo = self.dir / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        (self.repo / "docs").mkdir()
        self.plan = self.repo / "docs" / "parser-rewrite.md"

    def run_script(self, *args):
        return subprocess.run([str(SCRIPTS / args[0]), *args[1:]], cwd=self.repo, env=self.env,
                              capture_output=True, text=True)

    def test_plan_file_writes_the_gate_plan_with_the_slug_as_id(self):
        self.plan.write_text(PLAN_DOC)
        result = self.run_script("plan-file", str(self.plan))
        self.assertEqual(result.returncode, 0, result.stderr)
        written = json.loads((self.state / "plans" / "parser-rewrite.json").read_text())
        self.assertEqual(written["id"], "parser-rewrite")
        self.assertIn("[plan:parser-rewrite/impl]", result.stdout)

    def test_plan_file_rejects_what_the_gate_would_reject(self):
        self.plan.write_text(PLAN_DOC.replace('"write_scope": [], ', '"write_scope": ["src/"], '))
        result = self.run_script("plan-file", str(self.plan))
        self.assertEqual(result.returncode, 1)
        self.assertIn("both write", result.stderr)
        self.assertFalse((self.state / "plans" / "parser-rewrite.json").exists())

    def test_plan_file_needs_a_plan_block(self):
        self.plan.write_text("# No block here\n")
        self.assertEqual(self.run_script("plan-file", str(self.plan)).returncode, 1)

    def test_close_marks_the_plan_done(self):
        self.plan.write_text(PLAN_DOC)
        self.run_script("plan-file", str(self.plan))
        self.assertEqual(self.run_script("plan-file", str(self.plan), "--close").returncode, 0)
        written = json.loads((self.state / "plans" / "parser-rewrite.json").read_text())
        self.assertEqual(written["status"], "done")

    def test_board_appends_lines_in_the_plan_workspace(self):
        self.plan.write_text(PLAN_DOC)
        self.run_script("board", str(self.plan), "impl", "parser", "tests", "green")
        self.run_script("board", str(self.plan), "rev", "two findings")
        board = (self.repo / ".sdd" / "parser-rewrite" / "board.md").read_text().splitlines()
        self.assertEqual(len(board), 2)
        self.assertTrue(board[0].endswith("[impl] parser tests green"))
        self.assertIn("[rev] two findings", board[1])


    def test_board_is_shared_across_worktrees(self):
        self.plan.write_text(PLAN_DOC)
        git = lambda *a: subprocess.run(["git", *a], cwd=self.repo, check=True, capture_output=True)
        git("-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "base")
        git("worktree", "add", "-q", str(self.dir / "wt"), "-b", "task")
        wt_plan = self.dir / "wt" / "docs" / "parser-rewrite.md"
        wt_plan.parent.mkdir(parents=True, exist_ok=True)
        wt_plan.write_text(PLAN_DOC)
        subprocess.run([str(SCRIPTS / "board"), str(wt_plan), "impl", "from worktree"], cwd=self.dir / "wt",
                       env=self.env, check=True, capture_output=True)
        self.run_script("board", str(self.plan), "rev", "from main")
        board = (self.repo / ".sdd" / "parser-rewrite" / "board.md").read_text()
        self.assertIn("from worktree", board)
        self.assertIn("from main", board)

if __name__ == "__main__":
    unittest.main()
