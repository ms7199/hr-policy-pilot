# Database design

PostgreSQL 17 + pgvector 0.8. Built in phase 1 (tables for phases 1–7) and phase 9 (leave tables).

## Principles

- **Tenant isolation, twice.** Every tenant table has `company_id NOT NULL`. Repositories always filter by it, and Postgres Row-Level Security enforces it again.
- **The app can't change the schema.** It connects as `policypilot_app` (no owner, no superuser, no `BYPASSRLS`). Migrations run as the owner role.
- `id UUID` primary keys; `created_at` / `updated_at` as `timestamptz` (UTC).
- Statuses are `text` + `CHECK` constraints (not Postgres enums), so adding a value is an easy migration.
- Countries are ISO codes (`IN`, `GB`, `AE`); `NULL` means "all countries".
- Constraint and index names come from the naming convention in `app/db/base.py`.

## Relationships

```mermaid
erDiagram
    companies ||--o{ employees : has
    companies ||--o{ documents : owns
    companies ||--o{ query_logs : has
    companies ||--o{ audit_logs : has
    employees ||--o{ employees : manages
    employees ||--o{ documents : uploads
    documents ||--o{ chunks : "split into"
    documents ||--o{ ingestion_jobs : "processed by"
    documents |o--o| documents : supersedes
    employees ||--o{ query_logs : asks
    companies ||--o{ leave_types : "phase 9"
    employees ||--o{ leave_balances : "phase 9"
    employees ||--o{ leave_requests : "phase 9"
```

## Tables

### companies
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| name | text | |
| slug | text UNIQUE | |
| is_active | bool | |

### employees (also the login identity)
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| company_id | uuid FK | |
| emp_code | text | UNIQUE (company_id, emp_code) |
| email | citext | UNIQUE (global login identity) |
| full_name | text | |
| role | text | `hr_admin` / `employee` |
| status | text | `invited` / `active` / `disabled` |
| country | char(2) | Filters answers to the employee's country |
| office, department, designation, grade | text | |
| manager_id | uuid FK → employees | nullable |
| date_of_joining | date | |
| employment_type, employment_status, work_arrangement | text | |
| password_hash | text | Argon2; null until the invite is accepted |
| last_login_at | timestamptz | |
| is_active | bool | |

### invites
id, company_id, employee_id, token_hash (SHA-256 of the link token; the token itself is never stored, UNIQUE), expires_at, used_at (single use, claimed atomically), created_by.

### documents (one row per file version)
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | UNIQUE (id, company_id) for the chunks composite FK |
| company_id | uuid FK | |
| doc_code | text | e.g. `ZT-HR-002`, same across versions |
| title | text | |
| version | text | as printed, e.g. `3.0` |
| version_key | int[] | `{3,0}`, for correct ordering (3.10 > 3.9) |
| status | text | `processing` / `active` / `superseded` / `failed` / `deleted` |
| supersedes_id | uuid FK → documents | previous version |
| country_scope | char(2)[] | empty = all |
| effective_date | date | nullable |
| file_name, mime_type | text | |
| file_size_bytes | bigint | |
| file_hash | char(64) | SHA-256; UNIQUE (company_id, file_hash) |
| storage_path | text | local path or Supabase Storage key |
| parsed_path | text | cached Docling output (re-chunk without re-parsing) |
| page_count | int | |
| uploaded_by | uuid FK → employees | |
| deleted_at | timestamptz | soft delete |

**Partial unique index** `(company_id, doc_code) WHERE status = 'active'`: the database guarantees only one active version per policy.

### chunks
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| company_id | uuid | denormalised on purpose |
| document_id | uuid | FK (document_id, company_id) → documents (id, company_id), ON DELETE CASCADE |
| chunk_index | int | order in the document |
| section_no, section_title | text | `5.1`, `Earned Leave` |
| heading_path | text | `Leave Policy v3.0 > 5 India > 5.1 Earned Leave` |
| page_start, page_end | int | for citations |
| country | char(2) | nullable = all |
| chunk_type | text | `text` / `table` / `ocr` / `chart` |
| content | text | markdown; tables kept as markdown tables |
| content_hash | char(64) | skip re-embedding unchanged chunks |
| token_count | int | |
| tsv | tsvector | generated from heading_path + content |
| embedding | vector(1024) | BGE-M3, normalised |
| embedding_model | text | model + revision |
| chunker_version | text | |

Search joins `documents` with `status = 'active'`; superseded chunks are also deleted on replace.

### ingestion_jobs
id, company_id, document_id, status (`queued` / `running` / `succeeded` / `failed`), stage (`parse` / `chunk` / `embed` / `store`), error_message, attempts, chunk_count, started_at, finished_at.

### query_logs
id, company_id, employee_id, request_id, question, route (`policy` / `personal_data` / `out_of_scope`), answer, is_fallback, citations jsonb, retrieved jsonb (`chunk_id`, `rrf_score`, `rerank_score`), llm_model, prompt_version, tokens_in, tokens_out, latency_ms jsonb, feedback smallint (-1/0/1), feedback_comment.

### audit_logs
id, company_id, actor_id, action (`document.upload`, `document.replace`, `document.delete`, later `leave.apply`), entity_type, entity_id, details jsonb.

### Phase 9
- **leave_types**: company_id, code, name, country, unit. UNIQUE (company_id, code, country).
- **leave_balances**: company_id, employee_id, leave_type_id, year, credited, carried_forward, used, pending, available. UNIQUE (employee_id, leave_type_id, year).
- **leave_requests**: company_id, employee_id, leave_type_id, approver_id, start_date, end_date (CHECK ≥ start), days, status, reason, idempotency_key UNIQUE, confirmed_at.

## Indexes

| Table | Index | Purpose |
|---|---|---|
| chunks | HNSW `embedding vector_cosine_ops` | vector search |
| chunks | GIN `tsv` | keyword search |
| chunks | B-tree (company_id, document_id) | filters, replace/delete |
| documents | partial UNIQUE (company_id, doc_code) WHERE active | one active version |
| documents | B-tree (company_id, status) | listing, search filter |
| employees | UNIQUE (company_id, emp_code), UNIQUE email | lookup, login |
| query_logs | B-tree (company_id, created_at) | analytics |
| ingestion_jobs | B-tree (company_id, status) | job lists |

## Row-Level Security

- `ENABLE ROW LEVEL SECURITY` on `companies` and every tenant table, policy `tenant_isolation`:
  `company_id = NULLIF(current_setting('app.company_id', true), '')::uuid` (USING and WITH CHECK).
  No tenant set → no rows (fail closed).
- Not `FORCE`: the app role is restricted; the owner role (migrations, auth functions) is not. The app never connects as owner.
- `app/db/tenant.py` runs `set_config('app.company_id', …, true)` at the start of **every** transaction of a session bound with `bind_company()` (so it survives commits).
- Login and invite acceptance happen before the tenant is known, so they use two `SECURITY DEFINER` functions, `auth_find_login(email)` and `auth_find_invite(token_hash)`, which return only what auth needs and are executable only by the app role.
- The migration grants the app role `SELECT, INSERT, UPDATE, DELETE` (never DDL) explicitly, so it works on Supabase too.
- Tests prove it: `tests/integration/test_tenant_isolation.py`.

## Replacing a document version

1. Insert the new `documents` row (`processing`), parse/chunk/embed, insert its chunks.
2. In **one transaction**: check the new `version_key` is greater than the active one (else reject), mark the old row `superseded`, delete its chunks, mark the new row `active` with `supersedes_id`, write an `audit_logs` row.

Search sees exactly one version at all times.

## Deleting a document version

`DELETE /api/v1/documents/{id}` is a soft delete, in **one transaction**:

1. Lock the document row (`SELECT … FOR UPDATE`), so it can't race a version swap.
2. Refuse with 409 if it is still `processing`; the background job would otherwise activate it afterwards.
3. Set `status = 'deleted'` and `deleted_at`, delete its chunks, write a `document.delete` audit row.

Deleting the **active** version leaves the policy with no active version. The previous version is not restored, because its chunks were removed when it was superseded and would need re-processing. HR uploads a version again instead (the file-hash check ignores deleted rows, so the same file is accepted). The original file stays in storage for the audit trail.

## Not in the MVP

Conversation history tables, a separate `users` table (until SSO), `query_logs` partitioning.
