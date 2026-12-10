"""Tests for scripts/trim_log.py and for the Makefile targets that use it."""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import trim_log

ROOT = Path(__file__).resolve().parents[1]


def long_log() -> list[str]:
    """2000 lines of progress noise with two failures, like a long test run."""
    lines = [f"test_case_{n:04d} ... ok" for n in range(2000)]
    lines[500] = "FAIL: test_case_0500 (tests.Parser)"
    lines[501] = "AssertionError: 3 != 4"
    lines[1500] = "src/app.py:12:5: F401 `os` imported but unused"
    lines[-2] = "Ran 2000 tests in 41.2s"
    lines[-1] = "FAILED (failures=2)"
    return lines


def run(lines: list[str], *args: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "test.log"
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = trim_log.main([str(log), *args])
        assert code == 0
        return out.getvalue()


class TrimTests(unittest.TestCase):
    def test_long_log_is_cut_to_errors_context_and_tail(self) -> None:
        output = run(long_log(), "--status", "1")
        shown = output.splitlines()
        self.assertLess(len(shown), 50, "a 2000 line log must shrink to a few dozen lines")
        for expected in (
            "FAIL: test_case_0500 (tests.Parser)",
            "AssertionError: 3 != 4",
            "src/app.py:12:5: F401 `os` imported but unused",
            "FAILED (failures=2)",
            "Ran 2000 tests in 41.2s",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, shown)
        self.assertIn("test_case_0499 ... ok", shown, "context before an error line")
        self.assertIn("test_case_0503 ... ok", shown, "context after an error line")
        self.assertNotIn("test_case_0100 ... ok", shown, "noise far from any error is dropped")
        self.assertIn("...", shown, "gaps are marked")
        self.assertIn("failed with exit status 1", shown[-1])
        self.assertIn("test.log", shown[-1], "the footer names the full log")

    def test_success_prints_one_line(self) -> None:
        output = run(long_log(), "--status", "0")
        self.assertEqual(len(output.splitlines()), 1)
        self.assertIn("test: ok", output)
        self.assertIn("test.log", output)

    def test_missing_status_counts_as_failure(self) -> None:
        self.assertIn("failed with exit status 1", run(long_log()))

    def test_full_prints_the_log_unchanged(self) -> None:
        lines = long_log()
        self.assertEqual(run(lines, "--status", "1", "--full"), "\n".join(lines) + "\n")

    def test_overlapping_context_is_merged_without_gap_markers(self) -> None:
        lines = [f"line {n}" for n in range(40)]
        lines[10] = "error: first"
        lines[12] = "error: second"
        shown = run(lines, "--tail", "1").splitlines()
        merged = ["line 8", "line 9", "error: first", "line 11", "error: second", "line 13", "line 14"]
        self.assertEqual(shown[:7], merged, "one block, no gap marker between the two errors")
        self.assertEqual(shown[7], "...", "the gap to the tail is marked")

    def test_the_cap_keeps_the_first_errors_and_says_what_was_left_out(self) -> None:
        lines = [f"error: problem {n}" for n in range(300)]
        output = run(lines, "--context", "0", "--tail", "5", "--max-lines", "20")
        self.assertIn("error: problem 0", output)
        self.assertIn("error: problem 299", output, "the tail is always kept")
        self.assertRegex(output, r"\[\d+ more matching lines left out\]")
        self.assertLessEqual(len(output.splitlines()), 20 + 3, "the cap, plus the gap marker, the note and the footer")

    def test_a_clean_failing_log_still_shows_its_tail(self) -> None:
        lines = [f"step {n}" for n in range(100)]
        shown = run(lines, "--tail", "3").splitlines()
        self.assertEqual(shown[:3], ["step 97", "step 98", "step 99"])

    def test_an_unreadable_log_is_reported(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = trim_log.main(["/nonexistent/test.log"])
        self.assertEqual(code, 2)
        self.assertIn("cannot read", err.getvalue())


class DocumentationTests(unittest.TestCase):
    def test_agents_md_names_the_log_directory_the_makefile_writes_to(self) -> None:
        makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
        self.assertIn("LOGS       := $(TOOLS)/logs", makefile)
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(".tools/logs/<target>.log", agents)
        self.assertIn("TRIM_LOGS=0", agents)


@unittest.skipUnless(shutil.which("make"), "make is not installed")
class MakefileTests(unittest.TestCase):
    """Run the real Makefile with a failing and a passing STACK_TEST, in a copy so .tools/ of the checkout stays clean."""

    def make(self, stack_test: str, *extra: str) -> subprocess.CompletedProcess[str]:
        env = {k: v for k, v in os.environ.items() if k not in {"CI", "TRIM_LOGS", "MAKEFLAGS", "MAKELEVEL"}}
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shutil.copy(ROOT / "Makefile", work / "Makefile")
            (work / "scripts").mkdir()
            shutil.copy(ROOT / "scripts" / "trim_log.py", work / "scripts" / "trim_log.py")
            # Skip `setup`: the stamp exists, so make has nothing to install.
            (work / ".tools").mkdir()
            (work / ".tools" / ".stamp").touch()
            for name in ("requirements.txt", "install.sh"):
                (work / "tools").mkdir(exist_ok=True)
                (work / "tools" / name).write_text("", encoding="utf-8")
            os.utime(work / ".tools" / ".stamp", (4_000_000_000, 4_000_000_000))
            result = subprocess.run(
                ["make", "test", f"STACK_TEST={stack_test}", *extra],
                cwd=work,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            result.stdout += "\n[log] " + (
                (work / ".tools" / "logs" / "test.log").read_text(encoding="utf-8")
                if (work / ".tools" / "logs" / "test.log").exists()
                else "MISSING"
            )
            return result

    def test_failure_prints_the_trimmed_log_and_keeps_a_failing_exit_status(self) -> None:
        command = "seq 1 300 | sed 's/^/noise /'; echo 'error: boom'; exit 3"  # no `$`: make would expand it
        result = self.make(command)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("error: boom", result.stdout)
        self.assertIn("failed with exit status 3", result.stdout)
        self.assertNotIn("noise 100\n", result.stdout.split("[log]")[0], "trimmed output must not hold the noise")
        self.assertIn("noise 100\n", result.stdout.split("[log]")[1], "the full log keeps everything")

    def test_success_is_quiet_and_exits_zero(self) -> None:
        result = self.make("echo all good")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("test: ok", result.stdout)
        self.assertNotIn("all good", result.stdout.split("[log]")[0])

    def test_trim_logs_off_prints_everything(self) -> None:
        result = self.make("echo all good; echo 'error: boom'; exit 1", "TRIM_LOGS=0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("all good", result.stdout.split("[log]")[0])

    def test_a_failing_command_in_the_middle_stops_the_recipe(self) -> None:
        result = self.make("false; echo reached")
        self.assertNotEqual(result.returncode, 0, "set -e semantics of the original recipe must survive")
        self.assertNotIn("reached", result.stdout.split("[log]")[0])


if __name__ == "__main__":
    unittest.main()
