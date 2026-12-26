"""Repository policy tests. They apply to the template and to every project created from it.

They turn the rules in AGENTS.md and docs/github-settings.md into executable checks:
pinned actions, least privilege, timeouts, concurrency, consistent agent rule files,
and a ruleset that matches the CI job names.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REVIEW_RULE = (
    "Ordinary code needs one independent human reviewer; critical paths need a responsible team with a deputy."
)
RULESET_FILES = {"solo": "ruleset-main.json", "team": "ruleset-main-team.json"}
SKIP_DIRS = {".git", ".tools", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache", ".ruff_cache"}
FORBIDDEN_SECRET_PATTERNS = (
    r"\$\{\{[^}]*\bsecrets\.(?!GITHUB_TOKEN\b)",  # ${{ secrets.NAME }}
    r"\$\{\{[^}]*\bsecrets\[",  # ${{ secrets['NAME'] }}
    r"toJSON\(\s*secrets\s*\)",  # dumps every secret
    r"(?m)^\s*secrets:\s*inherit\b",  # passes every secret to a called workflow
)


def load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path} must be a YAML mapping"
    return data


def triggers(workflow: dict[Any, Any]) -> dict[str, Any]:
    """PyYAML reads the key `on` as boolean True; accept both spellings."""
    raw = workflow.get("on", workflow.get(True))
    if isinstance(raw, str):
        return {raw: None}
    if isinstance(raw, list):
        return {name: None for name in raw}
    assert isinstance(raw, dict), "workflow has no triggers"
    return raw


def all_uses(workflow: dict[str, Any]) -> list[str]:
    found: list[str] = []
    for job in workflow["jobs"].values():
        if "uses" in job:
            found.append(job["uses"])
        found.extend(step["uses"] for step in job.get("steps", []) if "uses" in step)
    return found


def text_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if path.is_file() and not (set(path.relative_to(ROOT).parts) & SKIP_DIRS):
            files.append(path)
    return files


class WorkflowPolicyTests(unittest.TestCase):
    def test_there_are_workflows(self) -> None:
        self.assertTrue(WORKFLOWS, "no workflows found")

    def test_every_workflow_sets_minimal_permissions(self) -> None:
        for path in WORKFLOWS:
            with self.subTest(workflow=path.name):
                workflow = load_yaml(path)
                self.assertIn("permissions", workflow, "top-level `permissions` is required")
                for name, job in workflow["jobs"].items():
                    perms = job.get("permissions", workflow["permissions"])
                    self.assertNotIn(perms, ("write-all", "read-all"), f"job {name}")
                    if isinstance(perms, dict):
                        writes = {scope for scope, level in perms.items() if level == "write"}
                        self.assertLessEqual(writes, {"security-events", "issues"}, f"job {name} requests {writes}")

    def test_every_job_has_a_timeout(self) -> None:
        for path in WORKFLOWS:
            for name, job in load_yaml(path)["jobs"].items():
                with self.subTest(workflow=path.name, job=name):
                    self.assertIn("timeout-minutes", job)
                    self.assertLessEqual(job["timeout-minutes"], 60)

    def test_every_workflow_has_a_concurrency_group(self) -> None:
        for path in WORKFLOWS:
            with self.subTest(workflow=path.name):
                workflow = load_yaml(path)
                self.assertTrue(
                    "concurrency" in workflow or all("concurrency" in j for j in workflow["jobs"].values()),
                    "set `concurrency` at workflow level (or on every job)",
                )

    def test_every_action_is_pinned_to_a_commit_sha(self) -> None:
        for path in WORKFLOWS:
            for ref in all_uses(load_yaml(path)):
                with self.subTest(workflow=path.name, uses=ref):
                    if ref.startswith("./"):
                        continue
                    self.assertIn("@", ref)
                    self.assertRegex(ref.split("@", 1)[1], SHA_RE)

    def test_no_pull_request_target(self) -> None:
        for path in WORKFLOWS:
            with self.subTest(workflow=path.name):
                self.assertNotIn("pull_request_target", triggers(load_yaml(path)))

    def test_no_secrets_besides_the_default_token(self) -> None:
        for path in WORKFLOWS:
            text = path.read_text(encoding="utf-8")
            for pattern in FORBIDDEN_SECRET_PATTERNS:
                with self.subTest(workflow=path.name, pattern=pattern):
                    self.assertNotRegex(text, pattern)

    def test_secret_patterns_catch_violations_and_ignore_prose(self) -> None:
        violations = (
            "env:\n  TOKEN: ${{ secrets.DEPLOY_KEY }}",
            "with: { token: '${{ secrets['PAT'] }}' }",
            "run: echo '${{ toJSON(secrets) }}'",
            "jobs:\n  call:\n    uses: ./.github/workflows/x.yml\n    secrets: inherit",
        )
        allowed = (
            "GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
            "# Do not add production secrets here; use the copilot environment, never repository secrets.",
        )
        for sample in violations:
            with self.subTest(violation=sample):
                self.assertTrue(any(re.search(p, sample) for p in FORBIDDEN_SECRET_PATTERNS))
        for sample in allowed:
            with self.subTest(allowed=sample):
                self.assertFalse(any(re.search(p, sample) for p in FORBIDDEN_SECRET_PATTERNS))

    def test_checkouts_do_not_persist_credentials(self) -> None:
        for path in WORKFLOWS:
            for name, job in load_yaml(path)["jobs"].items():
                for step in job.get("steps", []):
                    if str(step.get("uses", "")).startswith("actions/checkout@"):
                        with self.subTest(workflow=path.name, job=name):
                            self.assertEqual(step.get("with", {}).get("persist-credentials"), False)

    def test_ci_runs_on_merge_group_and_has_a_gate(self) -> None:
        ci = load_yaml(ROOT / ".github" / "workflows" / "ci.yml")
        self.assertIn("merge_group", triggers(ci))
        self.assertIn("pull_request", triggers(ci))
        self.assertIn("ci-gate", ci["jobs"])
        self.assertEqual(set(ci["jobs"]["ci-gate"]["needs"]), {"lint", "typecheck", "test", "decisions"})

    def test_copilot_setup_steps_is_one_minimal_job(self) -> None:
        workflow = load_yaml(ROOT / ".github" / "workflows" / "copilot-setup-steps.yml")
        self.assertEqual(list(workflow["jobs"]), ["copilot-setup-steps"])
        job = workflow["jobs"]["copilot-setup-steps"]
        self.assertEqual(job["permissions"], {"contents": "read"})
        self.assertLessEqual(job["timeout-minutes"], 59)
        allowed_keys = {"runs-on", "permissions", "steps", "services", "snapshot", "timeout-minutes", "env", "name"}
        self.assertLessEqual(set(job), allowed_keys, "Copilot ignores other job settings")


class AgentRuleFileTests(unittest.TestCase):
    def read(self, relative: str) -> str:
        return (ROOT / relative).read_text(encoding="utf-8")

    def test_agents_md_is_short_and_complete(self) -> None:
        text = self.read("AGENTS.md")
        self.assertLessEqual(len(text.splitlines()), 120, "AGENTS.md must stay short")
        for heading in (
            "Project",
            "Architecture",
            "Commands",
            "Coding standards",
            "Security",
            "Boundaries",
            "Known pitfalls",
        ):
            self.assertRegex(text, rf"(?m)^## {heading}$")
        for command in ("make setup", "make lint", "make typecheck", "make test", "make ci"):
            self.assertIn(command, text)

    def test_settings_script_creates_every_issue_label(self) -> None:
        section = self.read("AGENTS.md").split("## Issue labels")[1].split("## Work assignment")[0]
        labels = re.findall(r"(?m)^\| `([^`]+)` \|", section) + ["needs-human"]
        script = self.read("scripts/apply-github-settings.sh")
        for label in labels:
            with self.subTest(label=label):
                self.assertIn(f'"{label}|', script)

    def test_agents_md_states_the_work_assignment_rules(self) -> None:
        text = self.read("AGENTS.md")
        self.assertRegex(text, r"(?m)^## Work assignment$")
        for phrase in (
            "one writing agent",
            "`In progress`",
            "`Blocked`",
            "Never close an issue yourself",
            "never a personal admin token",
        ):
            self.assertIn(phrase, text)
        contributing = self.read("CONTRIBUTING.md")
        for status in ("Ready", "In progress", "Review", "Done", "Blocked"):
            self.assertIn(f"`{status}`", contributing)
        self.assertIn("24 hours", contributing)
        self.assertIn("Shared interface", text)
        self.assertRegex(contributing, r"(?m)^### Shared interfaces$")
        self.assertIn("one example plus one test", contributing)

    def test_token_saving_and_draft_pr_rules_are_stated(self) -> None:
        agents = self.read("AGENTS.md")
        self.assertRegex(agents, r"(?m)^## Token use$")
        self.assertIn("state, decision, open question, next step", agents)
        for relative in ("AGENTS.md", "CONTRIBUTING.md", ".github/pull_request_template.md"):
            self.assertRegex(self.read(relative).lower(), r"draft", relative)

    def test_other_agent_files_only_point_to_agents_md(self) -> None:
        claude = self.read("CLAUDE.md")
        self.assertIn("@AGENTS.md", claude)
        self.assertLessEqual(len(claude.splitlines()), 6)
        gemini = self.read("GEMINI.md")
        self.assertIn("AGENTS.md", gemini)
        self.assertLessEqual(len(gemini.splitlines()), 6)
        copilot = self.read(".github/copilot-instructions.md")
        self.assertIn("AGENTS.md", copilot)
        self.assertLessEqual(len(copilot), 4000, "Copilot code review reads only the first 4000 characters")

    def test_agents_md_commands_exist_in_makefile(self) -> None:
        makefile = self.read("Makefile")
        for target in re.findall(r"`make ([a-z-]+)`", self.read("AGENTS.md")):
            with self.subTest(target=target):
                self.assertRegex(makefile, rf"(?m)^{target}:")

    def test_path_specific_instructions_have_apply_to(self) -> None:
        files = sorted((ROOT / ".github" / "instructions").glob("*.instructions.md"))
        self.assertTrue(files)
        for path in files:
            with self.subTest(file=path.name):
                self.assertRegex(path.read_text(encoding="utf-8"), r'(?s)\A---\napplyTo: ".+?"\n---\n')

    def test_ai_review_and_merge_rules_are_stated(self) -> None:
        agents = self.read("AGENTS.md")
        self.assertRegex(agents, r"never approve or merge")
        self.assertRegex(agents, r"AI review is advisory")
        self.assertRegex(self.read(".github/copilot-instructions.md"), r"Never approve")


def synced_skills() -> tuple[str, ...]:
    """The skills `scripts/sync-skills.sh` manages and that exist in this checkout (framework skills are not ours)."""
    script = (ROOT / "scripts" / "sync-skills.sh").read_text(encoding="utf-8")
    match = re.search(r"^SKILLS=\((.*?)\)$", script, re.MULTILINE)
    assert match is not None, "SKILLS=(...) not found in sync-skills.sh"
    return tuple(name for name in match.group(1).split() if (ROOT / ".agents" / "skills" / name).is_dir())


class SkillTests(unittest.TestCase):
    LOCATIONS = (".agents/skills", ".github/skills", ".claude/skills")
    SKILLS = synced_skills()

    def test_skill_copies_are_identical(self) -> None:
        for skill in self.SKILLS:
            canonical = ROOT / ".agents" / "skills" / skill
            reference = {p.relative_to(canonical): p.read_bytes() for p in canonical.rglob("*") if p.is_file()}
            self.assertIn(Path("SKILL.md"), reference)
            for location in self.LOCATIONS[1:]:
                with self.subTest(skill=skill, location=location):
                    copy = ROOT / location / skill
                    found = {p.relative_to(copy): p.read_bytes() for p in copy.rglob("*") if p.is_file()}
                    self.assertEqual(found, reference, "run `make sync-skills`")

    def test_bootstrap_verifies_protection_build_and_codeql(self) -> None:
        text = (ROOT / ".agents" / "skills" / "project-bootstrap" / "SKILL.md").read_text(encoding="utf-8")
        for phrase in (
            "STACK_BUILD",
            "codeql.yml",
            "Probe pull request",
            "BLOCKED",
            "ci-gate",
            "never use `--admin`",
            "still manual",
        ):
            self.assertIn(phrase, text)

    def test_skill_frontmatter_is_valid(self) -> None:
        for skill in self.SKILLS:
            for location in self.LOCATIONS:
                with self.subTest(skill=skill, location=location):
                    text = (ROOT / location / skill / "SKILL.md").read_text(encoding="utf-8")
                    match = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
                    self.assertIsNotNone(match, "SKILL.md needs YAML frontmatter")
                    assert match is not None
                    meta = yaml.safe_load(match.group(1))
                    self.assertEqual(meta["name"], skill)
                    self.assertRegex(meta["name"], SKILL_NAME_RE)
                    self.assertTrue(0 < len(meta["description"]) <= 1024)
                    self.assertLessEqual(len(text.splitlines()), 500)

    def test_skills_only_reference_files_that_exist(self) -> None:
        for skill in self.SKILLS:
            base = ROOT / ".agents" / "skills" / skill
            text = (base / "SKILL.md").read_text(encoding="utf-8")
            for ref in re.findall(r"`(references/[\w./-]+)`", text):
                with self.subTest(skill=skill, reference=ref):
                    self.assertTrue((base / ref).is_file())
            for script in re.findall(r"\$TEMPLATE/(scripts/[\w./-]+)", text):
                with self.subTest(skill=skill, script=script):
                    self.assertTrue((ROOT / script).is_file())


class GitHubConfigTests(unittest.TestCase):
    def test_codeowners_covers_critical_paths(self) -> None:
        text = (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
        for path in (
            "/.github/",
            "/.github/workflows/",
            "/.github/dependabot.yml",
            "/.github/CODEOWNERS",
            "/AGENTS.md",
            "/CLAUDE.md",
            "/GEMINI.md",
            "/.agents/",
            "/SECURITY.md",
            "/scripts/ruleset-main.json",
            "/scripts/ruleset-main-team.json",
            "/scripts/test_policy.py",
        ):
            with self.subTest(path=path):
                self.assertRegex(text, rf"(?m)^{re.escape(path)}\s+@\S+")

    def test_the_review_rule_is_worded_the_same_in_every_rule_file(self) -> None:
        for name in ("AGENTS.md", "CONTRIBUTING.md", ".github/CODEOWNERS"):
            with self.subTest(file=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                flat = " ".join(re.sub(r"(?m)^#\s?", "", text).split())  # drop comment markers, join wrapped lines
                self.assertIn(REVIEW_RULE, flat)
        copilot = (ROOT / ".github" / "copilot-instructions.md").read_text(encoding="utf-8")
        self.assertNotIn("code owner decides", copilot, "review ownership is defined once, in the review rule")

    def critical_paths(self) -> list[str]:
        text = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        section = text.split("## Review and critical paths", 1)[1].split("\n## ", 1)[0]
        return re.findall(r"(?m)^- `([^`]+)`", section)

    def test_every_critical_path_in_contributing_has_a_codeowners_entry(self) -> None:
        paths = self.critical_paths()
        self.assertGreaterEqual(len(paths), 10, "CONTRIBUTING.md lists the critical paths as `- `path`` bullets")
        codeowners = (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
        for path in paths:
            with self.subTest(path=path):
                self.assertRegex(codeowners, rf"(?m)^/{re.escape(path)}\s+@\S+")

    def test_dependabot_updates_github_actions(self) -> None:
        config = load_yaml(ROOT / ".github" / "dependabot.yml")
        self.assertEqual(config["version"], 2)
        ecosystems = {u["package-ecosystem"] for u in config["updates"]}
        self.assertIn("github-actions", ecosystems)
        for update in config["updates"]:
            self.assertIn("schedule", update)

    def test_issue_forms(self) -> None:
        agent_task = load_yaml(ROOT / ".github" / "ISSUE_TEMPLATE" / "agent-task.yml")
        ids = {item.get("id") for item in agent_task["body"] if item["type"] != "markdown"}
        self.assertLessEqual(
            {
                "goal",
                "acceptance",
                "constraints",
                "out-of-scope",
                "anchors",
                "responsible",
                "write-area",
                "dependencies",
            },
            ids,
        )
        required = {
            item["id"]
            for item in agent_task["body"]
            if item["type"] != "markdown" and item.get("validations", {}).get("required")
        }
        self.assertLessEqual({"goal", "acceptance"}, required)
        bug = load_yaml(ROOT / ".github" / "ISSUE_TEMPLATE" / "bug-report.yml")
        self.assertTrue(bug["body"])
        config = load_yaml(ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml")
        self.assertIs(config["blank_issues_enabled"], False)

    def ruleset(self, profile: str) -> dict[str, Any]:
        data = json.loads((ROOT / "scripts" / RULESET_FILES[profile]).read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        return data

    def test_ruleset_matches_the_ci_and_the_governance_rules(self) -> None:
        script = (ROOT / "scripts" / "apply-github-settings.sh").read_text(encoding="utf-8")
        ci_jobs = set(load_yaml(ROOT / ".github" / "workflows" / "ci.yml")["jobs"])
        for profile in RULESET_FILES:
            with self.subTest(profile=profile):
                ruleset = self.ruleset(profile)
                self.assertIn(f'ruleset_name="{ruleset["name"]}"', script, "script and ruleset must use the same name")
                self.assertEqual(ruleset["target"], "branch")
                self.assertEqual(ruleset["enforcement"], "active")
                self.assertEqual(ruleset["conditions"]["ref_name"]["include"], ["~DEFAULT_BRANCH"])
                rules = {rule["type"]: rule.get("parameters", {}) for rule in ruleset["rules"]}
                for required_type in ("deletion", "non_fast_forward", "pull_request", "required_status_checks"):
                    self.assertIn(required_type, rules)
                pr = rules["pull_request"]
                self.assertGreaterEqual(pr["required_approving_review_count"], 1)
                for flag in (
                    "dismiss_stale_reviews_on_push",
                    "require_code_owner_review",
                    "require_last_push_approval",
                ):
                    self.assertIs(pr[flag], True, flag)
                contexts = {check["context"] for check in rules["required_status_checks"]["required_status_checks"]}
                self.assertTrue(contexts)
                self.assertLessEqual(contexts, ci_jobs | {"Analyze (actions)"})
                for actor in ruleset["bypass_actors"]:
                    self.assertEqual(actor["bypass_mode"], "pull_request", "bypass must stay limited to pull requests")
                    self.assertNotEqual(
                        actor["actor_type"], "Integration", "agents and apps must never bypass the ruleset"
                    )

    def test_solo_profile_keeps_the_admin_bypass_through_pull_requests(self) -> None:
        self.assertEqual(
            self.ruleset("solo")["bypass_actors"],
            [{"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "pull_request"}],
        )

    def test_team_profile_has_no_bypass_actor(self) -> None:
        self.assertEqual(
            self.ruleset("team")["bypass_actors"], [], "the team profile must not let anyone bypass the ruleset"
        )

    def test_team_profile_differs_from_solo_only_in_the_bypass(self) -> None:
        solo = self.ruleset("solo")
        team = self.ruleset("team")
        solo.pop("bypass_actors")
        team.pop("bypass_actors")
        self.assertEqual(team, solo, "keep both ruleset files in step; only `bypass_actors` may differ")

    def run_settings_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        """Run apply-github-settings.sh with a stub `gh` that always fails, so nothing leaves the machine."""
        with tempfile.TemporaryDirectory() as tmp:
            stub = Path(tmp) / "gh"
            stub.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            stub.chmod(0o755)
            env = {**os.environ, "PATH": f"{tmp}{os.pathsep}{os.environ['PATH']}"}
            return subprocess.run(
                [str(ROOT / "scripts" / "apply-github-settings.sh"), *args],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )

    @unittest.skipUnless(shutil.which("bash"), "bash is not installed")
    def test_settings_script_applies_the_chosen_profile(self) -> None:
        for profile, expected in (("solo", "ruleset-main.json"), ("team", "ruleset-main-team.json")):
            with self.subTest(profile=profile):
                result = self.run_settings_script("--repo", "example/none", "--dry-run", "--profile", profile)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"Profile:    {profile}", result.stdout)
                self.assertRegex(result.stdout, rf"--input \S*/scripts/{re.escape(expected)}\b")
        default = self.run_settings_script("--repo", "example/none", "--dry-run")
        self.assertIn("Profile:    solo", default.stdout, "solo stays the default")

    @unittest.skipUnless(shutil.which("bash"), "bash is not installed")
    def test_settings_script_rejects_an_unknown_profile(self) -> None:
        result = self.run_settings_script("--repo", "example/none", "--dry-run", "--profile", "everyone")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Unknown profile", result.stderr)

    def test_settings_doc_states_the_permissions_of_every_agent_type(self) -> None:
        text = (ROOT / "docs" / "github-settings.md").read_text(encoding="utf-8")
        section = text.split("## Agent permissions", 1)[1].split("\n## ", 1)[0]
        for agent in ("Copilot", "Claude Code", "Codex", "Gemini CLI"):
            with self.subTest(agent=agent):
                row = next((line for line in section.splitlines() if line.startswith(f"| {agent}")), "")
                self.assertTrue(row, f"no table row for {agent}")
                self.assertEqual(row.count("|"), 6, "reads, writes, pull requests and secrets need a cell each")
        self.assertRegex(section, r"(?i)never .*personal admin token")

    def test_changelog_follows_keep_a_changelog(self) -> None:
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("keepachangelog.com", text)
        self.assertRegex(text, r"(?m)^## \[Unreleased\]$")


class BootstrapStateTests(unittest.TestCase):
    def test_no_placeholders_left_after_bootstrap(self) -> None:
        meta = json.loads((ROOT / ".template-meta.json").read_text(encoding="utf-8"))
        if not meta["bootstrap"]["completed"]:
            self.skipTest("bootstrap not completed (expected in the template itself)")
        marker = "TODO" + "(bootstrap)"
        leftovers = []
        for path in text_files():
            relative = path.relative_to(ROOT).as_posix()
            if relative.startswith((".agents/", ".github/skills/", ".claude/skills/")) or relative.endswith(".py"):
                continue
            try:
                if marker in path.read_text(encoding="utf-8"):
                    leftovers.append(relative)
            except UnicodeDecodeError:
                continue
        self.assertEqual(leftovers, [], "unresolved bootstrap placeholders")


if __name__ == "__main__":
    unittest.main()
