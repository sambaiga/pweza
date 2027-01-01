.PHONY: help sync hooks lint fmt typecheck test deps layers docstrings size docker-build check

help:  ## Show the targets
	@grep -E '^[a-z-]+:.*##' Makefile | sed 's/:.*##/\t/'

sync:  ## Install the locked environment (run `uv sync` once to create uv.lock)
	uv sync --locked

hooks:  ## Install the git hooks with prek
	uv run prek install -c config/pre-commit.yaml --install-hooks --hook-type pre-commit --hook-type commit-msg --hook-type pre-push

lint:  ## Ruff check and format check
	uv run ruff check . --no-fix
	uv run ruff format --check .

fmt:  ## Fix what ruff can fix
	uv run ruff check . --fix
	uv run ruff format .

typecheck:  ## Type check with ty
	uv run ty check

test:  ## Run the tests with coverage
	uv run pytest

deps:  ## Unused and missing dependencies
	uv run deptry .

layers:  ## Imports point one way (import-linter contracts in pyproject.toml)
	uv run lint-imports

docstrings:  ## Docstring coverage of at least 90 % in each file
	uv run python scripts/check_docstrings.py --fail-under 90 $$(git ls-files 'pweza/*.py' 'scripts/*.py')

size:  ## No module over 1000 lines and no function over 150
	uv run python scripts/check_size.py

docker-build:  ## Build the lightweight image (docker/Dockerfile)
	docker build $(DOCKER_FLAGS) -f docker/Dockerfile -t pweza .

check: lint typecheck deps layers docstrings size test  ## Everything CI runs
