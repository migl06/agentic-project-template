# Single entry point for humans, agents and CI. CI runs exactly these targets.
# Bootstrap replaces the STACK_* commands below with the project's real ones.

SHELL := /usr/bin/env bash
.SHELLFLAGS := -euo pipefail -c
.DEFAULT_GOAL := help

TOOLS      := .tools
VENV_BIN   := $(TOOLS)/venv/bin
TOOLS_BIN  := $(TOOLS)/bin
STAMP      := $(TOOLS)/.stamp
LOGS       := $(TOOLS)/logs
PATH       := $(abspath $(TOOLS_BIN)):$(abspath $(VENV_BIN)):$(PATH)
export PATH

# --- Stack commands --------------------------------------------------------
# TODO(bootstrap): replace with the project's commands, for example
#   STACK_LINT = ruff check . && ruff format --check .
#   STACK_TYPECHECK = mypy src
#   STACK_TEST = pytest
# Template defaults check the tooling in scripts/.
STACK_LINT      = ruff check scripts && ruff format --check scripts
STACK_TYPECHECK = mypy scripts
STACK_TEST      = python -m unittest discover -s scripts -p 'test_*.py'
STACK_BUILD     = @echo "No build step configured yet (see AGENTS.md)."

# Branch to compare with for the decision record check; empty skips it (no origin/main, or CI outside a pull request).
DECISIONS_BASE ?= $(shell git rev-parse --verify --quiet origin/main >/dev/null && echo origin/main)

ISSUE_FORMS := $(filter-out .github/ISSUE_TEMPLATE/config.yml,$(wildcard .github/ISSUE_TEMPLATE/*.yml))

HYGIENE = yamllint --strict . \
	&& actionlint \
	&& shellcheck scripts/*.sh tools/*.sh \
	&& check-jsonschema --builtin-schema vendor.github-workflows .github/workflows/*.yml \
	&& check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml \
	&& check-jsonschema --builtin-schema vendor.github-issue-forms $(ISSUE_FORMS) \
	&& check-jsonschema --builtin-schema vendor.github-issue-config .github/ISSUE_TEMPLATE/config.yml \
	&& check-jsonschema --schemafile schemas/template-meta.schema.json .template-meta.json

# Long logs fill an agent's context window. `$(call logged,NAME,VARIABLE)` runs the command in VARIABLE, writes its
# full output to .tools/logs/NAME.log and prints only the failing lines and the tail (scripts/trim_log.py). The exit
# status is kept. CI prints everything (GitHub sets CI); so does `make <target> TRIM_LOGS=0`.
TRIM_LOGS ?= $(if $(CI),0,1)
logged = mkdir -p $(LOGS); set +e; ( set -e; $($(2)) ) > $(LOGS)/$(1).log 2>&1; status=$$?; set -e; \
	python scripts/trim_log.py $(LOGS)/$(1).log --status $$status $(if $(filter 0,$(TRIM_LOGS)),--full); exit $$status

.PHONY: help setup hygiene lint typecheck test check-decisions build ci fmt sync-skills check-skills clean

help: ## Show this help
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z_-]+:.*## / {printf "  %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: $(STAMP) ## Install the pinned lint toolchain into .tools/

$(STAMP): tools/requirements.txt tools/install.sh
	tools/install.sh
	@touch $@

hygiene: setup ## Check YAML, GitHub Actions, shell scripts and JSON schemas
	@$(call logged,hygiene,HYGIENE)

lint: hygiene ## Lint (hygiene plus the stack linters)
	@$(call logged,lint,STACK_LINT)

typecheck: setup ## Type check
	@$(call logged,typecheck,STACK_TYPECHECK)

test: setup ## Run the tests
	@$(call logged,test,STACK_TEST)

check-decisions: setup ## Fail if ARCHITECTURE.md changed without a record in docs/decisions/
	python scripts/check_decisions.py --base "$(DECISIONS_BASE)"

build: setup ## Build the project
	$(STACK_BUILD)

ci: lint typecheck test check-decisions ## Everything CI runs

fmt: setup ## Format the code
	ruff format scripts

sync-skills: ## Copy .agents/skills/ to .github/skills/ and .claude/skills/
	scripts/sync-skills.sh

check-skills: ## Fail if the skill copies differ
	scripts/sync-skills.sh --check

clean: ## Remove generated tooling
	rm -rf $(TOOLS) .mypy_cache .ruff_cache
