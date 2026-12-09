# Makefile wrapper for an existing project

Use this only when the project has no Makefile, or to add missing targets to one. The wrapper changes no behavior: every
target calls the command the project already uses. Replace each `<...>` with a command you ran and verified.
Recipe lines start with a tab.

```make
.DEFAULT_GOAL := help
.PHONY: help setup lint typecheck test build ci

help: ## Show this help
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z_-]+:.*## / {printf "  %-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Install dependencies
	<npm ci | pip install -r requirements.txt | go mod download | ...>

lint: ## Lint
	<npm run lint | ruff check . | golangci-lint run | ...>

typecheck: ## Type check
	<tsc --noEmit | mypy src | ...>   # no type checker? say so: @echo "not applicable"

test: ## Run the tests
	<npm test | pytest | go test ./... | ...>

build: ## Build
	<npm run build | go build ./... | ...>   # nothing to build? @echo "not applicable"

ci: lint typecheck test ## Everything CI runs
```

Rules:

- A target that does not apply prints that it does not apply and exits 0. Do not invent a tool.
- If the project already uses `just`, `task` or `npm run`, keep it and let the Makefile delegate to it.
- Make the project's CI call `make lint`, `make typecheck` and `make test` where it can, so local runs and CI cannot drift.
