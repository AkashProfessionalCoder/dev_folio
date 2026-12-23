# Devfolio v2 developer commands. Run `make help` for the list.
# Override any variable on the command line, e.g. `make test PY=python3.13`.

PY        ?= python3
VENV      ?= apps/api/.venv
VPY       := $(VENV)/bin/python
DB_URL    ?= postgresql+psycopg://postgres:postgres@localhost:5432/devfolio
TEST_DB   ?= postgresql+psycopg://postgres:postgres@localhost:5432/devfolio_test

.DEFAULT_GOAL := help
.PHONY: a11y help setup db migrate migration seed api web test lint check exports clean

help: ## List commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "} {printf "  \033[36m%-11s\033[0m %s\n", $$1, $$2}'

setup: ## Install API (Python venv) and web dependencies
	$(PY) -m venv $(VENV)
	$(VPY) -m pip install -q -r apps/api/requirements-dev.txt
	cd apps/web && npm install
	@test -f apps/api/.env || cp apps/api/.env.example apps/api/.env
	@echo "Done. Edit apps/api/.env, then: make db migrate seed"

db: ## Start PostgreSQL 16 in Docker on :5432 (creates devfolio and devfolio_test)
	docker compose up -d db

migrate: ## Apply database migrations
	cd apps/api && DATABASE_URL=$(DB_URL) ../../$(VPY) -m alembic upgrade head

migration: ## Create a migration from model changes: make migration m="add x"
	cd apps/api && DATABASE_URL=$(DB_URL) ../../$(VPY) -m alembic revision --autogenerate -m "$(m)"

seed: ## Load official components and templates, plus a demo account
	cd apps/api && DATABASE_URL=$(DB_URL) ../../$(VPY) -m devfolio_api.cli seed --demo

api: ## Run the API with reload on http://localhost:8000
	cd apps/api && DATABASE_URL=$(DB_URL) ../../$(VPY) -m uvicorn devfolio_api.main:app --reload --port 8000

web: ## Run the builder on http://localhost:5173
	cd apps/web && npm run dev

test: ## Run the API test suite against the test database
	cd apps/api && TEST_DATABASE_URL=$(TEST_DB) ../../$(VPY) -m pytest

lint: ## Lint Python with ruff (if installed)
	cd apps/api && ../../$(VPY) -m ruff check devfolio_api tests scripts || true

check: ## Validate packages/, type-check and build the web app
	cd apps/api && ../../$(VPY) -m devfolio_api.cli check-packages
	cd apps/web && npm test && npm run build

exports: ## Generate every template for every target and run a real npm build on each
	cd apps/api && ../../$(VPY) scripts/build_exports.py --out ../../exports-out

a11y: exports ## Check every exported site with axe-core (WCAG 2.1 AA) at phone and desktop widths
	cd scripts/a11y && npm install --no-audit --no-fund --loglevel=error && node check.mjs ../../exports-out

clean: ## Remove build output and caches
	rm -rf apps/web/dist apps/api/.pytest_cache
	find apps/api -name __pycache__ -type d -prune -exec rm -rf {} +
