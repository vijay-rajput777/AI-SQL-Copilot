# Architecture

## 1. System overview

```mermaid
flowchart LR
  UI[Next.js frontend<br/>React · Tailwind · shadcn · Monaco · Recharts]
  subgraph API[FastAPI backend]
    R[API routers] --> S[Services]
    S --> AI[AI provider layer<br/>OpenAI · Gemini · Fake]
    S --> V[SQL validator<br/>SQLGlot]
    S --> X[Query executor]
    S --> REPO[Repositories]
  end
  UI -- REST/JSON --> R
  AI -- HTTPS --> LLM[(LLM APIs)]
  X -- read-only role --> DEMO[(Postgres: demo DB<br/>schema 'shop')]
  REPO -- app role --> APPDB[(Postgres: app DB<br/>schema 'app')]
```

Two logical databases in one Postgres container (separate in production if desired):
- **`demo`** – analytics data, accessed **only** via role `copilot_readonly` (`SELECT` on `shop` schema, nothing else).
- **`copilot`** – app state (conversations, messages, query runs, saved queries), accessed via role `copilot_app`.

The frontend never talks to a database or an LLM; it only sees the REST API.

## 2. NL → SQL pipeline

```mermaid
sequenceDiagram
  participant U as User
  participant API as /api/queries/generate
  participant CTX as ConversationService
  participant SCH as SchemaService
  participant GEN as SqlGenerationService
  participant LLM as AIProvider
  participant VAL as SqlValidator
  U->>API: question, conversation_id?
  API->>CTX: load last N turns
  API->>SCH: get schema (cached)
  SCH-->>GEN: relevant tables + FKs
  GEN->>LLM: structured prompt (JSON schema)
  LLM-->>GEN: {sql, explanation, ...}
  GEN->>VAL: validate + normalise
  VAL-->>API: ValidatedQuery | ValidationError
  API-->>U: sql, explanation, validation status
  Note over U,API: User may edit SQL, then
  U->>API: /api/queries/execute (sql)
  API->>VAL: re-validate (always)
  API->>X: execute read-only, timeout, row cap
  X-->>API: columns, rows, ms
  API->>API: chart recommendation + history
  API-->>U: result + chart spec
```

Generation and execution are **separate endpoints** so the user can review/edit SQL in Monaco. Execution **always re-validates**, because the SQL may now be user-edited. A convenience `/api/queries/ask` does both in one call.

## 3. Backend modules

| Module | Responsibility |
|---|---|
| `api/routes/*` | HTTP only: parse request, call service, map to response. No logic. |
| `core/config.py` | `pydantic-settings` env config |
| `core/errors.py` | `AppError(code, message, status)` hierarchy + exception handler |
| `ai/base.py` | `AIProvider` protocol: `generate_json(system, messages, schema) -> dict` |
| `ai/openai_provider.py`, `ai/gemini_provider.py`, `ai/fake_provider.py` | Implementations; native JSON/structured output modes |
| `ai/registry.py` | Build provider by name from settings |
| `prompts/` | Versioned prompt templates (text files + builder) |
| `services/schema_service.py` | Reflect schema via SQLAlchemy inspector, cache, relevance selection, DDL-ish rendering for prompts |
| `services/sql_generation.py` | Build prompt, call provider, parse into `GeneratedSql` (Pydantic), retry once on malformed output |
| `services/sql_validator.py` | SQLGlot parse (postgres dialect) + AST rules; returns normalised SQL with enforced LIMIT |
| `services/query_executor.py` | Run on readonly engine inside `BEGIN READ ONLY`, `SET LOCAL statement_timeout`, fetch ≤ max_rows+1 |
| `services/result_processor.py` | JSON-safe values (Decimal, datetime), column type inference via pandas |
| `services/chart_recommender.py` | Rule-based chart spec from column types/cardinality |
| `services/conversation_service.py` | Conversations & turns; compact context for prompts |
| `services/history_service.py` | Query runs, saved queries |
| `services/sql_repair.py` (A1) | DB error → LLM fix → re-validate |
| `db/` | SQLAlchemy engines (`app_engine`, `readonly_engine`), ORM models, Alembic migrations |

Dependency injection: FastAPI `Depends` factories in `api/deps.py` wire settings → engines → services. Tests override these with the fake provider and test DB.

## 4. SQL security model (defence in depth)

1. **Prompt layer** – instructs SELECT-only. *Not trusted.*
2. **Validator (SQLGlot AST)**
   - Parse with `sqlglot.parse(sql, read="postgres")`; exactly **one** statement.
   - Root must be `exp.Select`, `exp.Union/Intersect/Except`, or `exp.With` wrapping one of those.
   - Walk the whole tree: reject any `Insert, Update, Delete, Merge, Create, Drop, Alter, Command, Copy, Grant, Transaction, Set, Into (SELECT INTO), Lock` nodes (`FOR UPDATE`).
   - Every `exp.Table` must be in allowed schema(s) (`shop`, later `uploads`) and exist in the reflected schema; CTE names are resolved as local.
   - Function denylist: `pg_sleep*`, `pg_read_file`, `pg_read_binary_file`, `pg_ls_dir`, `lo_*`, `dblink*`, `set_config`, `current_setting`, `pg_terminate_backend`, `pg_cancel_backend`, `query_to_xml`, … (plus any function prefixed `pg_`).
   - Enforce / clamp `LIMIT` on the outermost query.
   - Output regenerated SQL via `.sql(dialect="postgres")` – what runs is what was validated.
3. **Execution layer** – `SET TRANSACTION READ ONLY`, `SET LOCAL statement_timeout`, `SET LOCAL search_path = shop`, `fetchmany(max_rows+1)`, always rollback.
4. **Database layer** – `copilot_readonly` role: `CONNECT` on `demo`, `USAGE` on `shop`, `SELECT` on its tables; `REVOKE ALL ON SCHEMA public`; `default_transaction_read_only = on`; role-level `statement_timeout`.
5. **Secrets** – DB URLs and API keys only in backend env; never in responses, logs or the Next.js bundle (no `NEXT_PUBLIC_*` secrets).

## 5. Frontend architecture

- Next.js App Router, TypeScript strict, server components for shell, client components for the workspace.
- `lib/api/` typed client (types mirrored from OpenAPI via `openapi-typescript`), TanStack Query for fetching/caching.
- Pages: `/` dashboard, `/workspace`, `/explorer`, `/history`, `/settings`.
- Workspace layout: left = conversation/NL input; right = resizable split (Monaco editor above, tabbed Results | Chart | Explanation below).
- Theme: `next-themes` + shadcn tokens, dark default.

## 6. Configuration & deployment

- `docker-compose.yml`: `postgres` (runs init scripts: roles, demo schema, seed), `backend` (uvicorn), `frontend` (next start). Redis omitted until a real background job needs it (CSV ingestion may justify it).
- GitHub Actions: backend (ruff, mypy, pytest with Postgres service), frontend (eslint, tsc, vitest, build).
