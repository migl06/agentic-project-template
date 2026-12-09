"""Tests for scripts/quarterly_check.py. No network: the GitHub API is replaced by a dictionary."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from typing import Any
from unittest import mock

import quarterly_check as qc

META: dict[str, Any] = {
    "last_checked": "2026-12-09",
    "check_interval_days": 90,
    "tracked_upstreams": {
        "tool": {"repo": "acme/tool", "reviewed_version": "v1.4.9"},
    },
    "tracked_standards": {
        "std": {"repo": "acme/standard", "reviewed_commit_date": "2026-09-10"},
    },
}


def fake_api(tag: object = "v1.4.9", commit_date: str = "2026-09-10T18:46:16Z") -> qc.GetJson:
    responses: dict[str, Any] = {
        "/repos/acme/tool/releases/latest": {"tag_name": tag},
        "/repos/acme/standard/commits?per_page=1": [{"commit": {"committer": {"date": commit_date}}}],
    }

    def get_json(path: str) -> Any:
        return responses[path]

    return get_json


class SignificanceTests(unittest.TestCase):
    def test_identical_is_not_significant(self) -> None:
        self.assertFalse(qc.is_significant("v1.4.9", "v1.4.9"))

    def test_patch_is_not_significant(self) -> None:
        self.assertFalse(qc.is_significant("v1.4.9", "v1.4.12"))

    def test_minor_is_significant(self) -> None:
        self.assertTrue(qc.is_significant("v1.4.9", "v1.5.0"))

    def test_major_is_significant(self) -> None:
        self.assertTrue(qc.is_significant("v1.4.9", "v2.0.0"))

    def test_unparseable_is_significant(self) -> None:
        self.assertTrue(qc.is_significant("v1.4.9", "nightly"))


class EvaluateTests(unittest.TestCase):
    def test_nothing_changed(self) -> None:
        findings = qc.evaluate(META, fake_api())
        self.assertFalse(qc.needs_update(findings, force=False))
        self.assertTrue(all(not f.changed for f in findings))

    def test_patch_release_is_listed_but_does_not_trigger(self) -> None:
        findings = qc.evaluate(META, fake_api(tag="v1.4.10"))
        self.assertTrue(findings[0].changed)
        self.assertFalse(qc.needs_update(findings, force=False))

    def test_minor_release_triggers(self) -> None:
        self.assertTrue(qc.needs_update(qc.evaluate(META, fake_api(tag="v1.5.0")), force=False))

    def test_new_standard_commit_triggers(self) -> None:
        findings = qc.evaluate(META, fake_api(commit_date="2026-12-01T00:00:00Z"))
        self.assertTrue(findings[1].significant)
        self.assertTrue(qc.needs_update(findings, force=False))

    def test_force_triggers(self) -> None:
        self.assertTrue(qc.needs_update(qc.evaluate(META, fake_api()), force=True))

    def test_hostile_tag_is_sanitized(self) -> None:
        findings = qc.evaluate(META, fake_api(tag="v9\n- [x] injected"))
        self.assertEqual(findings[0].latest, "(invalid tag)")
        self.assertTrue(findings[0].significant)

    def test_invalid_repo_name_is_rejected(self) -> None:
        bad = {**META, "tracked_upstreams": {"x": {"repo": "../etc/passwd", "reviewed_version": "v1"}}}
        with self.assertRaises(qc.CheckError):
            qc.evaluate(bad, fake_api())


class ReportTests(unittest.TestCase):
    def test_report_contains_table_and_checklist(self) -> None:
        findings = qc.evaluate(META, fake_api(tag="v1.5.0"))
        report = qc.render_report(META, findings, date(2027, 3, 10))
        self.assertIn("| [acme/tool](https://github.com/acme/tool) | v1.4.9 |", report)
        self.assertIn("**new minor/major release**", report)
        self.assertIn("91 days ago", report)
        self.assertIn("- [ ] Open a pull request", report)


class MainTests(unittest.TestCase):
    def run_main(self, tag: str, *extra: str) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "meta.json").write_text(json.dumps(META), encoding="utf-8")
            out = tmp_path / "gh_output"
            report = tmp_path / "report.md"
            env = {"GITHUB_OUTPUT": str(out)}
            with (
                mock.patch.dict(os.environ, env),
                mock.patch.object(qc, "make_getter", return_value=fake_api(tag=tag)),
            ):
                code = qc.main(
                    ["--meta", str(tmp_path / "meta.json"), "--output", str(report), "--today", "2026-12-10", *extra]
                )
            return code, out.read_text(encoding="utf-8") if out.exists() else "", report.read_text(encoding="utf-8")

    def test_writes_output_variable_false(self) -> None:
        code, github_output, report = self.run_main("v1.4.9")
        self.assertEqual(code, qc.EXIT_OK)
        self.assertEqual(github_output.strip(), "needs_update=false")
        self.assertIn("Quarterly template check, 2026-12-10", report)

    def test_writes_output_variable_true(self) -> None:
        code, github_output, _ = self.run_main("v2.0.0")
        self.assertEqual(code, qc.EXIT_OK)
        self.assertEqual(github_output.strip(), "needs_update=true")

    def test_force_flag(self) -> None:
        _, github_output, _ = self.run_main("v1.4.9", "--force")
        self.assertEqual(github_output.strip(), "needs_update=true")

    def test_missing_meta_is_an_error(self) -> None:
        code = qc.main(["--meta", "/nonexistent/meta.json"])
        self.assertEqual(code, qc.EXIT_ERROR)


if __name__ == "__main__":
    unittest.main()
