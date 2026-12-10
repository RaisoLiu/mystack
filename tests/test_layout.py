import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

LAYOUT = Path(__file__).resolve().parent.parent / "skills" / "experiment-branch" / "scripts" / "layout.py"
README = """# Title

## Abstract

Background. Problem. Method. \\<To be finish\\>

## Results

![one](exp-a/one.png)

**Figure 1.** First.

---

**Figure 2.** \\<To be finish\\>

## Appendix

[APPENDIX.md](APPENDIX.md)
"""


def run(cwd, *args):
    return subprocess.run([sys.executable, str(LAYOUT), *args], cwd=cwd, capture_output=True, text=True)


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def png(path):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00")) + chunk(b"IEND", b""))


class Repository(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.email", "tester@example.com")
        git(self.root, "config", "user.name", "Tester")
        (self.root / "notes.txt").write_text("start\n")
        self.commit("start")

    def tearDown(self):
        self.temporary.cleanup()

    def commit(self, message):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", message)

    def experiment(self, name="exp-a"):
        self.assertEqual(run(self.root, "new", name).returncode, 0)
        return self.root / name, self.root / (name + ".md")


class New(Repository):
    def test_creates_branch_folder_and_report(self):
        done = run(self.root, "new", "exp-a")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(git(self.root, "branch", "--show-current").strip(), "exp-a")
        self.assertTrue((self.root / "exp-a").is_dir())
        self.assertEqual((self.root / "exp-a.md").read_text().splitlines()[0], "# exp-a")
        self.assertIn("## Question", (self.root / "exp-a.md").read_text())

    def test_branches_from_the_default_branch(self):
        folder, _ = self.experiment("exp-a")
        (folder / "run.py").write_text("print(1)\n")
        self.commit("exp-a: run")
        self.assertEqual(run(self.root, "new", "exp-b").returncode, 0)
        self.assertFalse((self.root / "exp-a").exists())

    def test_from_builds_on_another_experiment(self):
        folder, _ = self.experiment("exp-a")
        (folder / "run.py").write_text("print(1)\n")
        self.commit("exp-a: run")
        self.assertEqual(run(self.root, "new", "exp-b", "--from", "exp-a").returncode, 0)
        self.assertTrue((self.root / "exp-a" / "run.py").is_file())

    def test_refuses_a_name_with_a_slash(self):
        self.assertNotEqual(run(self.root, "new", "exp/a").returncode, 0)

    def test_refuses_a_name_in_use(self):
        self.experiment("exp-a")
        self.assertIn("already exists", run(self.root, "new", "exp-a").stderr)
        self.assertIn("already exists", run(self.root, "new", "notes.txt").stderr + run(self.root, "new", "notes").stderr)

    def test_refuses_uncommitted_changes_unless_told(self):
        (self.root / "notes.txt").write_text("changed\n")
        self.assertIn("uncommitted", run(self.root, "new", "exp-a").stderr)
        self.assertEqual(run(self.root, "new", "exp-a", "--carry-changes").returncode, 0)


class Check(Repository):
    def test_passes_when_every_image_is_shown(self):
        folder, report = self.experiment()
        png(folder / "one.png")
        png(folder / "two words.png")
        report.write_text("# exp-a\n\n![one](exp-a/one.png)\n\n![two](exp-a/two%20words.png)\n")
        done = run(self.root, "check")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("2 images", done.stdout)

    def test_fails_on_an_image_that_is_not_shown(self):
        folder, _ = self.experiment()
        png(folder / "one.png")
        done = run(self.root, "check")
        self.assertEqual(done.returncode, 1)
        self.assertIn("exp-a/one.png is not shown", done.stdout)

    def test_a_link_does_not_show_an_image(self):
        folder, report = self.experiment()
        png(folder / "one.png")
        report.write_text("# exp-a\n\n[one](exp-a/one.png)\n")
        self.assertIn("is not shown", run(self.root, "check").stdout)

    def test_ignores_images_that_git_ignores(self):
        folder, _ = self.experiment()
        (folder / "frames").mkdir()
        png(folder / "frames" / "f1.png")
        (folder / ".gitignore").write_text("frames/\n")
        self.assertEqual(run(self.root, "check").returncode, 0)

    def test_fails_on_a_broken_link_outside_code(self):
        _, report = self.experiment()
        report.write_text("# exp-a\n\n```\n![in code](nowhere.png)\n```\n\n`![inline](nowhere.png)`\n")
        self.assertEqual(run(self.root, "check").returncode, 0)
        report.write_text("# exp-a\n\n[script](exp-a/missing.py)\n")
        self.assertIn("exp-a/missing.py, which does not exist", run(self.root, "check").stdout)

    def test_fails_on_a_large_gif(self):
        folder, report = self.experiment()
        (folder / "clip.gif").write_bytes(b"GIF89a" + b"\0" * (5 * 1024 * 1024 + 1))
        report.write_text("# exp-a\n\n![clip](exp-a/clip.gif)\n")
        self.assertIn("a GIF is at most 5 MB", run(self.root, "check").stdout)

    def test_fails_on_comments_and_docstrings(self):
        folder, _ = self.experiment()
        (folder / "run.py").write_text('#!/usr/bin/env python3\n"""module"""\n\n\ndef main():\n    """function"""\n    return 1  # note\n')
        output = run(self.root, "check").stdout
        self.assertIn("exp-a/run.py:2 has a docstring", output)
        self.assertIn("exp-a/run.py:6 has a docstring", output)
        self.assertIn("exp-a/run.py:7 has a comment", output)
        self.assertNotIn("run.py:1 ", output)

    def test_names_what_is_missing(self):
        self.assertIn("has no experiment", run(self.root, "check").stderr)
        self.assertIn("ghost.md is missing", run(self.root, "check", "ghost").stdout)


class Readme(Repository):
    def setUp(self):
        super().setUp()
        (self.root / "exp-a").mkdir()
        png(self.root / "exp-a" / "one.png")
        (self.root / "exp-a.md").write_text("# exp-a\n\n![one](exp-a/one.png)\n")
        (self.root / "APPENDIX.md").write_text("# Appendix\n\n- [exp-a](exp-a.md): what it asks\n")
        (self.root / "README.md").write_text(README)

    def problems(self, old=None, new=None):
        if old is not None:
            text = (self.root / "README.md").read_text()
            self.assertIn(old, text)
            (self.root / "README.md").write_text(text.replace(old, new))
        return run(self.root, "readme")

    def test_passes_on_the_four_parts(self):
        done = self.problems()
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("2 figures", done.stdout)

    def test_fails_when_parts_are_out_of_order(self):
        self.assertIn("four parts", self.problems("## Appendix", "## Notes").stdout)

    def test_fails_on_a_long_abstract(self):
        self.assertIn("the limit is 150", self.problems("Background.", "word " * 151).stdout)

    def test_fails_on_figure_numbers_out_of_sequence(self):
        self.assertIn("numbered Figure 3", self.problems("**Figure 2.**", "**Figure 3.**").stdout)

    def test_fails_without_a_rule_between_figures(self):
        self.assertIn("has 2 captions", self.problems("---\n", "").stdout)

    def test_fails_on_a_figure_without_an_image(self):
        self.assertIn("Figure 1 has no image", self.problems("![one](exp-a/one.png)", "").stdout)

    def test_fails_on_an_svg_mention(self):
        self.assertIn("SVG", self.problems("First.", "First. See one.svg.").stdout)

    def test_fails_when_the_appendix_part_is_more_than_the_link(self):
        self.assertIn("only a link", self.problems("[APPENDIX.md](APPENDIX.md)", "[APPENDIX.md](APPENDIX.md)\n\nMore text.").stdout)

    def test_fails_when_an_experiment_is_not_listed(self):
        (self.root / "APPENDIX.md").write_text("# Appendix\n")
        self.assertIn("exp-a.md is not listed in APPENDIX.md", self.problems().stdout)


if __name__ == "__main__":
    unittest.main()
