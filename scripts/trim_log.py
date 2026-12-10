#!/usr/bin/env python3
"""Print a long command log as a short report: error lines, a few lines of context around each, and the tail.

Usage: trim_log.py LOGFILE [--status N] [--context N] [--tail N] [--max-lines N] [--full]

The Makefile writes the full output of `make lint`, `make typecheck` and `make test` to .tools/logs/<target>.log and
then calls this script with the command's exit status. A successful run prints one line. A failed run prints the
trimmed report and the path of the full log. `--full` prints the whole log unchanged (CI and TRIM_LOGS=0).
The script always exits 0 when it could read the log; the Makefile keeps the real exit status.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Lines that usually carry the reason for a failure. Extend this for the project's tools.
ERROR_RE = re.compile(
    r"\b(\w*(error|exception)s?|fail|failed|failure|failures|fatal|traceback|panic)\b"  # also ValueError, KeyError
    r"|^E\s"  # pytest
    r"|^\s*\S+:\d+(:\d+)?: [A-Z]+\d+"  # file:line:col: CODE (flake8, ruff concise)
    r"|^[A-Z]{1,4}\d{3,4} ",  # CODE message (ruff full)
    re.IGNORECASE,
)


def select_lines(lines: list[str], context: int, tail: int, max_lines: int) -> tuple[list[int], int]:
    """Return the indexes to print (sorted) and how many lines were left out because of `max_lines`."""
    keep: set[int] = set()
    for index, line in enumerate(lines):
        if ERROR_RE.search(line):
            keep.update(range(max(0, index - context), min(len(lines), index + context + 1)))
    tail_indexes = set(range(max(0, len(lines) - tail), len(lines)))
    head = sorted(keep - tail_indexes)
    room = max(0, max_lines - len(tail_indexes))
    omitted = max(0, len(head) - room)
    return head[:room] + sorted(tail_indexes), omitted


def render(lines: list[str], indexes: list[int]) -> list[str]:
    """The selected lines in order, with `...` where lines were skipped."""
    out: list[str] = []
    previous = -1
    for index in indexes:
        if previous != -1 and index != previous + 1:
            out.append("...")
        out.append(lines[index])
        previous = index
    return out


def report(name: str, lines: list[str], status: int, log: Path, context: int, tail: int, max_lines: int) -> str:
    if status == 0:
        return f"{name}: ok ({len(lines)} {'line' if len(lines) == 1 else 'lines'}, full log: {log})"
    indexes, omitted = select_lines(lines, context, tail, max_lines)
    parts = render(lines, indexes)
    if omitted:
        parts.append(f"[{omitted} more matching lines left out]")
    parts.append(
        f"{name}: failed with exit status {status}, showing {len(indexes)} of {len(lines)} lines, full log: {log}"
    )
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("log", type=Path, help="file with the command's combined output")
    parser.add_argument("--status", type=int, default=1, help="exit status of the command (default: 1, a failure)")
    parser.add_argument("--context", type=int, default=2, help="lines of context around each error line")
    parser.add_argument("--tail", type=int, default=15, help="number of final lines to always print")
    parser.add_argument("--max-lines", type=int, default=120, help="upper bound for the printed lines")
    parser.add_argument("--full", action="store_true", help="print the whole log unchanged")
    args = parser.parse_args(argv)

    try:
        text = args.log.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        print(f"trim_log: cannot read {args.log}: {error}", file=sys.stderr)
        return 2
    if args.full:
        sys.stdout.write(text)
        return 0
    print(report(args.log.stem, text.splitlines(), args.status, args.log, args.context, args.tail, args.max_lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
