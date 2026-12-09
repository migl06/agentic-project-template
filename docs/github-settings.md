# GitHub settings

`scripts/apply-github-settings.sh` applies what the GitHub API allows. Everything else is a manual step below.

```bash
scripts/apply-github-settings.sh --dry-run                  # show every change first
scripts/apply-github-settings.sh --skip-ruleset             # everything except the ruleset (add --mark-template in the template repository)
scripts/apply-github-settings.sh                            # then the ruleset, which blocks direct pushes to the default branch
```

Run it after the first push, once CI has run on `main`: the ruleset requires the `ci-gate` check, and a check that has never reported cannot be selected.
Apply the ruleset last. From then on, every change to `main` needs a pull request.

## Automated by the script

| Setting | Value | Why |
| --- | --- | --- |
| Ruleset `main-protection` on the default branch | Pull request required; 1 approval; stale approvals dismissed on push; approval of the latest push required; code owner review required; threads resolved; required check `ci-gate` from GitHub Actions on an up-to-date branch; CodeQL results (high or higher) block; Copilot code review requested on every push (advisory); no force push; no deletion; linear history; squash or rebase only | No direct pushes and no self-merge, by humans or agents |
| Ruleset bypass | Repository admins, **only through a pull request** | See "Bypass" below |
| Secret scanning and push protection | enabled | Block leaked credentials before they land |
| Dependabot alerts and security updates | enabled | CVE fixes arrive as pull requests |
| Private vulnerability reporting | enabled | The channel `SECURITY.md` points to |
| Code scanning | CodeQL through `.github/workflows/codeql.yml`; default setup turned off | The workflow travels with the template; both modes together conflict |
| Actions token | read-only by default; Actions cannot approve pull requests | An agent job cannot approve its own work |
| Allowed actions | GitHub-owned only; full commit SHA pinning required | Supply-chain control |
| Fork pull requests | Approval required from every outside contributor | No free compute or secrets for strangers |
| Merge options | squash and rebase; merged branches deleted; no wiki or projects | Linear, tidy history |
| Labels | `agent-task`, `bug`, `template-update`, `dependencies` | Used by issue forms and workflows |

## Manual or plan-dependent

| Setting | Where | Note |
| --- | --- | --- |
| Merge queue | Ruleset, "Require merge queue" | Only for repositories owned by an organization (public), or Enterprise Cloud (private). `ci.yml` already listens to `merge_group`, so enabling it later needs no workflow change. |
| Copilot code review | The ruleset already requests it. Check Settings, Copilot, Code review | Takes effect only where your Copilot plan includes code review. Copilot only leaves comments; it never approves or merges. Do not add it, or any bot, as a required reviewer or bypass actor. |
| Copilot cloud agent environment | Settings, Environments, create `copilot` | Store agent credentials here only. No production secrets. Review the agent firewall allowlist. |
| Secret scanning, push protection, code scanning in a **private** repository | Settings, Advanced Security | Free for public repositories only. Private repositories need GitHub Secret Protection and Code Security. The script reports FAILED there. |
| Signed commits | Ruleset, "Require signed commits" | Optional. Turn it on if every contributor signs. |
| Tag protection | A second ruleset targeting tags `v*` | Optional. Prevents deleting or moving release tags. |
| Two-factor authentication | Account settings | Require it for every maintainer; organizations can enforce it. |
| Pages, Discussions, Sponsors | Settings, Features | Off by default here; enable only if used. |

## Bypass

A repository with one maintainer cannot satisfy "1 approval and a code owner review" on its own pull requests: the author cannot approve their own pull request.
The ruleset therefore lets repository admins bypass the rules **only when merging a pull request** (`bypass_mode: pull_request`); direct pushes stay blocked.
This is the weakest point of the setup: anyone who holds admin credentials, including an agent that runs with your personal token, can merge. `AGENTS.md`
forbids it, but a rule file is not a technical barrier. Mitigations: run agents with a token that has no admin rights, and remove the bypass entry
(`bypass_actors` in `scripts/ruleset-main.json`, then re-run the script) as soon as a second maintainer exists.

## Verify

```bash
gh api repos/OWNER/REPO --jq '{template: .is_template, security: .security_and_analysis}'
gh api repos/OWNER/REPO/rulesets --jq '.[] | {name, enforcement}'
gh api repos/OWNER/REPO/actions/permissions
gh api repos/OWNER/REPO/actions/permissions/workflow
gh api repos/OWNER/REPO/vulnerability-alerts -i | head -n 1   # 204 means enabled
```
