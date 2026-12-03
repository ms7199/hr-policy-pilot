# PolicyPilot

**An HR policy assistant that answers employee questions from the company's own policy documents, with citations.**

New employees struggle to find the right rule in dozens of HR PDFs. With PolicyPilot, HR uploads the
policies once. Employees then ask questions in plain English, such as *"How many days of earned leave do I
get in India?"*, and get an answer taken from the policy text. Each answer names the **document,
version and section** it came from. If the answer isn't in the documents, PolicyPilot says so and points
the employee to HR. It doesn't guess.

One deployment serves **many companies**. No company can see another company's data.

This repo is the **API and AI pipeline**. The web app (React) lives in its own repo,
[policypilot-web](https://github.com/ms7199/policypilot-web).

> **Status:** steps 0–3 are done: the project skeleton, database and login system, employee management,
> and document upload and processing. The search and chat features come next. See [Roadmap](#roadmap).

---

## Contents

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [Quick start](#quick-start)
- [First-time setup (new machine)](#first-time-setup-new-machine)
- [Try it](#try-it)
- [API overview](#api-overview)
- [Tech stack](#tech-stack)
- [Engineering quality](#engineering-quality)
- [Commands](#commands)
- [Project layout](#project-layout)
- [Test data](#test-data)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [More documentation](#more-documentation)

---

## What it does

| Who | What they can do | Available now? |
|---|---|---|
| **HR admin** | Sign up their company | ✅ |
| | Invite employees one by one, or import them all from a CSV | ✅ |
| | Upload policies (PDF or Word, including scanned PDFs) | ✅ |
| | Upload a newer version, which replaces the old one automatically | ✅ |
| | See how each document was split into sections, and download originals | ✅ |
| | Delete a policy and see its version history | ✅ |
| **Employee** | Log in with an invite link and download current policies | ✅ |
| | Ask questions and get answers with citations, or a "contact HR" reply when the policies don't cover it | ✅ |
| | Check leave balance and apply for leave (asks for confirmation first) | 🔜 step 9 |

**Country-aware answers:** Zentrova, the demo company, has offices in India, the UK and the UAE.
Each employee gets the rules for their own country plus the company-wide rules.

---

## How it works

```mermaid
flowchart LR
    HR[HR admin] -->|upload policy| API
    EMP[Employee] -->|ask a question| API
    subgraph API[FastAPI backend]
        ING[Ingestion<br/>read → split → embed]
        RET[Retrieval<br/>keyword + meaning search<br/>→ rerank]
        LLM[Answer writer<br/>LLM via Groq]
    end
    ING --> DB[(PostgreSQL<br/>+ pgvector)]
    RET --> DB
    RET --> LLM
```

### 1. Uploading a policy (built)

1. **Upload.** HR sends a PDF or DOCX. The server checks the file: its type and real contents, its size,
   whether it's a duplicate, and whether its version is newer than the current one. It then replies
   straight away with a job ID (`202 Accepted`).
2. **Read.** In the background, [Docling](https://github.com/docling-project/docling) extracts headings,
   paragraphs and tables. Scanned pages go through OCR.
3. **Split.** The text is cut **by section**, so each piece knows where it sits, for example
   `Leave Policy v3.0 > 5. India > 5.1 Earned leave`. Tables are kept as separate pieces, and very
   small pieces are merged with their neighbours.
4. **Tag.** Each piece is tagged with its country (India / UK / UAE) when its heading says so.
5. **Embed.** BGE-M3 turns each piece into a 1024-number vector, so it can be found by meaning as well as by keyword.
6. **Store and swap.** The pieces are saved. If this is a new version, the old version is marked
   *superseded* and its pieces are deleted **in the same transaction**, so outdated rules never appear in answers.

The document name, code and version are read from the file name. For example,
`ZT-HR-002_Leave_Policy_v3.0.pdf` becomes code `ZT-HR-002`, title "Leave Policy", version `3.0`.

### 2. Answering a question (next steps)

1. Search the company's active policies two ways: **keyword** (Postgres full-text) and **meaning** (pgvector).
2. Combine both result lists (Reciprocal Rank Fusion), then **rerank** them with a cross-encoder model.
3. Send **only the question and the top policy sections** to the LLM, which must answer from them
   and cite them. Employee records are never sent.
4. Check that every citation matches a section that was actually retrieved. If nothing relevant was
   found, reply "please contact HR".

### Keeping companies apart

- Every table row has a `company_id`, and the company comes **from the login token**, never from the request.
- **Postgres Row-Level Security** is a second guard. Even if a query forgot its filter, the database
  would still return only that company's rows.
- The app connects as a limited database user that cannot bypass these rules.
- Integration tests check that one company can't read, download or search another's data.

---

## Quick start

Already set up on this machine? Run `make up`, then open http://localhost:8000/docs.

Setting it up on a **new machine**? Follow the first-time setup below.

---

## First-time setup (new machine)

Python, Postgres, OCR libraries and ML models all run **inside Docker**. You do not install any of
them on your computer. The whole setup is: install Docker, copy the code, create one settings file,
then run 5 commands.

**Time needed:** about 30–45 minutes the first time. Most of it is downloading. After that, starting
takes seconds.

### Step 1: Install the tools

| Your computer | What to install |
|---|---|
| **Mac** (Intel or Apple Silicon) | [Docker Desktop](https://www.docker.com/products/docker-desktop/). `make` is already there. If it's missing, run `xcode-select --install` |
| **Windows** | [WSL 2](https://learn.microsoft.com/windows/wsl/install) with Ubuntu, then Docker Desktop with the WSL 2 backend. Run every command below **inside the Ubuntu terminal**, and install make there with `sudo apt install make` |
| **Linux** | Docker Engine + the Compose plugin ([guide](https://docs.docker.com/engine/install/)), and `sudo apt install make` |

Then, in **Docker Desktop → Settings → Resources**:
- **Memory:** at least **8 GB**. The ML models need it.
- **Disk:** at least **15 GB free**. The app image is ~3.3 GB, the models ~2.5 GB, plus the build cache.

Check that it works:

```bash
docker --version          # any recent version
docker compose version    # must say v2.x (not "docker-compose")
make --version
```

### Step 2: Get the code

Copy the project folder to the new machine, for example as a zip. When the GitHub repo exists, use
`git clone` instead.

- On **Windows**, put the folder inside the WSL file system (for example `~/projects/`), **not** on
  `C:\`. Files on `C:\` are slow inside Docker and can get Windows line endings.
- You do **not** need to copy `.env`, `storage/` or any cache folders. The new machine creates its own.

```bash
cd hr-policy-pilot
```

### Step 3: Create your settings file (`.env`)

```bash
make env      # copies .env.example to .env
```

Open `.env` in any editor and change these values:

| Setting | What to put |
|---|---|
| `POSTGRES_PASSWORD` | Any password, used for the database owner |
| `APP_DB_PASSWORD` | Another password, used for the app's database user |
| `DATABASE_URL` | Replace `change-me-app` with your `APP_DB_PASSWORD` |
| `DATABASE_MIGRATION_URL` | Replace `change-me-local` with your `POSTGRES_PASSWORD` |
| `JWT_SECRET` | A long random string: run `openssl rand -hex 32` and paste the output |
| `DEMO_PASSWORD` | The password the demo accounts will log in with |

> ⚠️ **Two rules for `.env`:**
> 1. The passwords inside the two `..._URL` lines must **match** the password settings above.
>    If they don't, the app can't connect to the database.
> 2. Never put a `# comment` on the same line as a value. Put comments on their own line.

`GROQ_API_KEY` can stay as it is for now. It's only needed from step 6 (answers).

If port `8000` or `5433` is already used on this machine, change `API_PORT` or `DB_HOST_PORT`.

### Step 4: Build and start

```bash
make up
```

The first time, this builds the image (~10–20 minutes) and starts two containers: `db` (Postgres)
and `api` (FastAPI). Check them:

```bash
make ps       # both should be "running"; db should say "healthy"
```

Open http://localhost:8000/ready. You should see `"status":"ready"` with `"database":"ok"` and `"pgvector":"ok"`.

### Step 5: Create the tables and load the demo data

```bash
make migrate  # create the database tables
make seed     # add 2 demo companies and 420 demo employees
make ingest   # load the 14 demo HR policies (the first run downloads ~2.5 GB of models)
```

### Step 6 (optional): Run the tests

```bash
make check    # lint + type check + all 69 tests. Everything should pass
```

You're done. Open http://localhost:8000/docs and see [Try it](#try-it) below.

### Every day after that

```bash
make up       # start (your data is kept between restarts)
make logs     # watch the server logs (Ctrl+C to stop watching)
make down     # stop
```

### What you should see

| URL | What it is |
|---|---|
| http://localhost:8000/docs | Interactive API docs (Swagger): try every endpoint in the browser |
| http://localhost:8000/health | Is the server running? |
| http://localhost:8000/ready | Is the server ready (database reachable)? |

`make ingest` prints one line per file (`OK`, `SKIP` or `FAIL`). A good run ends with 14 files
processed and **274 searchable chunks** in total:

| Policy | Chunks | | Policy | Chunks |
|---|---|---|---|---|
| ZT-HR-001 Employee Handbook v5.2 | 37 | | ZT-HR-008 Compensation & Payroll v3.2 | 20 |
| ZT-HR-002 Leave Policy v2.1 | 0 (superseded) | | ZT-HR-009 Performance Management v2.4 | 19 |
| ZT-HR-002 Leave Policy v3.0 | 41 | | ZT-HR-010 IT & Information Security v5.0 | 15 |
| ZT-HR-003 Code of Conduct v4.0 | 19 | | ZT-HR-011 Separation & Exit v3.0 | 18 |
| ZT-HR-004 POSH & Dignity at Work v3.1 | 23 | | ZT-HR-012 Holiday Calendar 2027 | 12 |
| ZT-HR-005 Attendance & Working Hours v2.3 | 19 | | ZT-HR-013 Medical Insurance Guide (scanned, OCR) | 14 |
| ZT-HR-006 Hybrid & Remote Work v2.0 | 15 | | | |
| ZT-HR-007 Travel & Expense v4.1 | 22 | | | |

The scanned PDF takes about 2 minutes on a laptop CPU because of OCR. The rest take seconds each.

---

## Try it

### Demo logins

After `make seed`, every demo account uses the password set as `DEMO_PASSWORD` in your `.env`.

| Email | Company | Role | Why it's useful |
|---|---|---|---|
| `hr.admin@zentrova.example` | Zentrova | HR admin | Upload and manage policies and employees |
| `aditya.nair@zentrova.example` | Zentrova | Employee | India rules |
| `daniel.okafor@zentrova.example` | Zentrova | Employee | UK rules |
| `maria.farouk@zentrova.example` | Zentrova | Employee | UAE rules |
| `hr@northwind.example` | Northwind | HR admin | A second company, for testing isolation |

### In the web app

Start the [web app](https://github.com/ms7199/policypilot-web) (`make up` in that repo), open
http://localhost:5173 and sign in with any account above, or use the demo buttons
(set `DEMO_LOGIN_ENABLED=true` in `.env`).

### In the API docs

1. Open http://localhost:8000/docs.
2. Call `POST /api/v1/auth/login` with an email and password from the table above. Copy the `access_token`.
3. Click **Authorize** (top right), paste the token and click **Authorize** again.
4. Try `GET /api/v1/documents` to list the policies, then `GET /api/v1/documents/{id}/chunks` to see how one was split.

### From the terminal

```bash
# Log in as the Zentrova HR admin
TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"hr.admin@zentrova.example","password":"<DEMO_PASSWORD>"}' \
  | python3 -c 'import sys, json; print(json.load(sys.stdin)["access_token"])')

# Upload a policy: you get a document and a job ID back straight away
curl -s -X POST localhost:8000/api/v1/documents \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@data/Zentrova_HR_test_dataset/policies/ZT-HR-002_Leave_Policy_v3.0.pdf"

# Check the processing job until it says "succeeded"
curl -s localhost:8000/api/v1/jobs/<job_id> -H "Authorization: Bearer $TOKEN"
```

If you already ran `make ingest`, uploading the same file again returns **409**. That means
duplicate detection is working.

---

## API overview

All endpoints are under `/api/v1`. Full request and response details are at `/docs`.

| Method | Path | Who | What it does |
|---|---|---|---|
| POST | `/auth/signup` | anyone | Create a company and its first HR admin |
| POST | `/auth/login` | anyone | Log in and get a JWT |
| POST | `/auth/accept-invite` | invited user | Set a password from an invite link and log in |
| GET | `/auth/me` | logged in | Current user and company |
| POST | `/auth/change-password` | logged in | Change your password |
| GET | `/employees` | HR | List employees (search, filter, page through results) |
| POST | `/employees/invite` | HR | Add an employee and get their invite link |
| POST | `/employees/import` | HR | Import employees from a CSV |
| GET | `/employees/{id}` | HR | One employee |
| PATCH | `/employees/{id}` | HR | Change role, or disable / re-enable an account |
| POST | `/employees/{id}/invite` | HR | Issue a new invite link |
| POST | `/documents` | HR | Upload a policy (processing runs in the background) |
| GET | `/documents` | HR | List documents |
| GET | `/documents/{id}` | HR | Details, chunk count and latest job |
| GET | `/documents/{id}/chunks` | HR | How the document was split |
| GET | `/documents/{id}/versions` | HR | Every version of the same policy, newest first |
| DELETE | `/documents/{id}` | HR | Delete a version; its text leaves search immediately |
| GET | `/documents/{id}/download` | logged in | Original file (employees: active versions only) |
| POST | `/search` | HR | Test retrieval: the passages a question finds, with scores |
| POST | `/chat` | logged in | Ask a question: answer with citations, or a "contact HR" fallback |
| GET | `/jobs/{id}` | HR | Processing status: queued → running → succeeded / failed |

Errors always have the same shape: `{"code": ..., "message": ..., "request_id": ...}`.
Login, signup and upload are rate-limited.

---

## Tech stack

Everything is free or open source. The whole project costs **$0** to run.

| Area | Choice | Why |
|---|---|---|
| API | **FastAPI**, Pydantic v2, Uvicorn | Async, typed, automatic API docs |
| Database | **PostgreSQL 17 + pgvector** | Keyword search, vector search and tenant data in one database |
| Database access | SQLAlchemy 2 (async), asyncpg, **Alembic** | Every schema change is a migration |
| Auth | JWT (PyJWT), Argon2 passwords, single-use invite links | Roles: `hr_admin`, `employee` |
| Document reading | **Docling** with RapidOCR | Headings, tables and scanned PDFs |
| Embeddings | **BGE-M3** (runs locally) | Multilingual, 1024-dim, no API cost |
| Reranker | bge-reranker-v2-m3 (runs locally) | *step 5* |
| LLM | Groq `llama-3.3-70b-versatile`, behind one wrapper | *step 6*; easy to swap |
| Logging | structlog (JSON) | Request ID and company ID on every line |
| Rate limiting | slowapi | Protects login and upload |
| Quality | pytest, Ruff, mypy (strict), pre-commit, gitleaks | |
| Runtime | **Docker** + Docker Compose | Same image in dev, CI and production |
| Planned hosting | Hugging Face Spaces, Supabase, Vercel, Sentry, Langfuse | All free tiers |

---

## Engineering quality

- **69 automated tests, 84% coverage.** Integration tests use a **real Postgres database**, not mocks.
- **mypy strict** and **Ruff** pass on all code.
- Tests cover **tenant isolation** (company A can't see company B), **version replacement**,
  permissions, upload checks, chunking rules, and recovering jobs that a crash interrupted.
- A test fails if the database models and the migrations drift apart.
- **Clean layers:** routes → services → repositories → database. Only repositories write SQL.
- **Swappable components:** the LLM, embedder, reranker, parser and file storage each sit behind an interface.
- **Pinned everything:** base image digest, `uv.lock`, the pgvector version, Hugging Face model commits (prod refuses `main`), tool versions.
- **Two database roles:** an owner role for migrations and a limited app role that can't bypass Row-Level Security.
- **Config from environment variables only,** checked at startup. Secrets are never committed.

---

## Commands

Every command runs inside Docker. Run `make help` to see the full list.

| Command | What it does |
|---|---|
| `make up` / `make down` | Start / stop everything (your data is kept) |
| `make logs` | Watch the API logs live |
| `make shell` | Open a terminal inside the API container |
| `make psql` | Open a SQL prompt on the database |
| `make test` | Run all tests with a coverage report |
| `make check` | Lint + type check + tests (what CI runs) |
| `make format` | Auto-format the code |
| `make migrate` | Apply database migrations |
| `make revision m="..."` | Create a new migration |
| `make seed` / `make ingest` | Load demo data / demo policies |
| `make reset` | ⚠️ Stop and **delete the database** (fresh start) |
| `make build-prod` | Build the production image |
| `make openapi` | Export the API schema to `openapi.json` (the web app's types come from it) |

**Connecting a database tool (pgAdmin, DBeaver):** host `localhost`, port `DB_HOST_PORT` from `.env`,
database `POSTGRES_DB`, user `POSTGRES_USER`, password `POSTGRES_PASSWORD`.

---

## Project layout

```
app/
  main.py        app setup, middleware, startup / shutdown
  api/           HTTP routes (thin: no business logic)
  schemas/       request / response models
  services/      business logic (auth, employees, documents, ingestion jobs)
  db/            tables, repositories (all SQL), Row-Level Security helpers
  ingestion/     parse → chunk → tag country
  retrieval/     embedder (search and rerank come next)
  llm/           LLM wrapper and prompts (step 6)
  storage/       file storage (local folder now, Supabase later)
  core/          config, logging, errors, security, rate limits
migrations/      Alembic database migrations
scripts/         seed.py, ingest_folder.py
tests/           unit/, integration/, eval/
data/            Zentrova demo dataset
docs/            design docs
```

---

## Test data

`data/Zentrova_HR_test_dataset/` is a fully **fictional** company, *Zentrova Technologies*, with offices in
India, the UK and the UAE. It has no real people or companies.

- **14 policy files:** leave, travel, payroll, code of conduct, remote work, exit and more. They are a
  mix of PDF and Word, and include:
  - an **old version** (`Leave Policy v2.1 SUPERSEDED`), to test replacement
  - a **scanned, image-only PDF** (`Medical Insurance Guide`), to test OCR
- **73 test questions** with expected answers, source document, section and country. These will
  measure search and answer quality from step 5.
- **420 employees** with leave balances and leave requests, for the leave agent (step 9).

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `docker: command not found` | Start Docker Desktop. The Makefile also finds it in `~/.docker/bin` |
| Port 5432 or 8000 already in use | Change `DB_HOST_PORT` or `API_PORT` in `.env`, then `make up` |
| Settings error on startup | Check `.env`: no `# comments` on the same line as a value |
| New dependency "not found" | Run `make up`, which rebuilds **and** restarts. `make build` alone keeps the old container running |
| `make ingest` is slow the first time | It downloads ~2.5 GB of models once. They are cached in a Docker volume after that |
| Want a clean database | `make reset && make up && make migrate && make seed` |
| `password authentication failed` after changing passwords in `.env` | Postgres only reads the passwords the **first** time it starts. Run `make reset && make up && make migrate && make seed` |
| `/ready` fails, or the api container keeps restarting | Run `make logs`. It's usually a typo in `.env`, or `DATABASE_URL` not matching `APP_DB_PASSWORD` |
| Build or ingest is killed with no clear error | Docker ran out of memory. Give it at least 8 GB in Docker Desktop settings |
| `bad interpreter` / `\r` errors on Windows | The files got Windows line endings. Copy the project into the WSL file system (not `C:\`) |

---

## Roadmap

- [x] **0. Skeleton:** Docker, config, logging, error handling, health checks, tests, CI setup
- [x] **1. Test dataset:** fictional company, 14 policy files, 73 questions with answers
- [x] **2. Database and accounts:** schema, Row-Level Security, signup / login, invites, employee management
- [x] **3. Ingestion:** upload, Docling + OCR, section chunking, country tags, BGE-M3 embeddings, automatic version replace
- [x] **4. Delete and version history** for documents (delete removes the text from search in one transaction)
- [x] **5. Search:** hybrid (keyword + vector) with reranking, measured on the 73 questions (`make eval-retrieval`, results in `docs/eval-history.md`)
- [x] **6. Answers:** LLM answers with citations and a "contact HR" fallback (answer-quality eval still to do)
- [ ] **7. Evaluation:** test against the question set and improve the weakest stage
- [ ] **8. Deployment:** Hugging Face Spaces + Supabase, React frontend on Vercel
- [ ] **9. Leave agent:** check balance and apply for leave, with explicit confirmation

---

## More documentation

- [docs/database.md](docs/database.md): every table, index and Row-Level Security rule
- [CLAUDE.md](CLAUDE.md): full project rules, design decisions and gotchas
- [.env.example](.env.example): every setting, explained
- [Test dataset README](data/Zentrova_HR_test_dataset/README.md)

## License

[MIT](LICENSE)
