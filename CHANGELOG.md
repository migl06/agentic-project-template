# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Issue labels: every issue gets one kind (`bug`, `enhancement`, `documentation`, `maintenance`, `dependencies`, `question`) and one
  `difficulty: 1` to `5`, plus `needs-human` where it applies. Rules in `AGENTS.md`; `scripts/apply-github-settings.sh` creates the labels.
- `make lint`, `make typecheck` and `make test` print only the failing lines, some context and the tail (`scripts/trim_log.py`) and keep
  the full output in `.tools/logs/<target>.log`, so long logs do not fill an agent's context. CI and `TRIM_LOGS=0` print everything.
- Decision records in `docs/decisions/` (README and template) and a CI job `decisions` (`make check-decisions`) that fails a pull request
  changing `ARCHITECTURE.md` without adding or changing a record. It skips until the bootstrap is completed.
- `project-adopt` skill and `scripts/adopt.py` to bring an existing repository onto the template standards: dry run by default,
  creates only missing files, never overwrites, refuses a dirty working tree. Includes a Makefile wrapper and a CI audit checklist.
- Team permission profile: `scripts/apply-github-settings.sh --profile team` applies `scripts/ruleset-main-team.json` (same rules, no bypass actor, one independent
  approval). `docs/github-settings.md` describes both profiles and what each agent type (Copilot, Claude Code, Codex, Gemini CLI) may read, write and reach.
  The solo profile is unchanged and stays the default.
- Work-assignment protocol: the Agent task form asks for responsible person and writing agent, write area and dependencies; `AGENTS.md` has a short
  "Work assignment" section (one writer per issue, issue lifecycle, stop and ask when leaving the write area); `CONTRIBUTING.md` documents the status board, handoff and stale claims.
- Shared-interface procedure: one named owner per API, schema, migration or lockfile, and a contract (one example plus one test) before parallel work starts. Stated in `AGENTS.md` and `CONTRIBUTING.md`.
- Token-saving rules: a "Token use" section in `AGENTS.md` (start context, handoff notes only on block, handoff or review, checks as scripts) and a draft-PR rule in `CONTRIBUTING.md` and the pull request template.
- `project-bootstrap` now sets a real build (added to `make ci` and CI), adds the project's languages to CodeQL, runs a probe pull request that must be blocked without an independent approval, and lists applied and manual GitHub settings in the final report.
- `docs/intentic-evaluation.md` (desk review, run still open), `docs/team-pilot.md` (pilot checklist and log) and decision record 0001 (proposed: no shared memory or path locks yet).

### Changed

- AI tools are no longer named in commits or pull requests; the "AI assistance" section of the pull request template is gone.
- README intro and `SETUP.md` say that the template covers existing projects too (`project-adopt` skill).
- One review rule in `AGENTS.md`, `CONTRIBUTING.md` and `CODEOWNERS`: ordinary code needs one independent human reviewer, critical paths need a responsible team
  with a deputy. `CONTRIBUTING.md` lists the critical paths, the policy tests are among them, and a test keeps that list and `CODEOWNERS` in step.

## [1.0.0] - 2026-12-09

### Added

- Agent rule files: `AGENTS.md` as the single source of truth, pointers in `CLAUDE.md`, `GEMINI.md` and `.github/copilot-instructions.md`,
  and a path-specific example in `.github/instructions/`.
- `project-bootstrap` skill with a 90-day template freshness check, an interview, file generation, and setup of
  GitHub Spec Kit, OpenSpec or BMAD-METHOD.
- Base CI (lint, type check, test, `ci-gate`, `merge_group`), CodeQL, a Copilot cloud agent sandbox, and a quarterly read-only template check.
- Issue forms for agent tasks and bugs, a pull request template, CODEOWNERS, Dependabot configuration, a read-only agentic workflow example.
- Repository ruleset and a settings script, with a checklist for steps that cannot be automated.
- `CONTRIBUTING.md`, `SECURITY.md`, `ARCHITECTURE.md` placeholders, and policy tests that enforce the security rules in CI.

[Unreleased]: https://github.com/migl06/agentic-project-template/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/migl06/agentic-project-template/releases/tag/v1.0.0
