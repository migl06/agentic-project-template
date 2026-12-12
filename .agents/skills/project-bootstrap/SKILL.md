---
name: project-bootstrap
description: Interactive onboarding for a repository created from agentic-project-template. Use when the user starts a new project from this template, says "bootstrap", "set up this project" or "run SETUP", or when .template-meta.json shows bootstrap.completed = false. First checks whether the template review is older than 90 days, then interviews the user, fills README, ARCHITECTURE, AGENTS.md, Makefile, CI, Dependabot and the agent sandbox, and initializes Spec Kit, OpenSpec or BMAD-METHOD.
license: MIT
---

# Project bootstrap

Guided start for a project created from this template. Run the phases in order. Never skip phase 1.

## Ground rules

- Speak the user's language. Write repository files in English unless the user says otherwise.
- Ask at most 5 questions per message and offer a recommended default for each. Wait for the answers.
- Before you write files, install tools or touch GitHub, say what you will do and get a yes.
- Never push, merge, change GitHub settings, or open an issue or pull request on any repository without a yes for that exact action.
- Never read or print secrets (`.env`, tokens, key files).
- Commit locally: one logical change per commit, imperative subject of at most 72 characters. Follow `CONTRIBUTING.md`.
- Start with `git status`. If the tree is dirty, ask the user to commit or stash first.
- The CLI flags below were verified on 2026-12-09. If a flag fails, run `<cli> --help`, use the current flag and tell the user the template is out of date.
- Framework CLIs can write outside the repository (your home directory) and send telemetry. Use the project-scope and telemetry flags given in phase 5,
  and check `git status` afterwards. If a CLI wrote outside the repository, tell the user exactly what and where.

## Phase 1: Template freshness check (always first)

1. Run `python3 scripts/template_age.py`. Exit code 0 = fresh, 10 = last review older than 90 days, 11 = file missing or invalid.
2. Exit 0: tell the user the age in days and go to phase 2.
3. Exit 11: tell the user, offer to recreate `.template-meta.json` (schema: `schemas/template-meta.schema.json`), then go to phase 2.
4. Exit 10: warn the user before any project setup and ask: "The template was last reviewed on <date>, <n> days ago. Review it now?"
   If yes:
   1. Run `python3 scripts/quarterly_check.py` (set `GH_TOKEN="$(gh auth token)"` if rate-limited). It lists tracked upstream releases against the reviewed versions.
   2. Research what changed since `last_checked` and cite sources: GitHub Copilot agent features (custom instructions, agent skills, `copilot-setup-steps.yml`;
      https://docs.github.com/copilot), the AGENTS.md standard (https://github.com/agentsmd/agents.md), GitHub Actions (action versions, runner images,
      deprecations; https://github.blog/changelog/), GitHub Agentic Workflows (https://github.com/github/gh-aw), and the three SDD frameworks
      (https://github.com/github/spec-kit, https://github.com/Fission-AI/OpenSpec, https://github.com/bmad-code-org/BMAD-METHOD): release notes and CLI flag changes.
   3. Present concrete update proposals as a table: file, change, reason, risk. Wait for approval.
   4. Apply the approved proposals to this project.
   5. Ask how to record the review in the template repository named in `template.repo`:
      (a) a pull request that updates `last_checked` and the reviewed versions in `.template-meta.json` plus the approved changes,
      (b) an issue that lists the proposals, or (c) neither.
      Do it only after a yes, with `gh`: for (a) clone into a temp directory, branch, run `make ci`, commit, `gh pr create`; never push to its default branch and never merge.
      For (b) use `gh issue create --repo <template.repo> --label template-update`. If `gh` has no access, print the text for the user to post.
   6. Set `last_checked` in this project's `.template-meta.json` to today.
   If the user declines the review, continue and mention it in the final report.

## Phase 2: Interview

Ask in rounds. After the last round, summarize everything in one table and get a yes before writing files.

1. Purpose: What does the project do, in one sentence? Who uses it? What are 3 measurable success criteria? New code or an existing code base (path, language)?
2. Stack: Language and runtime version, frameworks, package manager, data store, deployment target, test framework. Which coding agents will work here (Claude Code, Copilot, Codex, Gemini CLI, Cursor, ...)?
3. Architecture constraints: Hosting, integrations and external APIs, data sensitivity and compliance (personal data?), scale, latency and offline needs, team size, open source or private.
4. Quality goals: Rank the top 3 of security, reliability, performance, maintainability, usability and accessibility, cost, observability. Give a measurable target for each.
   Also ask about CI strictness (coverage threshold, required checks) and versioning and release flow.

## Phase 3: Choose the spec-driven framework

Recommend one based on the answers, then ask. All three are MIT-licensed (BMAD-METHOD adds a trademark notice for its name).

| Option | Pick when | Flow |
| --- | --- | --- |
| GitHub Spec Kit (default for new projects) | New project or a new feature area; you want a full spec, plan, tasks, implement loop with a project constitution | `constitution`, then per feature: `specify`, `clarify`, `plan`, `checklist`, `tasks`, `analyze`, `implement`, `converge` |
| OpenSpec | Existing code, or a small and lean project; changes are described as delta specs | `explore`, `propose`, `apply`, `archive`; deltas as ADDED, MODIFIED, REMOVED requirements in `openspec/changes/` |
| BMAD-METHOD | Very large product and architecture efforts with many roles (product, architecture, UX, test) | The `bmad` agent coordinates; small changes go the fast lane, large ones get the full planning depth |
| None | Throwaway scripts and spikes | |

## Phase 4: Fill the project files

Work through the list, then run `make ci` and fix every failure at its cause.

1. `README.md`: replace the template text with the project README, using `references/readme-skeleton.md`.
2. `ARCHITECTURE.md`: fill all sections from the interview. Where the user did not decide yet, write the open question instead of inventing an answer.
3. `AGENTS.md`: replace every `TODO(bootstrap)`. Keep it under 120 lines, imperative and concrete. Keep the template's Security, Git and Boundaries rules; extend them, do not remove them.
4. `Makefile`: replace the `STACK_*` commands with the project's real lint, type check, test and build commands, including `STACK_BUILD` (the placeholder only prints a message). Keep the target names, `hygiene`, `ci` and `help`.
   Add `build` to the prerequisites of `ci` and give `ci.yml` a `build` job that `ci-gate` needs, unless the project has nothing to build; then say so in the final report.
   Without this, `make ci` checks the code but never the product build.
5. `.github/workflows/ci.yml`: replace the Python setup with the stack's toolchain. Keep the jobs `lint`, `typecheck`, `test`, `ci-gate`, the `merge_group` trigger,
   permissions, timeouts and concurrency. Pin every new action to a full commit SHA with a version comment (`gh api repos/<owner>/<repo>/git/ref/tags/<tag>`;
   dereference annotated tags). `make hygiene` needs Python, so keep a Python setup step.
6. `.github/workflows/codeql.yml`: replace the `TODO(bootstrap)` comment with one matrix entry per project language (`language` and `build-mode`; compiled languages need `autobuild` or `manual`).
   Until you do, CodeQL scans only the GitHub Actions files. `.github/workflows/copilot-setup-steps.yml`: install the stack's toolchain; keep exactly one job named
   `copilot-setup-steps`, `contents: read`, a timeout of at most 59 minutes, and no secrets.
7. `.github/dependabot.yml`: enable the project's package ecosystems, keep `github-actions` and the `/tools` pip block, delete unused blocks and the TODO.
8. `.github/instructions/`: adapt the `applyTo` glob of `tests.instructions.md` to the stack. Add one short file per language or area only if it adds a rule the agent would not guess.
9. `.github/CODEOWNERS`: replace `@migl06` with the responsible team and a deputy on each line (a solo maintainer lists themselves). Ask the user.
10. `CHANGELOG.md`: reset to `## [Unreleased]` with one entry "Initial project setup from agentic-project-template v<template.version>". Remove the template release links.
11. `SECURITY.md` and `CONTRIBUTING.md`: set the project name, supported versions and commands. `LICENSE`: ask for the license and holder (default: keep MIT).
12. `.gitignore` and `.env.example` for the stack, if it uses environment variables.

Commit this phase: "Fill project files from bootstrap interview".

## Phase 5: Initialize the framework

The working tree must be clean first (commit phase 4). Framework CLIs write agent folders and may touch `AGENTS.md`, `CLAUDE.md`,
`.github/copilot-instructions.md` and `.github/workflows/copilot-setup-steps.yml`. After the CLI finishes, read `git status` and `git diff`,
restore anything that overwrote a rule file or workflow, and keep `AGENTS.md` as the single source of truth. Then add the framework's command order
and directory to the "Spec-driven workflow" section of `AGENTS.md`. Run `make hygiene`; if it complains about generated files, add the framework's folders
(`.specify/`, `openspec/`, `_bmad/`) to the `ignore` list in `.yamllint.yml` instead of editing them.

Use the current CLI, fresh. Do not pipe remote install scripts into a shell; if `uv` or Node.js is missing, ask the user to install it.

**Spec Kit** (https://github.com/github/spec-kit; needs Python 3.11+ and `uv`):

```bash
uv tool install specify-cli
specify --version
specify init --here --force --non-interactive --integration <key>
```

`<key>` is the agent integration (`claude`, `copilot`, `codex`, `gemini`, ...; see `specify init --help`). For more than one agent, see `specify integration --help`.
In a verified run this wrote only `.specify/` and `.claude/skills/speckit-*` and changed no tracked file.
Invocation differs per agent (`/speckit.plan`, `/speckit-plan`, `$speckit-plan`): https://github.github.io/spec-kit/integrations/cli.html.
Give the user the first prompt, seeded from the quality goals: `constitution` once per project, then `specify` for the first feature.
Repeat `implement` and `converge` until convergence reports `Converged`.

**OpenSpec** (https://github.com/Fission-AI/OpenSpec; needs Node.js 22.20 or newer):

```bash
OPENSPEC_TELEMETRY=0 npx --yes @fission-ai/openspec@latest init --tools <ids> --scope project --no-copilot-cloud
```

`<ids>` is a comma-separated list such as `claude,github-copilot,codex` (full list in `openspec init --help`).
Always pass `--scope project`: the default scope is global and installs the skills into `~/.agents/skills` and `~/.claude/skills` for every project on the machine.
Even with project scope, OpenSpec records the project path in `~/.local/share/openspec/projects.json`; mention this to the user.
`--no-copilot-cloud` keeps this repository's `copilot-setup-steps.yml`; add OpenSpec to it by hand only if the user runs the Copilot cloud agent.
For existing code, ask the agent first to write baseline specs for the most important current behavior into `openspec/specs/`. Then: `/openspec-explore`,
`/openspec-propose <change-name>`, review `openspec/changes/<change-name>/`, `/openspec-apply-change`, `/openspec-archive-change`.

**BMAD-METHOD** (https://github.com/bmad-code-org/BMAD-METHOD; needs Node.js 22 or newer and `uv`):

```bash
npx bmad-method install --list-tools
npx bmad-method install -m method -t <tool-ids> -y --no-telemetry
```

Tool ids differ from the other CLIs (`claude-code`, not `claude`); take them from `--list-tools`.
Then start the agent and ask the `bmad` agent to run setup (`bmad setup`). Docs: https://docs.bmad-method.org/.

Record the choice in `.template-meta.json` (`bootstrap.sdd_framework`: `spec-kit`, `openspec`, `bmad-method` or `none`). Commit: "Initialize <framework>".

## Phase 6: Clean up and verify

1. Read `template_only_paths` in `.template-meta.json`, show the list and, after a yes, delete those files (`git rm -r`; this includes the `project-adopt` skill, which is only for retrofitting existing repositories). Offer to delete `SETUP.md` too. Remove the lines for `scripts/test_adopt.py` and `scripts/test_template_only.py` from `.github/CODEOWNERS` and from the critical paths list in `CONTRIBUTING.md`.
   Ask whether to keep `.github/agentic-workflows/` (an inactive example). Keep the project-bootstrap skill so the bootstrap can be re-run; mention that the user can delete it.
2. Set `bootstrap.completed` to true and `bootstrap.completed_at` to today in `.template-meta.json`.
3. Run `make ci` and `make check-skills`. Run `grep -rn "TODO(bootstrap)" . --exclude-dir=.git --exclude-dir=.tools --exclude-dir=skills`. Both must come back clean.
4. Commit: "Complete bootstrap from agentic-project-template v<template.version>". Do not push.

## Phase 7: GitHub hand-off

Offer to apply the repository governance with `scripts/apply-github-settings.sh --dry-run`, then for real after a yes (needs admin rights on the new repository).
Point to `docs/github-settings.md` for the steps that cannot be automated. The ruleset requires the `ci-gate` check, so CI must have run once on the default branch.

### Probe pull request

A green template is not proof that this repository blocks bad merges. After the ruleset is applied, offer a harmless probe and run it only after a yes for that exact action:

1. Branch `probe/branch-protection` from the default branch, add one file `probe.txt` with the text "branch protection probe", push, and open a pull request with `gh pr create`.
2. Read the state with `gh pr view <n> --json mergeStateStatus,reviewDecision`. Without an independent approval it must be `BLOCKED` (review required). Never attempt the merge, never use `--admin`.
3. Check that the required check is in place: `gh api repos/<owner>/<repo>/rules/branches/<default-branch> --jq '.[] | select(.type=="required_status_checks") | .parameters.required_status_checks[].context'` must list `ci-gate`.
4. Close the pull request and delete the branch: `gh pr close <n> --delete-branch`. Record the result (blocked or not, and the reason) for the final report.

If the probe is not blocked, say so first in the final report and do not call the repository protected.

## Final report

Summarize in under 20 lines: what was filled, which framework was initialized and its first prompt, commits made (not pushed), what is left manual, and
whether the template review happened. Also list:

- which settings from `docs/github-settings.md` were applied and which are still manual,
- the CodeQL languages and the real build and test commands now in the `Makefile`,
- the probe pull request result, or that it was skipped.
