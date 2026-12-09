"""Tests for scripts/adopt.py. They use temporary directories and a real `git` for the safety checks."""

from __future__ import annotations

import contextlib
import io
import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

import adopt

REAL_TEMPLATE = Path(__file__).resolve().parents[1]


def write(path: Path, text: str, mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if mode is not None:
        path.chmod(mode)


def quiet_main(argv: list[str]) -> int:
    """Run adopt.main without printing to the test output."""
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return adopt.main(argv)


def git(directory: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(directory), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        check=True,
        capture_output=True,
    )


class FakeTemplate:
    """A tiny template with the same shape as the real one."""

    def __init__(self, root: Path) -> None:
        self.root = root
        manifest = {
            "groups": {
                "rules": {"paths": ["AGENTS.md", "CLAUDE.md", ".github/instructions"]},
                "owners": {"paths": [".github/CODEOWNERS", "scripts/tool.sh"]},
            }
        }
        write(root / "scripts" / "adopt-manifest.json", json.dumps(manifest))
        write(root / ".template-meta.json", json.dumps({"template": {"repo": "acme/tpl", "version": "1.0.0"}}))
        write(root / "AGENTS.md", "# template rules\n")
        write(root / "CLAUDE.md", "@AGENTS.md\n")
        write(root / ".github" / "instructions" / "a.instructions.md", "a\n")
        write(root / ".github" / "instructions" / "b.instructions.md", "b\n")
        write(root / ".github" / "CODEOWNERS", "/.github/  @acme\n")
        write(root / "scripts" / "tool.sh", "#!/bin/sh\n", mode=0o755)


class AdoptTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.template = FakeTemplate(self.tmp / "template").root
        self.target = self.tmp / "project"
        self.target.mkdir()
        git(self.target, "init", "-q", "-b", "main")
        write(self.target / "README.md", "existing project\n")
        git(self.target, "add", "-A")
        git(self.target, "commit", "-q", "-m", "base")

    def main(self, *extra: str) -> int:
        return quiet_main(["--template", str(self.template), "--target", str(self.target), *extra])

    def statuses(self, *extra: str) -> dict[str, str]:
        args = adopt.build_parser().parse_args(["--template", str(self.template), "--target", str(self.target), *extra])
        items, _ = adopt.execute(args)
        return {item.path: item.status for item in items}


class PlanTests(AdoptTestCase):
    def test_everything_is_new_in_an_empty_project(self) -> None:
        result = self.statuses()
        self.assertEqual(set(result.values()), {"add"})
        self.assertIn(".github/instructions/a.instructions.md", result)
        self.assertEqual(len(result), 6)

    def test_dry_run_writes_nothing(self) -> None:
        self.assertEqual(self.main(), adopt.EXIT_OK)
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_identical_and_differing_files_are_classified(self) -> None:
        write(self.target / "AGENTS.md", "# template rules\n")
        write(self.target / "CLAUDE.md", "my own claude rules\n")
        result = self.statuses()
        self.assertEqual(result["AGENTS.md"], "same")
        self.assertEqual(result["CLAUDE.md"], "conflict")

    def test_group_selection(self) -> None:
        self.assertEqual(set(self.statuses("--groups", "owners")), {".github/CODEOWNERS", "scripts/tool.sh"})
        with self.assertRaises(adopt.AdoptError):
            self.statuses("--groups", "nope")


class ApplyTests(AdoptTestCase):
    def test_apply_creates_missing_files_and_keeps_existing_ones(self) -> None:
        write(self.target / "CLAUDE.md", "my own claude rules\n")
        self.assertEqual(self.main("--apply", "--allow-dirty"), adopt.EXIT_OK)
        self.assertEqual((self.target / "CLAUDE.md").read_text(encoding="utf-8"), "my own claude rules\n")
        self.assertEqual((self.target / "AGENTS.md").read_text(encoding="utf-8"), "# template rules\n")
        self.assertTrue((self.target / ".github" / "instructions" / "b.instructions.md").is_file())

    def test_second_run_is_a_no_op(self) -> None:
        self.assertEqual(self.main("--apply"), adopt.EXIT_OK)
        git(self.target, "add", "-A")
        git(self.target, "commit", "-q", "-m", "adopt")
        self.assertEqual(set(self.statuses().values()), {"same"})

    def test_executable_bit_is_kept(self) -> None:
        self.main("--apply")
        mode = (self.target / "scripts" / "tool.sh").stat().st_mode
        self.assertTrue(mode & stat.S_IXUSR)
        self.assertFalse((self.target / "AGENTS.md").stat().st_mode & stat.S_IXUSR)

    def test_owner_replaces_the_template_owner_in_codeowners_only(self) -> None:
        self.main("--apply", "--owner", "@someone")
        self.assertEqual((self.target / ".github" / "CODEOWNERS").read_text(encoding="utf-8"), "/.github/  @someone\n")

    def test_invalid_owner_is_rejected(self) -> None:
        self.assertEqual(self.main("--owner", "someone; rm -rf /"), adopt.EXIT_INVALID)

    def test_dirty_tree_is_refused(self) -> None:
        write(self.target / "wip.txt", "uncommitted\n")
        self.assertEqual(self.main("--apply"), adopt.EXIT_REFUSED)
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_non_git_target_is_refused(self) -> None:
        plain = self.tmp / "plain"
        plain.mkdir()
        code = quiet_main(["--template", str(self.template), "--target", str(plain), "--apply"])
        self.assertEqual(code, adopt.EXIT_REFUSED)
        self.assertFalse((plain / "AGENTS.md").exists())

    def test_target_inside_or_equal_to_the_template_is_rejected(self) -> None:
        self.assertEqual(
            quiet_main(["--template", str(self.template), "--target", str(self.template)]), adopt.EXIT_INVALID
        )
        inside = self.template / "sub"
        inside.mkdir()
        self.assertEqual(quiet_main(["--template", str(self.template), "--target", str(inside)]), adopt.EXIT_INVALID)


class SafetyTests(AdoptTestCase):
    def test_never_writes_through_a_symlink(self) -> None:
        outside = self.tmp / "outside"
        outside.mkdir()
        (self.target / ".github").symlink_to(outside, target_is_directory=True)
        git(self.target, "add", "-A")
        git(self.target, "commit", "-q", "-m", "link")
        result = self.statuses()
        self.assertEqual(result[".github/instructions/a.instructions.md"], "conflict")
        self.main("--apply")
        self.assertEqual(list(outside.iterdir()), [])

    def test_a_file_where_a_directory_is_needed_is_a_conflict(self) -> None:
        write(self.target / ".github", "i am a file\n")
        self.assertEqual(self.statuses()[".github/CODEOWNERS"], "conflict")

    def test_existing_file_is_not_overwritten_even_if_it_appears_after_planning(self) -> None:
        args = adopt.build_parser().parse_args(["--template", str(self.template), "--target", str(self.target)])
        items, _ = adopt.execute(args)
        write(self.target / "AGENTS.md", "created meanwhile\n")
        with self.assertRaises(FileExistsError):
            adopt.apply(self.template, self.target.resolve(), items, None)
        self.assertEqual((self.target / "AGENTS.md").read_text(encoding="utf-8"), "created meanwhile\n")

    def test_unsafe_manifest_paths_are_rejected(self) -> None:
        for bad in ("../outside", "/etc/passwd"):
            manifest = self.template / "scripts" / "adopt-manifest.json"
            manifest.write_text(json.dumps({"groups": {"g": {"paths": [bad]}}}), encoding="utf-8")
            with self.subTest(path=bad), self.assertRaises(adopt.AdoptError):
                adopt.load_manifest(manifest)


class RealTemplateTests(unittest.TestCase):
    """The shipped manifest must work against the shipped template."""

    def test_adopting_into_an_empty_repository_adds_everything_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            git(target, "init", "-q", "-b", "main")
            git(target, "commit", "-q", "--allow-empty", "-m", "base")
            self.assertEqual(
                quiet_main(["--target", str(target), "--apply", "--owner", "@someone", "--json"]), adopt.EXIT_OK
            )
            self.assertTrue((target / "AGENTS.md").is_file())
            self.assertNotIn("@migl06", (target / ".github" / "CODEOWNERS").read_text(encoding="utf-8"))
            self.assertTrue(os.access(target / "scripts" / "apply-github-settings.sh", os.X_OK))
            self.assertFalse((target / ".template-meta.json").exists(), "provenance and tooling stay in the template")
            self.assertFalse((target / "CHANGELOG.md").exists(), "the template's release history is not the project's")
            git(target, "add", "-A")
            git(target, "commit", "-q", "-m", "adopt")
            args = adopt.build_parser().parse_args(["--target", str(target), "--owner", "@someone"])
            items, _ = adopt.execute(args)
            self.assertEqual({i.status for i in items}, {"same"})


if __name__ == "__main__":
    unittest.main()
