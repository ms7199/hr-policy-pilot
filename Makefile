# Every command runs inside Docker, so the Mac needs nothing but Docker Desktop.
# CI runs these same targets.

# Use docker from PATH, or Docker Desktop's default location if it isn't on PATH.
# The PATH export lets docker find its helpers (credential store, compose) there too.
export PATH := $(HOME)/.docker/bin:$(PATH)
DOCKER  := $(shell command -v docker 2>/dev/null || echo $(HOME)/.docker/bin/docker)
COMPOSE := $(DOCKER) compose
RUN     := $(COMPOSE) run --rm api            # one-off container, starts db if needed
RUN_ND  := $(COMPOSE) run --rm --no-deps api  # one-off container, no db

.DEFAULT_GOAL := help
.PHONY: help env up down reset logs ps shell psql build dev lint format typecheck seed ingest \
        test test-unit check migrate revision downgrade build-prod openapi

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

env: ## Create .env from .env.example (only if missing)
	@test -f .env && echo ".env already exists" || (cp .env.example .env && echo "created .env - fill in secrets")

# ---------------------------------------------------------------- stack
up: ## Build and start db + api in the background
	$(COMPOSE) up -d --build --remove-orphans

down: ## Stop containers (data is kept)
	$(COMPOSE) down

reset: ## Stop and DELETE the database volume (fresh DB on next start)
	$(COMPOSE) down -v

logs: ## Follow api logs
	$(COMPOSE) logs -f api

ps: ## Show container status
	$(COMPOSE) ps

shell: ## Open a shell inside the api container
	$(COMPOSE) exec api bash

psql: ## Open psql on the dev database as the owner role
	$(COMPOSE) exec db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

build: ## Rebuild the dev images (after dependency changes)
	$(COMPOSE) build api

dev: ## Run the api in the foreground with live reload
	$(COMPOSE) up --build api

# ---------------------------------------------------------------- quality
lint: ## Ruff lint + format check
	$(RUN_ND) sh -c "ruff check . && ruff format --check ."

format: ## Auto-fix lint issues and format code
	$(RUN_ND) sh -c "ruff format . && ruff check --fix ."

typecheck: ## mypy (strict)
	$(RUN_ND) mypy

test: ## All tests (unit + integration) with coverage
	$(RUN) pytest --cov --cov-report=term-missing

test-unit: ## Unit tests only (no database)
	$(RUN_ND) pytest tests/unit

check: lint typecheck test ## Everything CI runs

# ---------------------------------------------------------------- database
migrate: ## Apply all migrations
	$(RUN) alembic upgrade head

revision: ## Create a migration: make revision m="add documents table"
	@test -n "$(m)" || (echo 'usage: make revision m="message"' && exit 1)
	$(RUN) alembic revision --autogenerate -m "$(m)"

downgrade: ## Roll back the last migration
	$(RUN) alembic downgrade -1

seed: ## Load demo companies and employees (local only; safe to re-run)
	$(RUN) python -m scripts.seed

ingest: ## Ingest the Zentrova policies as its HR admin (real models; slow the first time)
	$(RUN) python -m scripts.ingest_folder data/Zentrova_HR_test_dataset/policies

eval-retrieval: ## Score retrieval on the 73 test questions (needs make ingest; ARGS="--no-rerank" etc.)
	$(RUN) python -m scripts.eval_retrieval $(ARGS)

# ---------------------------------------------------------------- API schema
openapi: ## Export the API's OpenAPI schema to openapi.json (the web repo also pulls it live: make types)
	$(RUN_ND) python -m scripts.export_openapi openapi.json

# ---------------------------------------------------------------- production image
build-prod: ## Build the production image locally
	$(DOCKER) build --target prod -t policypilot:local .
