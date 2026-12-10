# Contributing

## Workflow

1. Open an issue first for anything beyond a typo. Use the **Agent task** form for work an agent or a person can pick up, or **Bug report**.
2. Branch from `main`. One logical change per branch.
3. Run `make setup` once, then `make ci` before every commit. CI runs the same targets.
4. Open a pull request. Fill in the template. Every pull request needs one approval; changes to critical paths
   (`.github/`, workflows, rule files, security configuration; see [CODEOWNERS](.github/CODEOWNERS)) need a code owner.
5. Squash or rebase merge; history stays linear.

## Commits and pull requests

- English, imperative subject of at most 72 characters ("Add retry to the upload client"). Add a body only when the reason is not obvious.
- An architecture change, a new dependency or an API or schema change adds one decision record in `docs/decisions/` in the same pull request
  ([how](docs/decisions/README.md)). CI fails a change to `ARCHITECTURE.md` without one.
- Keep pull requests small and focused. Update tests, docs and `CHANGELOG.md` (under `[Unreleased]`) in the same pull request.

## Working with AI agents

- Agents follow [AGENTS.md](AGENTS.md). It is the only place for agent rules.
- Agents open pull requests; they do not push to `main`, approve or merge. AI review (for example Copilot) is advisory only.
- Disclose AI assistance in the pull request. You are responsible for every line you submit, whoever wrote it.

## Specifications

If the project uses a spec-driven framework (see "Spec-driven workflow" in `AGENTS.md`), a non-trivial change starts with a spec,
and the spec changes in the same pull request as the code.

## Reporting security issues

Do not use public issues. See [SECURITY.md](SECURITY.md).
