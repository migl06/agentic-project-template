"""Tests for scripts/check_decisions.py, including runs against real throwaway git repositories."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import check_decisions as cd

GIT = ["git", "-c", "user.name=test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]


class PureLogicTests(unittest.TestCase):
    def test_which_files_count_as_records(self) -> None:
        for path in ("docs/decisions/0001-use-postgres.md", "docs/decisions/0042-drop-the-queue.md"):
            with self.subTest(path=path):
                self.assertTrue(cd.is_record(path))
        for path in (
            "docs/decisions/README.md",
            "docs/decisions/0000-template.md",
            "docs/decisions/notes.md",
            "docs/decisions/1-short.md",
            "docs/decisions/sub/0001-x.md",
            "docs/0001-x.md",
        ):
            with self.subTest(path=path):
                self.assertFalse(cd.is_record(path))

    def test_changes_without_architecture_are_fine(self) -> None:
        self.assertIsNone(cd.problem([]))
        self.assertIsNone(cd.problem([("M", "src/app.py"), ("A", "docs/decisions/0001-x.md")]))

    def test_architecture_change_needs_a_record(self) -> None:
        self.assertIsNotNone(cd.problem([("M", "ARCHITECTURE.md")]))
        self.assertIsNone(cd.problem([("M", "ARCHITECTURE.md"), ("A", "docs/decisions/0001-x.md")]))
        self.assertIsNone(cd.problem([("M", "ARCHITECTURE.md"), ("M", "docs/decisions/0001-x.md")]))

    def test_template_readme_and_deleted_records_do_not_count(self) -> None:
        for other in (
            ("M", "docs/decisions/0000-template.md"),
            ("M", "docs/decisions/README.md"),
            ("D", "docs/decisions/0001-x.md"),
        ):
            with self.subTest(other=other):
                self.assertIsNotNone(cd.problem([("M", "ARCHITECTURE.md"), other]))

    def test_deleting_architecture_md_needs_a_record_too(self) -> None:
        self.assertIsNotNone(cd.problem([("D", "ARCHITECTURE.md")]))


class RepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name)
        self.git("init", "--quiet", "--initial-branch=main")

    def git(self, *args: str) -> None:
        subprocess.run([*GIT, *args], cwd=self.repo, check=True, capture_output=True, text=True)

    def write(self, relative: str, text: str) -> None:
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit_all(self, message: str) -> None:
        self.git("add", "--all")
        self.git("commit", "--quiet", "--message", message)

    def start(self, bootstrap_completed: bool) -> None:
        meta = {"bootstrap": {"completed": bootstrap_completed}}
        self.write(".template-meta.json", json.dumps(meta))
        self.write("ARCHITECTURE.md", "# Architecture\n")
        self.commit_all("base")
        self.git("checkout", "--quiet", "-b", "feature")

    def run_check(self, base: str = "main") -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cd.main(["--base", base], cwd=self.repo)
        return code, out.getvalue() + err.getvalue()

    def test_architecture_change_without_record_fails(self) -> None:
        self.start(bootstrap_completed=True)
        self.write("ARCHITECTURE.md", "# Architecture\n\nNew queue.\n")
        self.commit_all("change architecture")
        code, output = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("decision record", output)

    def test_architecture_change_with_record_passes(self) -> None:
        self.start(bootstrap_completed=True)
        self.write("ARCHITECTURE.md", "# Architecture\n\nNew queue.\n")
        self.write("docs/decisions/0001-add-queue.md", "# 1. Add a queue\n")
        self.commit_all("change architecture")
        self.assertEqual(self.run_check()[0], 0)

    def test_record_may_come_in_a_later_commit_of_the_same_branch(self) -> None:
        self.start(bootstrap_completed=True)
        self.write("ARCHITECTURE.md", "# Architecture\n\nNew queue.\n")
        self.commit_all("change architecture")
        self.write("docs/decisions/0001-add-queue.md", "# 1. Add a queue\n")
        self.commit_all("record it")
        self.assertEqual(self.run_check()[0], 0)

    def test_unrelated_change_passes(self) -> None:
        self.start(bootstrap_completed=True)
        self.write("src/app.py", "print('hi')\n")
        self.commit_all("code only")
        self.assertEqual(self.run_check()[0], 0)

    def test_skipped_while_the_base_is_not_bootstrapped(self) -> None:
        self.start(bootstrap_completed=False)
        self.write("ARCHITECTURE.md", "# Architecture\n\nFilled from the interview.\n")
        self.write(".template-meta.json", json.dumps({"bootstrap": {"completed": True}}))
        self.commit_all("bootstrap")
        code, output = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("skipped", output)

    def test_empty_base_skips(self) -> None:
        code, output = self.run_check(base="")
        self.assertEqual(code, 0)
        self.assertIn("skipped", output)

    def test_unknown_base_is_an_error_not_a_pass(self) -> None:
        self.start(bootstrap_completed=True)
        code, output = self.run_check(base="origin/missing")
        self.assertEqual(code, 2)
        self.assertIn("fetch the base branch", output)


if __name__ == "__main__":
    unittest.main()
