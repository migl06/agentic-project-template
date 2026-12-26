# Contributing

## Workflow

1. Open an issue first for anything beyond a typo. Use the **Agent task** form for work an agent or a person can pick up, or **Bug report**.
   Give it one kind and one difficulty label ("Issue labels" in [AGENTS.md](AGENTS.md)).
2. Branch from `main`. One logical change per branch.
3. Run `make setup` once, then `make ci` before every commit. CI runs the same targets.
4. Open a pull request. Fill in the template. Who reviews: see [Review and critical paths](#review-and-critical-paths).
5. Squash or rebase merge; history stays linear.

## Review and critical paths

Ordinary code needs one independent human reviewer; critical paths need a responsible team with a deputy.

- Independent means: not the author and not the person who pushed the last commit. The repository ruleset enforces it.
- A responsible team with a deputy means that the [CODEOWNERS](.github/CODEOWNERS) entry names a team and a deputy who can approve when the team is away.
  A solo maintainer is both.
- AI review (for example Copilot) is advisory and never counts as a review.

Critical paths. Each has a CODEOWNERS entry, and a policy test keeps this list and CODEOWNERS in step:

- `.github/`: workflows, issue forms, CODEOWNERS, Dependabot, agent skills and instructions
- `.agents/`
- `.claude/`
- `AGENTS.md`
- `CLAUDE.md`
- `GEMINI.md`
- `SECURITY.md`
- `Makefile`
- `tools/`
- `scripts/ruleset-main.json`
- `scripts/ruleset-main-team.json`
- `scripts/apply-github-settings.sh`
- `scripts/test_policy.py`: the policy tests that enforce the security rules
- `scripts/test_adopt.py`
- `scripts/test_template_only.py`
- `.template-meta.json`

## Commits and pull requests

- English, imperative subject of at most 72 characters ("Add retry to the upload client"). Add a body only when the reason is not obvious.
- An architecture change, a new dependency or an API or schema change adds one decision record in `docs/decisions/` in the same pull request
  ([how](docs/decisions/README.md)). CI fails a change to `ARCHITECTURE.md` without one.
- Keep pull requests small and focused. Update tests, docs and `CHANGELOG.md` (under `[Unreleased]`) in the same pull request.

## Working with AI agents

- Agents follow [AGENTS.md](AGENTS.md). It is the only place for agent rules.
- Agents open pull requests; they do not push to `main`, approve or merge. AI review (for example Copilot) is advisory only.
- Open the pull request as a draft and mark it ready only when it is reviewable. The ruleset requests a Copilot review on every push to a non-draft pull request, so early pushes cost review time. Token-saving rules: "Token use" in [AGENTS.md](AGENTS.md).
- AI tools are never named as author or co-author. You are responsible for every line you submit, whoever wrote it.

## Several people and agents

The Agent task form asks for the responsible person and writing agent, the write area and the dependencies. The rules agents follow are in "Work assignment" in [AGENTS.md](AGENTS.md).

Status board (a GitHub Project with a `Status` field). Each active issue shows the responsible person, the next step and the blocker.

| Status | Meaning |
| --- | --- |
| `Ready` | Described and unassigned or waiting to start |
| `In progress` | Assigned, with a branch; set by the agent before the first edit |
| `Review` | Pull request open; moves here automatically through `Closes #N` (Project workflow) |
| `Done` | The human merge closed the issue |
| `Blocked` | The agent or person waits for a decision; the issue holds one question and says who decides |

- Takeover: another person takes an issue over only after a visible handoff comment from the current one.
- Stale claim: an `In progress` issue with no commit or PR activity for 24 hours is flagged as stale. The responsible person releases it or says why it stays.
- Token: an agent updates issues and pull requests with a token scoped to those, never a personal admin token ([agent permissions](docs/github-settings.md#agent-permissions)).
- No merge queue yet. Add one only when several finished PRs regularly compete for integration; `ci.yml` already supports `merge_group`.

### Shared interfaces

Two agents on separate branches can both pass CI and still disagree, for example `customer_id` against `customerId`. Shared APIs, database schemas, migrations and lockfiles therefore have one owner before parallel work starts.

1. Before work touches a shared API, schema, migration or lockfile, the issue names one owner for it. Only the owner changes it; others ask the owner.
2. The owner agrees the contract first: one example plus one test, merged or linked in the issue. Both sides start in parallel only after that.
3. The `Dependencies` field of every dependent issue links the contract.
4. Before starting any task, check for an open issue or branch for the same change.

## Specifications

If the project uses a spec-driven framework (see "Spec-driven workflow" in `AGENTS.md`), a non-trivial change starts with a spec,
and the spec changes in the same pull request as the code.

## Reporting security issues

Do not use public issues. See [SECURITY.md](SECURITY.md).
