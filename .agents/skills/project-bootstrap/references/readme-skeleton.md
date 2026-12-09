# README skeleton for new projects

Replace each `<...>` from the interview. Delete a section instead of leaving filler. Keep the README under about 120 lines;
put depth in `ARCHITECTURE.md` and `docs/`.

````markdown
# <Project name>

<One sentence: what it does and for whom.>

[![CI](https://github.com/<owner>/<repo>/actions/workflows/ci.yml/badge.svg)](https://github.com/<owner>/<repo>/actions/workflows/ci.yml)
[![CodeQL](https://github.com/<owner>/<repo>/actions/workflows/codeql.yml/badge.svg)](https://github.com/<owner>/<repo>/actions/workflows/codeql.yml)

## Why

<The problem and the 3 measurable success criteria from the interview.>

## Quick start

```bash
<clone, install, run: the shortest path that works>
```

## Development

Everything goes through `make`. CI runs the same targets.

| Task | Command |
| --- | --- |
| Install tools | `make setup` |
| Lint, type check, test | `make lint`, `make typecheck`, `make test` |
| All CI checks | `make ci` |

Requirements: <runtime versions>.

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)
- <Spec directory: `.specify/`, `openspec/` or `_bmad/`, and how specs drive work here>

## Working with AI agents

Rules for every coding agent live in [AGENTS.md](AGENTS.md). Agents open pull requests; humans review and merge.

## License

<License> (see [LICENSE](LICENSE)).
````
