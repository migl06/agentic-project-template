# agentic-project-template

A GitHub template repository for new software projects. It gives you a clean, secure engineering baseline and a guided
path from first idea to finished code with AI coding agents.

[![CI](https://github.com/migl06/agentic-project-template/actions/workflows/ci.yml/badge.svg)](https://github.com/migl06/agentic-project-template/actions/workflows/ci.yml)
[![CodeQL](https://github.com/migl06/agentic-project-template/actions/workflows/codeql.yml/badge.svg)](https://github.com/migl06/agentic-project-template/actions/workflows/codeql.yml)

## Use it

1. Click **Use this template** on GitHub, or run `gh repo create <name> --template migl06/agentic-project-template --clone`.
2. Open the new repository in your coding agent and run the `project-bootstrap` skill (see [SETUP.md](SETUP.md)).
3. Answer the questions. The agent fills in the project files, sets up CI, and initializes a spec-driven framework.

## What you get

| Area | Contents |
| --- | --- |
| Agent rules | [AGENTS.md](AGENTS.md) as the single source of truth, thin pointers in `CLAUDE.md`, `GEMINI.md` and [.github/copilot-instructions.md](.github/copilot-instructions.md), a path-specific example in [.github/instructions/](.github/instructions/) |
| Guided start | The [project-bootstrap skill](.agents/skills/project-bootstrap/SKILL.md): freshness check, interview, file generation, framework setup |
| Spec-driven development | Initializes [GitHub Spec Kit](https://github.com/github/spec-kit) (default), [OpenSpec](https://github.com/Fission-AI/OpenSpec) or [BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) through their current CLIs |
| CI | One [Makefile](Makefile) for local and CI runs; lint, type check and test jobs behind a single `ci-gate`; `merge_group` support; CodeQL |
| Agent sandbox | [copilot-setup-steps.yml](.github/workflows/copilot-setup-steps.yml): one job, read-only token, fixed timeout |
| Agentic workflows | A read-only [example with safe outputs](.github/agentic-workflows/README.md) |
| Collaboration | Issue forms for agent tasks and bugs, a pull request template, [CODEOWNERS](.github/CODEOWNERS), [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), a [Keep a Changelog](CHANGELOG.md) |
| Dependencies | [Dependabot](.github/dependabot.yml) for Actions and tooling, with a copy-paste template for your package ecosystem |
| Governance | A repository ruleset for `main` and security settings, applied by a [script](scripts/apply-github-settings.sh) with a [checklist](docs/github-settings.md) for the rest |
| Upkeep | A quarterly, read-only workflow that checks upstream releases and opens one short issue when something changed |

## Security defaults

- Every workflow sets minimal `permissions`, a `timeout-minutes` and a `concurrency` group. Actions are pinned to full commit SHAs.
- No `pull_request_target`, no secrets in agent jobs, no secrets reachable from fork pull requests.
- AI review is advisory only. It cannot approve or merge; humans own both.
- `scripts/test_policy.py` enforces these rules in CI, so they cannot erode quietly.

## Requirements

`git`, `make`, Python 3.11 or newer (for the lint tooling), and the GitHub CLI for the settings script.
`make setup` installs pinned linters into `.tools/`; nothing is installed globally.

## Develop the template

```bash
make setup   # pinned linters into .tools/
make ci      # lint, type check, test (the same targets CI runs)
```

The skill exists in `.agents/skills/` (canonical), `.github/skills/` and `.claude/skills/`. After editing it, run `make sync-skills`.
Review cadence: [SETUP.md](SETUP.md#keep-the-template-current).

## License

[MIT](LICENSE)
