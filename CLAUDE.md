# HRM Agentic System

## What this project is
An HR assistant for companies. When a new employee joins, office policies and processes are hard to find. HR uploads all policy documents once, and the system stores them with RAG. Employees then ask questions in a chatbot and get accurate answers with citations. Later, the chatbot becomes an agent that can also act on employee data, for example applying for leave.

Working name: not final (PolicyPilot is the current front-runner; no conflicting HR product found by web search, but domain and trademark are not checked).

Goal: production-grade portfolio project to present in interviews. Favor visible engineering quality (tests, CI, eval numbers, ADRs, docs, live demo) over extra features. Keep total cost at $0.

## Users
- **HR admin**: uploads, replaces and deletes policy documents.
- **Employee**: asks questions, later applies for leave and checks balances.
- The system is multi-tenant: many companies, one deployment.

## Tech stack (final)

### Backend
- Python 3.12 (managed with `uv`; do not use the system Python 3.14)
- FastAPI (async) + Uvicorn
- Pydantic v2 + pydantic-settings (all config from env, validated at startup)
- SQLAlchemy 2.0 async + asyncpg; Alembic for every schema change
- Auth: JWT (PyJWT) with roles `hr_admin` and `employee`; `company_id` comes from the token, never the request body
- Rate limiting: slowapi
- Logging: structlog, JSON, with request ID and company ID on every line

### AI / RAG
- Parsing + OCR: Docling (final; Unstructured dropped)
- Embeddings: BGE-M3, local, 1024-dim, normalized
- Reranker: bge-reranker-v2-m3, local (fall back to bge-reranker-base if RAM is tight)
- Search: hybrid. Postgres full-text (GIN on tsvector) + pgvector HNSW, fused with RRF, then reranked. Always filtered by company ID, active document status and employee country.
- LLM: Groq (`llama-3.3-70b-versatile`) behind the `LLMProvider` wrapper in `app/llm/`
- LLM tracing: Langfuse (free cloud), added from step 6

### Data
- PostgreSQL 17 + pgvector 0.8.1 (`pgvector/pgvector:0.8.1-pg17`, matches new Supabase projects). Docker locally, Supabase in production. No Pinecone or other vector DB.
- Two DB roles: owner (`POSTGRES_USER`, runs migrations via `DATABASE_MIGRATION_URL`) and `policypilot_app` (app runtime, no owner/superuser/BYPASSRLS). Local roles and the `_test` database are created by `docker/postgres/init/01-init.sh`.
- Table design: `docs/database.md`.
- Tenant isolation: `company_id` on every row + Postgres Row-Level Security as a second guard
- File storage: local folder in dev, Supabase Storage in production (HF Spaces disk is ephemeral)

### Frontend (separate repo)
- React + Vite + TypeScript + Tailwind, hosted on Vercel. Lives in its own repo, `policypilot-web`, checked out next to this one (`../policypilot-web`); its PLAN.md and UI-UX-RULES.md govern frontend work.

### Quality and testing
- Ruff (lint + format), mypy strict on `app/`
- pytest + pytest-asyncio + asgi-lifespan. Integration tests use the real `<db>_test` database on the compose Postgres (no DB mocks). testcontainers was dropped: tests run inside the api container, where it would need Docker-in-Docker. `tests/conftest.py` refuses any database not ending in `_test`.
- Eval script over `data/Zentrova_HR_test_dataset/test_questions/test_questions.csv`
- pre-commit: ruff, mypy, gitleaks

### DevOps and hosting (all free)
- Docker + Docker Compose (Docker Desktop on the dev Mac, 8 GB memory allocated)
- GitHub Actions: CI on every push/PR (lint, typecheck, tests, retrieval eval, docker build); deploy on merge to `main`
- Dependabot for dependency updates
- App hosting: Hugging Face Spaces (Docker, CPU Basic, 16 GB RAM)
- Error tracking: Sentry free tier
- Fallback hosting if free tier limits hurt: Oracle Cloud Always Free or a ~$5 Hetzner VPS running the same Docker Compose
- Hosted embeddings/reranker (Jina, Voyage) are a fallback only, swappable through the `Embedder`/`Reranker` interfaces. Not the plan.

### Out of scope (deliberately)
Kubernetes, Terraform, microservices, Kafka/RabbitMQ, Redis, Prometheus/Grafana, separate vector DB, SSO, fine-tuning. Do not add these.

## Build order (follow it, do not skip ahead)
0. Project skeleton: git, uv, pyproject, Docker Compose, Alembic, config, logging, error handling, `/health` and `/ready`, pre-commit, CI green
1. Collect 10-20 real policy docs and 30-50 test questions with answers (done: Zentrova dataset in `data/`)
2. Schema, with a company ID on every chunk
3. Ingestion: upload, parse, chunk by section, embed, store
4. Document replace and delete, so old versions disappear from search
5. Retrieval: hybrid search plus reranking
6. Answers with citations and a "contact HR" fallback when the answer is not in the documents
7. Test against the question set and fix the weakest stage
8. Only then agent features such as leave application

Current stage: steps 0, 2–6 done (step 4 = version replace in ingestion + `DELETE /documents/{id}` soft delete + `GET /documents/{id}/versions`; see `docs/database.md`). Step 2 = full schema (all tables for steps 2–7) + RLS + auth: company signup, login (JWT), invites, employee management + CSV import, `make seed` demo data. Step 3 = upload API (202 + background job), Docling parse/OCR, section chunking, country tags, BGE-M3 embeddings, `make ingest`. Step 5 = `app/services/retrieval_service.py` (keyword OR-tsquery + pgvector HNSW with iterative scan, filtered by company/active/country -> RRF -> cross-encoder rerank -> threshold) + HR `POST /search` + `make eval-retrieval`. Step 6 = `POST /chat` (`app/services/chat_service.py`): no passage above threshold -> HR fallback without an LLM call; Groq via httpx (`app/llm/`), prompt `app/llm/prompts/answer_v1.md`, JSON reply validated, citations must match passage labels; every question logged in `query_logs`. 121 backend tests passing. Frontend (separate repo `policypilot-web`, built ahead of step 6): home page, sign-in (login, signup, accept-invite, demo login, app shell, profile) and the HR Employees section done. Next: step 7 (answer-quality eval `make eval`, fix the weakest stage); web app chat + search pages. Two repos (backend here, frontend in `policypilot-web`), committed locally; not on GitHub yet.

Dev Mac: Intel x86_64, 16 GB RAM, Docker Desktop. Its CLI lives in `~/.docker/bin`; the Makefile finds it even when it isn't on PATH. Heavy ML deps (docling, torch CPU, sentence-transformers) are added in step 3, not before.

## Test data
`data/Zentrova_HR_test_dataset/`: fictional company Zentrova Technologies (India, UK, UAE offices).
- `policies/`: 13 current policies + `ZT-HR-002 Leave Policy v2.1 SUPERSEDED` (replace/version tests) + `ZT-HR-013 ... SCANNED.pdf` (image-only, needs OCR)
- `test_questions/test_questions.csv`: 73 questions with expected answer, source doc, section, country and type
- `employee_data/`: employees.csv (420), leave_balances.csv, leave_requests.csv

## Rules for working in this repo

### Product rules
- Every query and every chunk must be scoped by company ID. Never return another company's data.
- Answers must come from retrieved policy text and cite the source document, version and section. If nothing relevant is found, say so and point to HR. Do not guess.
- Only active document versions are searchable. Replace and delete run in one transaction.
- Answer for the employee's country (India/UK/UAE) plus company-wide rules.
- Keep the LLM provider behind one wrapper module. No provider SDK calls elsewhere.
- Only the question and retrieved policy chunks go to the LLM. Never send employee records.
- Do not add paid services without asking.
- Evaluate after each pipeline change using the test question set, and report which stage is weakest.
- Agent actions that change data (leave, requests) come after the RAG pipeline works. They must need explicit confirmation from the employee before running, run with the employee's own permissions, and be validated server-side.

### Code rules
- Layers: `api` → `services` → `repositories` / `ingestion` / `retrieval` / `llm` → `db`. Lower layers never import higher ones. Routes hold no business logic; only repositories write SQL.
- Repository functions take `company_id` as a required keyword argument.
- Models and providers sit behind `Protocol` interfaces (`LLMProvider`, `Embedder`, `Reranker`, `DocumentParser`) and are injected with FastAPI `Depends`.
- Load models once in the FastAPI `lifespan`; run CPU-bound model work in a thread pool, never directly in async routes.
- Type hints everywhere; mypy strict must pass. Pydantic at the edges, no `dict[str, Any]` between layers.
- Custom exceptions + one global handler returning `{code, message, request_id}`. No bare `except`.
- Timeouts and retries on all external calls.
- No `print`, no `os.getenv` outside `app/core/config.py`, no magic numbers (thresholds and top-k live in config).
- UUID primary keys, `timestamptz` (UTC), `embedding_model` and `chunker_version` stored on every chunk.
- LLM output is structured JSON validated with Pydantic; citation IDs must match retrieved chunk IDs.
- Prompts are versioned files in `app/llm/prompts/`.
- Every bug fix gets a test. Tenant isolation and replace/delete always have integration tests.
- Secrets only in `.env` / GitHub Secrets. Never commit them.

### Environment parity (dev Mac → production)
- The app runs only inside Docker, in dev, CI and production. Nothing project-specific (Python, Postgres, OCR libs, models) is installed on the Mac.
- Dev workflow: edit files on the Mac in VS Code (no Dev Containers extension); run the app, tests, migrations and eval inside the container via `docker compose` / Makefile targets.
- One Dockerfile with stages `base` → `dev` → `prod`; dev and prod share the same base.
- Pin everything: base image by digest, Python deps via `uv.lock` (`uv sync --frozen`), exact pgvector image tag matching Supabase's Postgres major version, Hugging Face model revisions (commit hash), tool versions.
- Build once, deploy that image: CI builds the prod image, tests inside it, pushes to ghcr.io tagged with the git SHA; HF Space runs that exact image.
- Code is environment-agnostic: all config from env vars, `pathlib` paths from config, storage behind an interface (local vs Supabase), model device from config (`cpu`), `TZ=UTC`, `LANG=C.UTF-8`, logs to stdout.
- `.gitattributes` with `eol=lf`; `.gitignore` and `.dockerignore` exclude `.DS_Store`, `.env`, caches. Linux is case-sensitive, so match import/file name case exactly.

### Git
- `main` is protected; one feature branch and PR per build step.
- Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).

## Project layout
```
app/
  main.py         # create_app, middleware, lifespan
  core/           # config, logging, security, exceptions, middleware
  api/            # deps.py, health.py (/health, /ready at root), v1/ routes (documents, chat, jobs)
  schemas/        # Pydantic request/response models
  services/       # business logic
  db/             # base, session, models/, repositories/
  ingestion/      # parser, chunker, enricher, pipeline
  retrieval/      # embedder, reranker, hybrid (RRF), retriever
  llm/            # base protocol, groq_provider, fake_provider, factory, prompts/
  agents/         # step 8
migrations/       # Alembic
tests/            # unit/, integration/, eval/
scripts/          # seed, ingest_folder, bench
data/             # Zentrova dataset
docs/             # design.md, adr/, eval-history.md
.github/          # workflows/ci.yml, workflows/deploy.yml, dependabot.yml
Dockerfile  docker-compose.yml  Makefile  pyproject.toml  .env.example  .pre-commit-config.yaml
```

## Commands
All run inside Docker (`make help` lists them). API on http://localhost:8000 (`/docs`, `/health`, `/ready`).
- `make env`: create `.env` from `.env.example`
- `make up` / `make down` / `make reset` (reset deletes the DB volume) / `make logs` / `make shell` / `make psql`
- `make build`: rebuild the dev image after changing dependencies
- `make lint`, `make format`, `make typecheck`, `make test`, `make test-unit`, `make check` (= what CI runs)
- `make migrate`, `make revision m="message"`, `make downgrade`
- `make seed`: demo companies + 420 Zentrova employees, password = `DEMO_PASSWORD` (local only)
- Demo login: `DEMO_LOGIN_ENABLED=true` (API, never prod: Settings refuses it) + `VITE_DEMO_LOGIN=true` (set in the web repo's compose) show "Try as employee / as HR"; needs `make seed` first
- `make ingest`: ingest all Zentrova policies as `hr.admin@zentrova.example` (real models; first run downloads ~2.5 GB into the `models` volume)
- `make build-prod`: build the production image
- `make openapi`: export the API schema to `openapi.json` (git-ignored; CI uploads it as an artifact). After an API change, run `make types` in `../policypilot-web` with this API running, and commit the updated types there.
- Web app: separate repo `policypilot-web` (`make up` there, http://localhost:5173). CORS_ORIGINS and INVITE_URL_BASE in `.env` point at it.
- Dependencies: edit `pyproject.toml`, then regenerate the lock inside Docker:
  `docker run --rm -v "$PWD":/work -w /work ghcr.io/astral-sh/uv:0.13.8-python3.12-trixie-slim uv lock`, then `make up` (rebuilds AND restarts; `make build` alone leaves the running container on the old image)
- Pre-commit (on the Mac, via uv): `uvx pre-commit install`
- `make eval-retrieval`: score retrieval stages on the test questions (needs `make ingest`; `ARGS="--no-rerank"`, `--candidates N`, `--record "note"` appends to `docs/eval-history.md`)
- Planned: `make eval` (answer quality, step 7), `make eval-retrieval` in CI

Gotchas:
- Keep `.env` values free of inline `# comments`: `docker run --env-file` and some hosts treat them as part of the value.
- macOS `make` is 3.81; don't rely on GNU make 4 features.
- Tenant-scoped code must use `TenantDb` / `bind_company()`; an unbound session sees no tenant rows. Public auth endpoints use `DbSession` and bind once they know the company.
- Ingestion: `app/ingestion/` is pure stages (parser -> chunker -> enricher -> pipeline rows); `app/services/ingestion_service.py` orchestrates the background job and the atomic version swap. Jobs run one at a time per process (`IngestionContext.lock`); unfinished jobs are failed at startup (`ingestion_mark_interrupted()`).
- Chunking rules worth knowing: headings split chunks; section numbers set depth and a numbered heading only keeps numbered parents that are its prefix (fixes OCR reading order); tables are their own chunks, split by rows with the header repeated; text < 25 words merges into a same-section neighbour; gibberish headings (OCR'd chart labels) are dropped; country comes from the heading path only.
- Known gaps: facts only shown inside charts are not extracted; DOCX has no page numbers (cite by section); the scanned two-column PDF loses some parent headings.
- Tests use `EMBEDDER_BACKEND=fake` and real Docling on generated DOCX files, with one shared `ModelRegistry`; test uploads go to a temp folder.
- Tests: `tests/integration/conftest.py` rebuilds the `_test` DB from migrations each run and truncates tables after each test. `test_models_match_migrations` fails if models and migrations drift.
