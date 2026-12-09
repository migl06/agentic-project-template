#!/usr/bin/env python3
"""Compare tracked upstream projects with the versions recorded in `.template-meta.json`.

Read-only: it only calls the public GitHub REST API and writes a Markdown report.
It never modifies the repository. A minor or major release (or a new commit on a
tracked standard) marks the report as "needs update"; patch releases are listed only.

Exit codes: 0 success (see `needs_update` in the output), 2 API or metadata error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal

import template_age

API_ROOT = "https://api.github.com"
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
TAG_RE = re.compile(r"^[A-Za-z0-9._+-]{1,64}$")
VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
EXIT_OK = 0
EXIT_ERROR = 2

GetJson = Callable[[str], Any]


class CheckError(RuntimeError):
    """A tracked project could not be checked."""


@dataclass(frozen=True)
class Finding:
    key: str
    repo: str
    kind: Literal["release", "commit"]
    reviewed: str
    latest: str
    changed: bool
    significant: bool


def make_getter(token: str | None) -> GetJson:
    def get_json(path: str) -> Any:
        request = urllib.request.Request(
            f"{API_ROOT}{path}",
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "template-quarterly-check",
                **({"Authorization": f"Bearer {token}"} if token else {}),
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            raise CheckError(f"GET {path} failed with HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise CheckError(f"GET {path} failed: {exc}") from exc

    return get_json


def checked_repo(value: object) -> str:
    if not isinstance(value, str) or not REPO_RE.match(value):
        raise CheckError(f"invalid repository name in metadata: {value!r}")
    return value


def sanitize_tag(value: object) -> str:
    """Tags come from a third party and end up in an issue body: accept a safe charset only."""
    if isinstance(value, str) and TAG_RE.match(value):
        return value
    return "(invalid tag)"


def is_significant(reviewed: str, latest: str) -> bool:
    """True when major or minor differs, or when either version cannot be parsed."""
    if reviewed == latest:
        return False
    old, new = VERSION_RE.match(reviewed), VERSION_RE.match(latest)
    if old is None or new is None:
        return True
    return old.groups() != new.groups()


def evaluate(meta: dict[str, Any], get_json: GetJson) -> list[Finding]:
    findings: list[Finding] = []

    for key, entry in meta.get("tracked_upstreams", {}).items():
        repo = checked_repo(entry.get("repo"))
        reviewed = sanitize_tag(entry.get("reviewed_version"))
        latest = sanitize_tag(get_json(f"/repos/{repo}/releases/latest").get("tag_name"))
        findings.append(
            Finding(key, repo, "release", reviewed, latest, latest != reviewed, is_significant(reviewed, latest))
        )

    for key, entry in meta.get("tracked_standards", {}).items():
        repo = checked_repo(entry.get("repo"))
        reviewed = str(entry.get("reviewed_commit_date"))
        commits = get_json(f"/repos/{repo}/commits?per_page=1")
        latest = str(commits[0]["commit"]["committer"]["date"])[:10] if commits else ""
        if not ISO_DATE_RE.match(latest) or not ISO_DATE_RE.match(reviewed):
            raise CheckError(f"cannot compare commit dates for {repo}: {reviewed!r} vs {latest!r}")
        newer = latest > reviewed
        findings.append(Finding(key, repo, "commit", reviewed, latest, newer, newer))

    return findings


def needs_update(findings: list[Finding], force: bool) -> bool:
    return force or any(f.significant for f in findings)


def _status(finding: Finding) -> str:
    if not finding.changed:
        return "no change"
    if finding.kind == "commit":
        return "**new commits**"
    return "**new minor/major release**" if finding.significant else "patch release (info)"


def _latest_cell(finding: Finding) -> str:
    if finding.kind == "release" and finding.latest != "(invalid tag)":
        return f"[{finding.latest}](https://github.com/{finding.repo}/releases/tag/{finding.latest})"
    if finding.kind == "commit":
        return f"[{finding.latest}](https://github.com/{finding.repo}/commits)"
    return finding.latest


def render_report(meta: dict[str, Any], findings: list[Finding], today: date) -> str:
    verdict = template_age.evaluate(meta, today)
    rows = "\n".join(
        f"| [{f.repo}](https://github.com/{f.repo}) | {f.reviewed} | {_latest_cell(f)} | {_status(f)} |"
        for f in findings
    )
    return f"""## Quarterly template check, {today.isoformat()}

Last human review: {verdict["last_checked"]} ({verdict["age_days"]} days ago, interval {verdict["limit_days"]} days).

### Upstream changes

| Project | Reviewed | Latest | Status |
| --- | --- | --- | --- |
{rows}

### Checklist

- [ ] Read the release notes of every changed row.
- [ ] Re-check the CLI flags in `.agents/skills/project-bootstrap/SKILL.md` (`specify init --help`, `openspec init --help`, `npx bmad-method install --help`), then run `make sync-skills`.
- [ ] Skim the [GitHub changelog](https://github.blog/changelog/) for Copilot cloud agent, agent skills, custom instructions and Actions changes.
- [ ] Open a pull request that updates `last_checked` and the `reviewed_*` values in `.template-meta.json`.

_Generated by `.github/workflows/quarterly-template-check.yml`. Read-only check; nothing was changed._
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--meta", type=Path, default=Path(".template-meta.json"))
    parser.add_argument("--output", type=Path, help="write the Markdown report here (default: print to stdout)")
    parser.add_argument(
        "--force", action="store_true", help="mark the report as needing an update even if nothing changed"
    )
    parser.add_argument("--today", help="override today's date (YYYY-MM-DD), for tests")
    args = parser.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    try:
        today = template_age.parse_date(args.today, "--today") if args.today else date.today()
        meta = template_age.load_meta(args.meta)
        findings = evaluate(meta, make_getter(token))
        report = render_report(meta, findings, today)
    except (CheckError, template_age.MetaError, KeyError, AttributeError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_ERROR

    update = needs_update(findings, args.force)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report)

    for finding in findings:
        print(f"{finding.repo}: {finding.reviewed} -> {finding.latest} ({_status(finding)})", file=sys.stderr)
    print(f"needs_update={'true' if update else 'false'}", file=sys.stderr)

    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as handle:
            handle.write(f"needs_update={'true' if update else 'false'}\n")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
