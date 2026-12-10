---
name: project-adopt
description: Bring an EXISTING repository onto the agentic-project-template standards without overwriting anything. Use when the user wants to adopt, retrofit or apply the template to a project that already has code ("bestehendes Projekt", "adopt", "retrofit", "apply the template here"). Adds agent rules, issue forms, CODEOWNERS, security files and a spec-driven framework, merges existing agent files into AGENTS.md, audits CI. For a brand-new project use project-bootstrap instead.
license: MIT
---

# Project adopt

Retrofit the template's standards into a repository that already has code, history and conventions.
The project's existing files and habits win. You add, you merge, you propose; you never overwrite or delete without a yes.

## Ground rules

- Speak the user's language. Write repository files in English unless the project already uses another language.
- At most 5 questions per message, each with a recommended default.
- Work on a new branch `chore/adopt-agentic-template`. Commit locally, one logical change per commit, following the project's own commit style (`git log`, `CONTRIBUTING.md`). Do not push, merge, or change GitHub settings without a yes for that exact action.
- Never read or print secrets. Never run a command you did not understand first.
- Framework CLIs can write outside the repository and send telemetry. Use the safety flags in the bootstrap skill (phase 5) and check `git status` afterwards.

## Phase 1: Get the template and check its freshness

1. Use the template checkout this skill came from, or clone it outside the project: `TEMPLATE="$(mktemp -d)" && git clone --depth 1 https://github.com/migl06/agentic-project-template "$TEMPLATE"`.
   If the user uses a fork, ask for its URL.
   This skill's own files are in `$TEMPLATE/.agents/skills/project-adopt/`; the reference files named below are in its `references` subfolder.
2. Run `python3 "$TEMPLATE/scripts/template_age.py" --meta "$TEMPLATE/.template-meta.json"`. Exit 10 means the last review is older than 90 days.
   Then do step 4 of phase 1 in `$TEMPLATE/.agents/skills/project-bootstrap/SKILL.md` (warn, review with the user's approval, record the review in the template repository).
   Skip its last sub-step: this project has no `.template-meta.json` to update.

## Phase 2: Survey the project (read-only)

Take a baseline before you change anything, and show the user one short table.

1. `git status` must be clean; if not, ask to commit or stash. Create the branch `chore/adopt-agentic-template`.
2. Detect: languages and package managers, how the project is built, linted and tested (`Makefile`, `justfile`, `package.json` scripts, CI files), README, license, tests, existing specs or ADRs, default branch, remote, public or private.
3. Existing agent files: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/`, `.windsurfrules`, `.github/copilot-instructions.md`, `CONVENTIONS.md`.
4. Existing governance: `.github/workflows/`, `.github/dependabot.yml`, `CODEOWNERS`, branch protection (`gh api repos/<owner>/<repo>/rulesets`, `.../branches/<default>/protection`), collaborators.
5. Run the project's own tests and linters once and record the result. This is the baseline: the adoption must not make it worse.

## Phase 3: Interview

1. Which coding agents work here (Claude Code, Copilot, Codex, Gemini CLI, OpenCode, Cursor, ...)?
2. Who owns the critical paths (the CODEOWNERS handle: `@user` or `@org/team`)?
3. What must not be touched (generated code, vendored folders, release scripts)?
4. What have agents got wrong in this repository so far? These become "Known pitfalls".
5. Spec-driven framework. Default for existing code: OpenSpec. Spec Kit for a new feature area, BMAD-METHOD for very large efforts, or none.
   Explain that the template's decision table is in phase 3 of the bootstrap skill.

## Phase 4: Add the missing files

1. Dry run: `python3 "$TEMPLATE/scripts/adopt.py" --target . --template "$TEMPLATE" --owner <handle>`.
   It lists, per group (`agent-rules`, `collaboration`, `automation`, `governance`), what it would ADD, what is already SAME, and what is a CONFLICT. Show the result and let the user drop groups with `--groups`.
2. After a yes: the same command with `--apply`. It creates only missing files, never overwrites, and refuses a dirty tree. Commit: "Add agentic template files".
3. Files with `TODO(bootstrap)` markers were added. You resolve them in phase 5. Delete a freshly added file instead of adapting it when the project already has a better one.

## Phase 5: Resolve conflicts and adapt

Work through these one at a time and commit each as its own change.

1. **AGENTS.md.** If agent files exist, merge their content into the template's sections (Project, Architecture, Commands, Coding standards, Known pitfalls), keep the template's Security, Git and Boundaries rules, and keep it under 120 lines.
   Replace every `TODO(bootstrap)` with facts you verified in the code. Run each command you list. Then, with a yes, shrink `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` and other agent files to pointers (`@AGENTS.md`).
   Their old text stays in git history. Tell the user where agent-specific rules went.
2. **Commands through `make`.** The template's rule is "agents use `make`". If the project has no Makefile, create the wrapper in `references/makefile-wrapper.md`. If it has one, add only the missing targets (`setup`, `lint`, `typecheck`, `test`, `build`, `ci`) as thin wrappers around the project's real commands. Do not rename existing targets.
3. **CI.** Do not replace existing workflows. Audit each against `references/workflow-audit.md`, show the findings as a table (file, finding, fix, risk) and apply only what the user approves, one commit per workflow.
   The ruleset requires one aggregate check. Add a `ci-gate` job that `needs` the existing jobs (see the audit file), or change the `context` in `scripts/ruleset-main.json` and `scripts/ruleset-main-team.json` to the project's real check name.
4. **Automation files** came from the template's own tooling. Adapt them:
   `.github/dependabot.yml`: delete the `pip` block for `/tools` (no such directory here) and enable the project's ecosystems.
   `.github/workflows/copilot-setup-steps.yml`: replace the Python setup and `make setup` step with the project's toolchain and dependency install; remove `cache-dependency-path: tools/requirements.txt`; keep one job named `copilot-setup-steps`, `contents: read`, timeout at most 59, no secrets.
   `.github/workflows/codeql.yml`: add the project's languages to the matrix (`actions` stays).
5. **Collaboration files.** `CODEOWNERS`: list only the paths that exist here, and keep the critical paths list in `CONTRIBUTING.md` equal to it. `SECURITY.md`, `CONTRIBUTING.md`, `ARCHITECTURE.md`: adapt to the project, or delete the template version if the project has its own. Draft `ARCHITECTURE.md` from the code and mark open questions instead of guessing.
6. **README.** Do not rewrite it. With a yes, add a short "Working with AI agents" section that links `AGENTS.md`. Keep an existing `CHANGELOG.md`; offer to create an Unreleased-only one if none exists.

## Phase 6: Spec-driven framework

Initialize the chosen framework with the exact commands and safety flags from phase 5 of `$TEMPLATE/.agents/skills/project-bootstrap/SKILL.md` (current CLIs; verify flags with `--help`).
Commit the working tree first. Afterwards read `git status` and `git diff`, restore any rule file or workflow the CLI overwrote, and add the framework's command order to AGENTS.md ("Spec-driven workflow").
For OpenSpec on existing code, ask the agent to write baseline specs for the 3 to 5 most important existing behaviors into `openspec/specs/`, derived from code and tests. The user reviews them before the first change.

## Phase 7: Verify

1. Run the project's own tests and linters again. The result must match the baseline from phase 2.
2. `git diff --stat main...HEAD` shows additions and the approved edits only. List any deleted line to the user.
3. `grep -rn "TODO(bootstrap)" . --exclude-dir=.git --exclude-dir=node_modules` must find nothing in files you adapted.
4. Run `make ci` if the project has it.

## Phase 8: GitHub hand-off

1. Offer a pull request for the branch; open it only after a yes.
2. Applying `scripts/apply-github-settings.sh` changes how everyone works with the repository: pull requests become mandatory on the default branch.
   Show `--dry-run` first, name existing branch protection or rulesets that would conflict, and remind the user that repository admins can still merge through a pull request (see `docs/github-settings.md`, "Bypass").
   Rulesets and secret scanning on a private repository need a paid plan; the script reports what failed.
   Apply the ruleset last, with `--skip-ruleset` first for everything else. Only after a yes.
3. Point to `docs/github-settings.md` for the manual steps.

## Final report

Under 15 lines: what was added, what was merged or left alone (conflicts), which framework was initialized and its first prompt, whether the baseline still passes, commits made (not pushed), and what is still manual.
