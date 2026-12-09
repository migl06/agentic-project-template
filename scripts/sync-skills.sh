#!/usr/bin/env bash
# Keep the template's own agent skills identical in every location agents read.
# Canonical source: .agents/skills/<name>/
# Copies:           .github/skills/<name>/ (GitHub Copilot), .claude/skills/<name>/ (Claude Code)
# Only the skills listed below are touched. Skills installed by Spec Kit, OpenSpec or BMAD-METHOD
# live in the same folders and must never be overwritten or deleted here.
# Usage: scripts/sync-skills.sh [--check]
set -euo pipefail

SKILLS=(project-bootstrap project-adopt)
TARGET_DIRS=(.github/skills .claude/skills)

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mode="${1:-sync}"
status=0

for skill in "${SKILLS[@]}"; do
  source_dir="$root/.agents/skills/$skill"
  if [ ! -d "$source_dir" ]; then
    # Template-only skills (project-adopt) are deleted by the bootstrap in new projects.
    echo "Skipping $skill: not in .agents/skills"
    continue
  fi
  for target_dir in "${TARGET_DIRS[@]}"; do
    target="$root/$target_dir/$skill"
    if [ "$mode" = "--check" ]; then
      if ! diff -r "$source_dir" "$target" >/dev/null 2>&1; then
        echo "OUT OF SYNC: $target_dir/$skill differs from .agents/skills/$skill. Run: make sync-skills" >&2
        status=1
      fi
    else
      mkdir -p "$root/$target_dir"
      rm -rf "$target"
      cp -R "$source_dir" "$target"
      echo "Synced $target_dir/$skill"
    fi
  done
done
exit "$status"
