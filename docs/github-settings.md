# GitHub settings

`scripts/apply-github-settings.sh` applies what the GitHub API allows. Everything else is a manual step below.

```bash
scripts/apply-github-settings.sh --dry-run                  # show every change first
scripts/apply-github-settings.sh --skip-ruleset             # everything except the ruleset (add --mark-template in the template repository)
scripts/apply-github-settings.sh                            # then the ruleset (solo profile), which blocks direct pushes to the default branch
scripts/apply-github-settings.sh --profile team             # the same with the team profile: no bypass actor
```

Pick the [profile](#profiles-solo-and-team) before you apply the ruleset.

Run it after the first push, once CI has run on `main`: the ruleset requires the `ci-gate` check, and a check that has never reported cannot be selected.
Apply the ruleset last. From then on, every change to `main` needs a pull request.

## Automated by the script

| Setting | Value | Why |
| --- | --- | --- |
| Ruleset `main-protection` on the default branch | Pull request required; 1 approval; stale approvals dismissed on push; approval of the latest push required; code owner review required; threads resolved; required check `ci-gate` from GitHub Actions on an up-to-date branch; CodeQL results (high or higher) block; Copilot code review requested on every push (advisory); no force push; no deletion; linear history; squash or rebase only | No direct pushes and no self-merge, by humans or agents |
| Ruleset bypass | Solo: repository admins, **only through a pull request**. Team: nobody | See "Profiles" and "Bypass" below |
| Secret scanning and push protection | enabled | Block leaked credentials before they land |
| Dependabot alerts and security updates | enabled | CVE fixes arrive as pull requests |
| Private vulnerability reporting | enabled | The channel `SECURITY.md` points to |
| Code scanning | CodeQL through `.github/workflows/codeql.yml`; default setup turned off | The workflow travels with the template; both modes together conflict |
| Actions token | read-only by default; Actions cannot approve pull requests | An agent job cannot approve its own work |
| Allowed actions | GitHub-owned only; full commit SHA pinning required | Supply-chain control |
| Fork pull requests | Approval required from every outside contributor | No free compute or secrets for strangers |
| Merge options | squash and rebase; merged branches deleted; no wiki or projects | Linear, tidy history |
| Labels | the kind, difficulty and topic labels of "Issue labels" in `AGENTS.md` | Say what an issue is and who can take it; used by issue forms and workflows |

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

## Profiles: solo and team

"Agents must not merge" is a rule in `AGENTS.md`, not a permission boundary. The boundary is the ruleset and the token an agent holds. There are two ruleset profiles.
Both have the same rules; they differ only in `bypass_actors`, and a policy test keeps them in step.

| | solo (default) | team |
| --- | --- | --- |
| Ruleset file | `scripts/ruleset-main.json` | `scripts/ruleset-main-team.json` |
| Bypass | Repository admins, only through a pull request | None |
| Merge | One approval and a code owner review for critical paths. The maintainer merges their own pull request through the bypass | One approval from a person who did not push the last commit, and a code owner for critical paths. Nobody merges around it |
| Use it when | One maintainer works on the repository | Two or more people with write access, or any repository that agents write to for several people |

Switch with `scripts/apply-github-settings.sh --profile team` (or `solo`). Both files use the ruleset name `main-protection`, so the script updates the existing ruleset in place.

Before you switch to **team**, make sure a second person with write access can approve, and a deputy exists for every code owner. With one maintainer the team profile blocks every merge.
"One independent approval" is enforced by `require_last_push_approval` (the approver must not have pushed the last commit) together with GitHub's rule that an author never approves their own pull request.
Copilot, GitHub Actions and other bots cannot approve here (see the Actions setting above and the Copilot note under "Manual or plan-dependent").

No regular bypass does not mean no emergency access: a repository admin can still edit or disable the ruleset in Settings, and the audit log shows it.
Do that only for an outage, and re-apply the script afterwards.

## Agent permissions

Grant each agent the least access it needs. These rules hold in both profiles.

- **Agents never run with a personal admin token.** Give each agent a fine-grained token, or a GitHub App installation token, limited to this repository:
  Metadata read, Contents read and write, Pull requests read and write, Issues read and write. No Administration, no Secrets, no Workflows
  (add Workflows only for a task that edits `.github/workflows/`, and remove it afterwards).
- No agent approves or merges. A token with Contents write can still push, but the ruleset blocks the default branch.
- No production secrets in an agent's environment (see `copilot-setup-steps.yml`).

| Agent | Reads | Writes | Pull requests | Secrets it can reach |
| --- | --- | --- | --- | --- |
| Copilot cloud agent | The repository, plus what its firewall allowlist permits | Only branches named `copilot/...`; GitHub blocks pushes to the default branch | Yes. Its workflow runs wait until a person with write access approves them; keep that default | Only the secrets and variables added for the agent (environment `copilot`, or "Agents" secrets in newer settings). No Actions secrets |
| Claude Code | The clone or worktree it runs in; unless sandboxed, everything its OS account can read, so run it under an account without production credentials | One feature branch in one worktree, never the default branch | Yes, with `gh` and the scoped token above | The scoped token only. Do not export other tokens or load `.env` files into its shell |
| Codex (CLI or cloud) | The clone it runs in. In the cloud: only repositories you connected | One feature branch, never the default branch | Yes, with the scoped token or a GitHub connection limited to this repository | The scoped token, plus secrets you put into its cloud environment. No production secrets |
| Gemini CLI | The clone or worktree it runs in; unless sandboxed, everything its OS account can read | One feature branch in one worktree, never the default branch | Yes, with `gh` and the scoped token above | The scoped token only. Do not export other tokens or load `.env` files into its shell |

The Copilot row follows GitHub's [risks and mitigations](https://docs.github.com/en/copilot/concepts/agents/cloud-agent/risks-and-mitigations) for the cloud agent.
Check it again when you review the template: the other rows are limits you set, not behavior the vendor enforces.

## Bypass

A repository with one maintainer cannot satisfy "1 approval and a code owner review" on its own pull requests: the author cannot approve their own pull request.
The **solo** ruleset therefore lets repository admins bypass the rules **only when merging a pull request** (`bypass_mode: pull_request`); direct pushes stay blocked.
This is the weakest point of the solo setup: anyone who holds admin credentials, including an agent that runs with your personal token, can merge. `AGENTS.md`
forbids it, but a rule file is not a technical barrier. Mitigations: run agents with a token that has no admin rights (see "Agent permissions"), and switch to the
**team** profile as soon as a second maintainer exists.

## Verify

```bash
gh api repos/OWNER/REPO --jq '{template: .is_template, security: .security_and_analysis}'
gh api repos/OWNER/REPO/rulesets --jq '.[] | {name, enforcement}'
gh api repos/OWNER/REPO/actions/permissions
gh api repos/OWNER/REPO/actions/permissions/workflow
gh api repos/OWNER/REPO/vulnerability-alerts -i | head -n 1   # 204 means enabled
```
