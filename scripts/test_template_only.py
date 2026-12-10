"""Tests that only make sense in the template repository itself.

The bootstrap skill deletes this file in new projects (see `template_only_paths` in `.template-meta.json`).
"""

from __future__ import annotations

import json
import re
import unittest
from datetime import date
from pathlib import Path
from typing import Any

from test_policy import ROOT, load_yaml, triggers

REQUIRED_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".github/copilot-instructions.md",
    ".github/instructions/tests.instructions.md",
    ".github/skills/project-bootstrap/SKILL.md",
    ".github/skills/project-adopt/SKILL.md",
    ".agents/skills/project-adopt/SKILL.md",
    ".claude/skills/project-adopt/SKILL.md",
    "scripts/adopt.py",
    "scripts/adopt-manifest.json",
    ".agents/skills/project-bootstrap/SKILL.md",
    ".claude/skills/project-bootstrap/SKILL.md",
    ".github/agentic-workflows/readonly-issue-triage.md",
    ".github/CODEOWNERS",
    ".github/dependabot.yml",
    ".github/pull_request_template.md",
    ".github/ISSUE_TEMPLATE/agent-task.yml",
    ".github/ISSUE_TEMPLATE/bug-report.yml",
    ".github/ISSUE_TEMPLATE/config.yml",
    ".github/workflows/ci.yml",
    ".github/workflows/codeql.yml",
    ".github/workflows/copilot-setup-steps.yml",
    ".github/workflows/quarterly-template-check.yml",
    ".template-meta.json",
    "ARCHITECTURE.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "LICENSE",
    "Makefile",
    "README.md",
    "SECURITY.md",
    "SETUP.md",
    "docs/decisions/README.md",
    "docs/decisions/0000-template.md",
    "docs/github-settings.md",
    "scripts/check_decisions.py",
    "scripts/apply-github-settings.sh",
    "scripts/ruleset-main.json",
    "scripts/ruleset-main-team.json",
)


def meta() -> dict[str, Any]:
    data = json.loads((ROOT / ".template-meta.json").read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


class TemplateStructureTests(unittest.TestCase):
    def test_required_files_exist(self) -> None:
        missing = [name for name in REQUIRED_FILES if not (ROOT / name).is_file()]
        self.assertEqual(missing, [])

    def test_template_only_paths_exist_and_include_this_file(self) -> None:
        paths = meta()["template_only_paths"]
        self.assertIn("scripts/test_template_only.py", paths)
        self.assertEqual([p for p in paths if not (ROOT / p).exists()], [])

    def test_meta_dates_are_sane(self) -> None:
        data = meta()
        self.assertLessEqual(date.fromisoformat(data["last_checked"]), date.today())
        self.assertEqual(data["check_interval_days"], 90)
        self.assertTrue(data["tracked_upstreams"])
        for key in ("spec-kit", "openspec", "bmad-method", "gh-aw"):
            self.assertIn(key, data["tracked_upstreams"])
        self.assertIn("agents-md", data["tracked_standards"])

    def test_skill_mentions_the_required_upstreams(self) -> None:
        text = (ROOT / ".agents/skills/project-bootstrap/SKILL.md").read_text(encoding="utf-8")
        for needle in (
            "template_age.py",
            "90 days",
            "specify init",
            "openspec init",
            "bmad-method install",
            "github.com/github/spec-kit",
            "github.com/Fission-AI/OpenSpec",
            "github.com/bmad-code-org/BMAD-METHOD",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)

    def test_setup_md_points_to_the_skill(self) -> None:
        text = (ROOT / "SETUP.md").read_text(encoding="utf-8")
        self.assertIn(".agents/skills/project-bootstrap/SKILL.md", text)
        self.assertIn(".github/skills/project-bootstrap/SKILL.md", text)


class CriticalPathTests(unittest.TestCase):
    POLICY_TESTS = ("scripts/test_policy.py", "scripts/test_adopt.py", "scripts/test_template_only.py")

    def test_the_policy_tests_are_critical_paths_with_an_owner(self) -> None:
        codeowners = (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
        contributing = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for path in self.POLICY_TESTS:
            with self.subTest(path=path):
                self.assertRegex(codeowners, rf"(?m)^/{re.escape(path)}\s+@\S+")
                self.assertIn(f"- `{path}`", contributing)


class QuarterlyWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.workflow = load_yaml(ROOT / ".github" / "workflows" / "quarterly-template-check.yml")
        self.text = (ROOT / ".github" / "workflows" / "quarterly-template-check.yml").read_text(encoding="utf-8")

    def test_runs_every_three_months_and_on_demand(self) -> None:
        on = triggers(self.workflow)
        self.assertIn("workflow_dispatch", on)
        crons = [entry["cron"] for entry in on["schedule"]]
        self.assertEqual(len(crons), 1)
        minute, hour, day, month, weekday = crons[0].split()
        self.assertEqual((day, month, weekday), ("1", "1,4,7,10", "*"))
        self.assertTrue(minute.isdigit() and hour.isdigit())

    def test_runs_only_in_the_template_repository(self) -> None:
        repo = meta()["template"]["repo"]
        self.assertIn(f"github.repository == '{repo}'", self.text)

    def test_privileges_are_split_between_check_and_issue_creation(self) -> None:
        self.assertEqual(self.workflow["permissions"], {})
        check, issue = self.workflow["jobs"]["check"], self.workflow["jobs"]["open-issue"]
        self.assertEqual(check["permissions"], {"contents": "read"})
        self.assertEqual(issue["permissions"], {"issues": "write"})
        self.assertEqual(issue["needs"], "check")
        self.assertFalse(
            any("actions/checkout" in step.get("uses", "") for step in issue["steps"]),
            "the job with write access must not check out or run repository code",
        )

    def test_issue_body_is_passed_as_a_file(self) -> None:
        self.assertRegex(self.text, r"--body-file")
        self.assertNotRegex(self.text, r"\$\{\{\s*github\.event\.(issue|pull_request|comment)")


class DocsTests(unittest.TestCase):
    def test_readme_links_resolve_to_files(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        for target in re.findall(r"\]\((?!https?:|#|mailto:)([^)#]+)", text):
            with self.subTest(target=target):
                self.assertTrue((ROOT / Path(target)).exists(), target)


class AdoptManifestTests(unittest.TestCase):
    def test_sync_script_lists_exactly_the_shipped_skills(self) -> None:
        script = (ROOT / "scripts" / "sync-skills.sh").read_text(encoding="utf-8")
        match = re.search(r"^SKILLS=\((.*?)\)$", script, re.MULTILINE)
        self.assertIsNotNone(match)
        assert match is not None
        listed = sorted(match.group(1).split())
        canonical = sorted(p.name for p in (ROOT / ".agents" / "skills").iterdir() if p.is_dir())
        self.assertEqual(canonical, listed, "a skill in .agents/skills is not in the sync allowlist, or the reverse")

    def setUp(self) -> None:
        self.groups = json.loads((ROOT / "scripts" / "adopt-manifest.json").read_text(encoding="utf-8"))["groups"]
        self.paths = [path for group in self.groups.values() for path in group["paths"]]

    def test_every_manifest_path_exists_in_the_template(self) -> None:
        for path in self.paths:
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).exists())

    def test_template_only_files_are_never_adopted(self) -> None:
        meta = json.loads((ROOT / ".template-meta.json").read_text(encoding="utf-8"))
        forbidden = set(meta["template_only_paths"]) | {
            ".template-meta.json",
            "CHANGELOG.md",
            "LICENSE",
            "README.md",
            "SETUP.md",
            "Makefile",
        }
        for path in self.paths:
            with self.subTest(path=path):
                self.assertNotIn(path, forbidden)
                self.assertFalse(
                    path.startswith((".agents/", ".github/skills/", ".claude/skills/", "tools/")),
                    "no skills or tooling",
                )

    def test_adopt_skill_uses_only_real_script_flags(self) -> None:
        text = (ROOT / ".agents" / "skills" / "project-adopt" / "SKILL.md").read_text(encoding="utf-8")
        adopt = (ROOT / "scripts" / "adopt.py").read_text(encoding="utf-8")
        settings = (ROOT / "scripts" / "apply-github-settings.sh").read_text(encoding="utf-8")
        flag = r"--[a-z][a-z-]*"
        in_adopt_commands: set[str] = set()
        alone: set[str] = set()
        for span in re.findall(r"`([^`\n]+)`", text):
            if "adopt.py" in span:
                in_adopt_commands.update(re.findall(flag, span))
            elif re.fullmatch(flag, span):
                alone.add(span)
        self.assertTrue({"--target", "--apply", "--groups", "--owner"} <= in_adopt_commands | alone)
        for name in sorted(in_adopt_commands):
            with self.subTest(command_flag=name):
                self.assertIn(f'"{name}"', adopt)
        for name in sorted(alone - {"--help"}):
            with self.subTest(flag=name):
                self.assertTrue(f'"{name}"' in adopt or name in settings, "flag belongs to neither script")
        for group in self.groups:
            with self.subTest(group=group):
                self.assertIn(f"`{group}`", text, "every manifest group must be explained in the skill")


if __name__ == "__main__":
    unittest.main()
