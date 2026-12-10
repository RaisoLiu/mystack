import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / ".claude-plugin" / "session_start.py"


class SessionStart(unittest.TestCase):
    def test_lists_every_skill_with_its_description(self):
        done = subprocess.run([sys.executable, str(HOOK)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        lines = done.stdout.splitlines()
        names = sorted(path.parent.name for path in ROOT.glob("skills/*/SKILL.md"))
        self.assertTrue(lines[0].startswith("mystack is installed."))
        self.assertEqual([line.split(": ", 1)[0] for line in lines[1:]], [f"- mystack:{name}" for name in names])
        for line in lines[1:]:
            description = line.split(": ", 1)[1]
            self.assertGreater(len(description), 20)
            self.assertFalse(description.startswith(("\"", "'")))


class Fixtures(unittest.TestCase):
    def test_every_eval_fixture_builds_a_committed_workspace(self):
        fixtures = sorted(ROOT.glob("evals/*/fixture.sh"))
        self.assertTrue(fixtures)
        for fixture in fixtures:
            with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as workspace:
                env = {"PATH": os.environ["PATH"], "HOME": home, "TERM": "dumb"}
                done = subprocess.run(["bash", str(fixture)], cwd=workspace, env=env, capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, f"{fixture}: {done.stderr}")
                log = subprocess.run(["git", "log", "--oneline"], cwd=workspace, capture_output=True, text=True)
                self.assertEqual(len(log.stdout.splitlines()), 1, fixture)
                status = subprocess.run(["git", "status", "--porcelain"], cwd=workspace, capture_output=True, text=True)
                self.assertEqual(status.stdout, "", fixture)


if __name__ == "__main__":
    unittest.main()
