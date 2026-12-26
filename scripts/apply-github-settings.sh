#!/usr/bin/env bash
# Apply repository governance and security settings with the GitHub CLI. Idempotent.
# Needs admin rights on the repository and `gh auth login` with the `repo` scope.
# Usage: scripts/apply-github-settings.sh [--repo OWNER/NAME] [--profile solo|team] [--mark-template] [--skip-ruleset] [--dry-run]
#   --repo           target repository (default: the repository of the current directory)
#   --profile        solo (default): repository admins may bypass the ruleset, only through a pull request
#                    team: no bypass actor, every pull request needs one independent human approval
#   --mark-template  also mark the repository as a GitHub template repository
#   --skip-ruleset   apply everything except the branch ruleset (apply that last, it blocks direct pushes)
#   --dry-run        print every change without applying it
# Steps that need a plan or feature the account does not have are reported as FAILED and listed
# in docs/github-settings.md as manual steps. The script exits 1 if any step failed.
set -euo pipefail

repo=""
profile="solo"
mark_template=false
skip_ruleset=false
dry_run=false
failures=()

while [ $# -gt 0 ]; do
  case "$1" in
    --repo) repo="${2:?--repo needs OWNER/NAME}"; shift 2 ;;
    --profile) profile="${2:?--profile needs solo or team}"; shift 2 ;;
    --mark-template) mark_template=true; shift ;;
    --skip-ruleset) skip_ruleset=true; shift ;;
    --dry-run) dry_run=true; shift ;;
    -h | --help) sed -n '2,/^[^#]/{/^#/p;}' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

case "$profile" in
  solo) ruleset_basename="ruleset-main.json" ;;
  team) ruleset_basename="ruleset-main-team.json" ;;
  *) echo "Unknown profile: $profile (use solo or team)" >&2; exit 2 ;;
esac

command -v gh >/dev/null 2>&1 || { echo "The GitHub CLI (gh) is required." >&2; exit 2; }
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
repo="${repo:-$(gh repo view --json nameWithOwner --jq .nameWithOwner)}"
echo "Repository: $repo$($dry_run && echo ' (dry run)')"
echo "Profile:    $profile"

# step "description" command...
step() {
  local description="$1" output
  shift
  if $dry_run; then
    printf 'DRY-RUN  %s\n         %s\n' "$description" "$*"
    return 0
  fi
  if output="$("$@" 2>&1)"; then
    printf 'OK       %s\n' "$description"
  else
    printf 'FAILED   %s\n         %s\n' "$description" "$(printf '%s' "$output" | head -n 3)"
    failures+=("$description")
  fi
}

api() { gh api --silent "$@"; }

# --- Repository ------------------------------------------------------------
repo_args=(-F delete_branch_on_merge=true -F allow_squash_merge=true -F allow_rebase_merge=true
  -F allow_merge_commit=false -F allow_auto_merge=false -F allow_update_branch=true
  -F has_wiki=false -F has_projects=false)
if $mark_template; then repo_args+=(-F is_template=true); fi
step "Repository: squash/rebase only, delete merged branches, no wiki or projects" \
  api -X PATCH "repos/$repo" "${repo_args[@]}"

# --- Security features -----------------------------------------------------
step "Secret scanning and push protection" \
  api -X PATCH "repos/$repo" \
  -f 'security_and_analysis[secret_scanning][status]=enabled' \
  -f 'security_and_analysis[secret_scanning_push_protection][status]=enabled'
step "Dependabot alerts" api -X PUT "repos/$repo/vulnerability-alerts"
step "Dependabot security updates" api -X PUT "repos/$repo/automated-security-fixes"
step "Private vulnerability reporting" api -X PUT "repos/$repo/private-vulnerability-reporting"

# CodeQL runs from .github/workflows/codeql.yml (advanced setup). Default setup must stay off,
# otherwise GitHub rejects the results of one of the two.
default_setup_state="$(gh api "repos/$repo/code-scanning/default-setup" --jq .state 2>/dev/null || echo unknown)"
if [ "$default_setup_state" = "configured" ]; then
  step "Code scanning: turn off default setup (the workflow file is used instead)" \
    api -X PATCH "repos/$repo/code-scanning/default-setup" -f state=not-configured
else
  echo "OK       Code scanning: default setup is off (state: $default_setup_state); CodeQL runs from codeql.yml"
fi

# --- GitHub Actions --------------------------------------------------------
step "Actions: read-only default token, Actions cannot approve pull requests" \
  api -X PUT "repos/$repo/actions/permissions/workflow" \
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
step "Actions: only GitHub-owned actions, pinned to a full commit SHA" \
  api -X PUT "repos/$repo/actions/permissions" \
  -F enabled=true -f allowed_actions=selected -F sha_pinning_required=true
step "Actions: allow GitHub-owned actions" \
  api -X PUT "repos/$repo/actions/permissions/selected-actions" \
  -F github_owned_allowed=true -F verified_allowed=false
step "Actions: require approval to run workflows from every outside contributor" \
  api -X PUT "repos/$repo/actions/permissions/fork-pr-contributor-approval" \
  -f approval_policy=all_external_contributors

# --- Labels used by the issue forms and workflows --------------------------
for label in "bug|D73A4A|Something does not work" \
  "enhancement|A2EEEF|New feature or improvement" \
  "documentation|0075CA|Only docs, texts or pictures" \
  "maintenance|C5DEF5|CI, build, tooling, refactoring, releases" \
  "dependencies|0366D6|Updates of packages and actions" \
  "question|D876E3|Decision or research before code" \
  "difficulty: 1|C2E0C6|Mechanical, any agent" \
  "difficulty: 2|BFDADC|Small and clearly specified, any agent" \
  "difficulty: 3|FEF2C0|Medium, mid-tier model or stronger" \
  "difficulty: 4|F9D0C4|Hard, strongest model" \
  "difficulty: 5|E99695|Open question, direction confirmed by a human first" \
  "needs-human|D93F0B|The rest needs a person" \
  "agent-task|0E8A16|Well-scoped task for a coding agent" \
  "template-update|0E8A16|Quarterly template review"; do
  IFS='|' read -r name color description <<<"$label"
  step "Label: $name" gh label create "$name" --repo "$repo" --color "$color" --description "$description" --force
done

# --- Repository ruleset ----------------------------------------------------
if $skip_ruleset; then
  echo "SKIPPED  Ruleset (--skip-ruleset)"
else
  ruleset_file="$root/scripts/$ruleset_basename"
  ruleset_name="main-protection" # must equal "name" in both ruleset files (checked by scripts/test_policy.py)
  existing_id="$(gh api "repos/$repo/rulesets" --jq ".[] | select(.name == \"$ruleset_name\") | .id" 2>/dev/null || true)"
  if [ -n "$existing_id" ]; then
    step "Ruleset '$ruleset_name': update (id $existing_id)" \
      api -X PUT "repos/$repo/rulesets/$existing_id" --input "$ruleset_file"
  else
    step "Ruleset '$ruleset_name': create" \
      api -X POST "repos/$repo/rulesets" --input "$ruleset_file"
  fi
fi

if [ "$profile" = "team" ] && ! $skip_ruleset; then
  echo
  echo "Team profile: nobody bypasses the ruleset. Make sure a second person with write access can approve pull requests."
fi

echo
if [ "${#failures[@]}" -gt 0 ]; then
  echo "${#failures[@]} step(s) failed. Set them by hand: see docs/github-settings.md" >&2
  printf ' - %s\n' "${failures[@]}" >&2
  exit 1
fi
echo "Done. Verify with the commands in docs/github-settings.md."
