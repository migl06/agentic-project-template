#!/usr/bin/env python3
"""Report how long ago the template was last reviewed.

Reads `.template-meta.json` and compares `last_checked` with today.

Exit codes:
  0   fresh: at most `check_interval_days` days old
  10  stale: older than `check_interval_days` days (default 90)
  11  the file is missing or invalid
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

EXIT_FRESH = 0
EXIT_STALE = 10
EXIT_INVALID = 11

DEFAULT_INTERVAL_DAYS = 90


class MetaError(ValueError):
    """The metadata file is missing or malformed."""


def load_meta(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise MetaError(f"{path} not found") from exc
    except json.JSONDecodeError as exc:
        raise MetaError(f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise MetaError(f"{path} must contain a JSON object")
    return data


def parse_date(value: object, field: str) -> date:
    if not isinstance(value, str):
        raise MetaError(f"'{field}' must be a string in YYYY-MM-DD format")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise MetaError(f"'{field}' is not a valid YYYY-MM-DD date: {value!r}") from exc


def interval_days(meta: dict[str, Any]) -> int:
    value = meta.get("check_interval_days", DEFAULT_INTERVAL_DAYS)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise MetaError("'check_interval_days' must be a positive integer")
    return value


def evaluate(meta: dict[str, Any], today: date) -> dict[str, Any]:
    """Return the freshness verdict. Stale means strictly more than the interval."""
    last = parse_date(meta.get("last_checked"), "last_checked")
    limit = interval_days(meta)
    age = (today - last).days
    if age < 0:
        raise MetaError(f"'last_checked' ({last}) is in the future")
    return {
        "last_checked": last.isoformat(),
        "today": today.isoformat(),
        "age_days": age,
        "limit_days": limit,
        "stale": age > limit,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--meta", type=Path, default=Path(".template-meta.json"), help="path to the metadata file")
    parser.add_argument("--today", help="override today's date (YYYY-MM-DD), for tests")
    parser.add_argument("--json", action="store_true", help="print the verdict as JSON")
    args = parser.parse_args(argv)

    try:
        today = parse_date(args.today, "--today") if args.today else date.today()
        verdict = evaluate(load_meta(args.meta), today)
    except MetaError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return EXIT_INVALID

    if args.json:
        print(json.dumps(verdict))
    else:
        state = "STALE" if verdict["stale"] else "FRESH"
        print(
            f"{state}: template last checked {verdict['last_checked']} "
            f"({verdict['age_days']} days ago, limit {verdict['limit_days']})"
        )
    return EXIT_STALE if verdict["stale"] else EXIT_FRESH


if __name__ == "__main__":
    sys.exit(main())
