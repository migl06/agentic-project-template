#!/usr/bin/env python3
"""Add this template's files to an EXISTING repository without overwriting anything.

Dry run by default. With --apply it creates only files that do not exist yet.
A file that exists and differs is reported as a conflict and is never touched:
merging it is a judgment call for the project-adopt skill and the user.
The script performs no git operations (no add, no commit).

Exit codes: 0 ok, 2 invalid arguments or manifest, 3 refused (not a git repository, or uncommitted changes).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

Status = Literal["add", "same", "conflict"]

EXIT_OK = 0
EXIT_INVALID = 2
EXIT_REFUSED = 3

OWNER_RE = re.compile(r"^@[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)?$")
CODEOWNERS = ".github/CODEOWNERS"


class AdoptError(ValueError):
    """Invalid arguments, manifest or template."""


@dataclass(frozen=True)
class Item:
    group: str
    path: str
    status: Status
    reason: str = ""


def load_manifest(path: Path) -> dict[str, list[str]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        groups = data["groups"]
        result = {name: list(group["paths"]) for name, group in groups.items()}
    except (OSError, json.JSONDecodeError, KeyError, TypeError, AttributeError) as exc:
        raise AdoptError(f"cannot read manifest {path}: {exc}") from exc
    for name, entries in result.items():
        for entry in entries:
            if not isinstance(entry, str) or not entry or Path(entry).is_absolute() or ".." in Path(entry).parts:
                raise AdoptError(f"manifest group '{name}' has an unsafe path: {entry!r}")
    return result


def expand(template: Path, entry: str) -> list[str]:
    """Return the template-relative POSIX paths of every regular file behind a manifest entry."""
    source = template / entry
    if source.is_symlink():
        raise AdoptError(f"manifest path is a symlink: {entry}")
    if source.is_file():
        return [entry]
    if source.is_dir():
        return sorted(
            p.relative_to(template).as_posix() for p in source.rglob("*") if p.is_file() and not p.is_symlink()
        )
    raise AdoptError(f"manifest path not found in the template: {entry}")


def template_owner(template: Path) -> str | None:
    """The handle the template's CODEOWNERS uses, taken from `.template-meta.json` (`template.repo`)."""
    try:
        meta = json.loads((template / ".template-meta.json").read_text(encoding="utf-8"))
        return "@" + str(meta["template"]["repo"]).split("/", 1)[0]
    except (OSError, json.JSONDecodeError, KeyError, TypeError):
        return None


def render(rel: str, data: bytes, owner: str | None, original_owner: str | None) -> bytes:
    if rel == CODEOWNERS and owner and original_owner:
        return data.replace(original_owner.encode(), owner.encode())
    return data


def blocked_reason(target: Path, dest: Path) -> str | None:
    """Why a file cannot be created at `dest`, or None. Never write through symlinks."""
    current = dest
    while current != target:
        if current.is_symlink():
            return "path goes through a symlink"
        if current.exists() and current != dest and not current.is_dir():
            return "a parent of this path is a file"
        current = current.parent
    return None


def classify(group: str, rel: str, target: Path, data: bytes) -> Item:
    dest = target / rel
    reason = blocked_reason(target, dest)
    if reason:
        return Item(group, rel, "conflict", reason)
    if not dest.exists():
        return Item(group, rel, "add")
    if not dest.is_file():
        return Item(group, rel, "conflict", "exists and is not a regular file")
    if dest.read_bytes() == data:
        return Item(group, rel, "same")
    return Item(group, rel, "conflict", "exists and differs; merge by hand")


def plan(
    template: Path, target: Path, groups: dict[str, list[str]], selected: list[str], owner: str | None
) -> list[Item]:
    original_owner = template_owner(template)
    items: list[Item] = []
    seen: set[str] = set()
    for group in selected:
        for entry in groups[group]:
            for rel in expand(template, entry):
                if rel in seen:
                    continue
                seen.add(rel)
                data = render(rel, (template / rel).read_bytes(), owner, original_owner)
                items.append(classify(group, rel, target, data))
    return items


def apply(template: Path, target: Path, items: list[Item], owner: str | None) -> list[str]:
    """Create the files planned as `add`. Mode "xb" fails if the file appeared meanwhile: nothing is overwritten."""
    original_owner = template_owner(template)
    created: list[str] = []
    for item in items:
        if item.status != "add":
            continue
        source, dest = template / item.path, target / item.path
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "xb") as handle:
            handle.write(render(item.path, source.read_bytes(), owner, original_owner))
        os.chmod(dest, source.stat().st_mode & 0o777)
        created.append(item.path)
    return created


def git_state(target: Path) -> tuple[bool, bool]:
    """Return (is_git_work_tree, has_uncommitted_changes)."""

    def run(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", "-C", str(target), *args], capture_output=True, text=True, check=False)

    inside = run("rev-parse", "--is-inside-work-tree")
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return False, False
    return True, bool(run("status", "--porcelain").stdout.strip())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--target", type=Path, required=True, help="the existing repository to adopt the template in")
    parser.add_argument(
        "--template",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="template checkout (default: this one)",
    )
    parser.add_argument("--groups", help="comma-separated manifest groups (default: all)")
    parser.add_argument("--owner", help="code owner for .github/CODEOWNERS, for example @octocat or @org/team")
    parser.add_argument("--apply", action="store_true", help="create the missing files (default: dry run)")
    parser.add_argument(
        "--allow-dirty", action="store_true", help="with --apply: allow uncommitted changes in the target"
    )
    parser.add_argument("--json", action="store_true", help="print the plan as JSON")
    return parser


def execute(args: argparse.Namespace) -> tuple[list[Item], list[str]]:
    template, target = args.template.resolve(), args.target.resolve()
    if not target.is_dir():
        raise AdoptError(f"target is not a directory: {target}")
    if target == template or template in target.parents or target in template.parents:
        raise AdoptError("target and template must be separate directories")
    if args.owner and not OWNER_RE.match(args.owner):
        raise AdoptError(f"invalid owner {args.owner!r}; use @user or @org/team")

    groups = load_manifest(template / "scripts" / "adopt-manifest.json")
    selected = [g.strip() for g in args.groups.split(",")] if args.groups else list(groups)
    unknown = [g for g in selected if g not in groups]
    if unknown:
        raise AdoptError(f"unknown group(s): {', '.join(unknown)}; available: {', '.join(groups)}")

    items = plan(template, target, groups, selected, args.owner)
    created: list[str] = []
    if args.apply:
        is_repo, dirty = git_state(target)
        if not is_repo:
            raise PermissionError("the target is not a git repository; refusing to write")
        if dirty and not args.allow_dirty:
            raise PermissionError(
                "the target has uncommitted changes; commit or stash them first (or pass --allow-dirty)"
            )
        created = apply(template, target, items, args.owner)
    return items, created


def report(items: list[Item], created: list[str], applied: bool) -> str:
    labels = {"add": "ADD     ", "same": "SAME    ", "conflict": "CONFLICT"}
    lines: list[str] = []
    group = ""
    for item in items:
        if item.group != group:
            group = item.group
            lines.append(f"[{group}]")
        suffix = f"  ({item.reason})" if item.reason else ""
        lines.append(f"  {labels[item.status]} {item.path}{suffix}")
    counts = {status: sum(1 for i in items if i.status == status) for status in ("add", "same", "conflict")}
    lines.append("")
    lines.append(
        f"{counts['add']} to add, {counts['same']} already identical, {counts['conflict']} conflicts (never touched)."
    )
    lines.append(
        f"Created {len(created)} file(s)." if applied else "Dry run: nothing was written. Re-run with --apply."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        items, created = execute(args)
    except AdoptError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_INVALID
    except PermissionError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return EXIT_REFUSED

    if args.json:
        payload: dict[str, Any] = {"applied": args.apply, "created": created, "items": [asdict(i) for i in items]}
        print(json.dumps(payload, indent=2))
    else:
        print(report(items, created, args.apply))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
