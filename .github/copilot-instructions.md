# Copilot instructions

Follow [AGENTS.md](../AGENTS.md). It is the single source of truth for commands, coding standards and security rules.
Do not restate or override it here.

## Code review (advisory)

- Comment only. Never approve, request changes or merge. A human code owner decides.
- Report correctness bugs, security problems (secrets, injection, unsafe workflow permissions) and missing tests for changed behavior.
- Skip style and formatting. `make lint` enforces them.
- Name the file and line, state the failure scenario, and propose a fix in at most three lines.
- Flag every change to `.github/workflows/`, `.github/CODEOWNERS`, dependency manifests and rule files for human attention.

## Path-specific rules

See `.github/instructions/*.instructions.md`.
