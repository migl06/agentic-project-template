#!/usr/bin/env python3
"""Fail when a change touches ARCHITECTURE.md without adding or changing a decision record.

Usage: check_decisions.py --base REF

Compares REF...HEAD (the changes since the merge base). An empty REF skips the check; CI passes an empty REF
outside pull requests. The check also skips while the project is not bootstrapped yet, because the bootstrap
rewrites ARCHITECTURE.md from the interview and has no decision to record.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ARCHITECTURE = "ARCHITECTURE.md"
# docs/decisions/0001-use-postgres.md counts; README.md and 0000-template.md do not.
RECORD_RE = re.compile(r"^docs/decisions/(?!0000-)\d{4}-[^/]+\.md$")

Change = tuple[str, str]  # (git status letter, path)


def is_record(path: str) -> bool:
    return RECORD_RE.match(path) is not None


def problem(changes: list[Change]) -> str | None:
    """Return an error message, or None when the change is fine."""
    if not any(path == ARCHITECTURE for _, path in changes):
        return None
    if any(status != "D" and is_record(path) for status, path in changes):
        return None
    return (
        f"{ARCHITECTURE} changed without a decision record. Add docs/decisions/NNNN-short-title.md "
        "(copy docs/decisions/0000-template.md) in the same pull request; see docs/decisions/README.md."
    )


def git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)


def bootstrap_pending(base: str, cwd: Path) -> bool:
    """True when the base commit has a .template-meta.json that says the bootstrap is not completed."""
    shown = git(["show", f"{base}:.template-meta.json"], cwd)
    if shown.returncode != 0:
        return False
    try:
        return json.loads(shown.stdout)["bootstrap"]["completed"] is False
    except (ValueError, KeyError, TypeError):
        return False


def changes_since(base: str, cwd: Path) -> list[Change]:
    diff = git(["diff", "--name-status", "--no-renames", f"{base}...HEAD"], cwd)
    if diff.returncode != 0:
        raise RuntimeError(f"git diff {base}...HEAD failed: {diff.stderr.strip()} (fetch the base branch first)")
    changes: list[Change] = []
    for line in diff.stdout.splitlines():
        status, _, path = line.partition("\t")
        changes.append((status[:1], path))
    return changes


def main(argv: list[str] | None = None, cwd: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--base", required=True, help="git ref to compare with; empty skips the check")
    args = parser.parse_args(argv)
    where = cwd or Path.cwd()

    if not args.base:
        print("decision records: no base ref given, skipped")
        return 0
    if bootstrap_pending(args.base, where):
        print("decision records: bootstrap not completed on the base, skipped")
        return 0
    try:
        message = problem(changes_since(args.base, where))
    except RuntimeError as error:
        print(f"decision records: {error}", file=sys.stderr)
        return 2
    if message:
        print(f"decision records: {message}", file=sys.stderr)
        return 1
    print("decision records: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
