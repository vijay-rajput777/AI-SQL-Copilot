# Folder Structure & Roadmap

## 1. Folder structure

```
ai-sql-copilot/
├── backend/
│   ├── app/
│   │   ├── main.py                  # app factory, routers, exception handlers
│   │   ├── core/        config.py · errors.py · logging.py
│   │   ├── api/         deps.py · routes/{health,schema,queries,conversations,history,settings}.py
│   │   ├── ai/          base.py · openai_provider.py · gemini_provider.py · fake_provider.py · registry.py
│   │   ├── prompts/     sql_generation.md · result_explanation.md · sql_repair.md · builder.py
│   │   ├── services/    schema_service · sql_generation · sql_validator · query_executor ·
│   │   │                result_processor · chart_recommender · conversation_service · history_service
│   │   ├── models/      schemas (Pydantic DTOs)
│   │   └── db/          engines.py · orm.py · repositories/
│   ├── alembic/
│   ├── tests/
│   │   ├── unit/        test_sql_validator.py · test_security_corpus.py · test_chart_recommender.py · ...
│   │   ├── integration/ test_api_*.py (Postgres + fake provider)
│   │   └── eval/        golden_questions.yaml · run_eval.py
│   ├── pyproject.toml · Dockerfile
├── frontend/
│   ├── src/app/         (dashboard)/page.tsx · workspace/ · explorer/ · history/ · settings/
│   ├── src/components/  ui/ (shadcn) · workspace/ · explorer/ · charts/ · layout/
│   ├── src/lib/         api/ · hooks/ · utils.ts
│   ├── tests/
│   ├── package.json · tsconfig.json · Dockerfile
├── database/
│   ├── init/            00_roles.sh · 01_schema.sql · 02_indexes.sql · 03_seed.sql · 04_grants.sql
│   └── seed/generate_seed.py
├── docs/                PRD · architecture · database · API · security
├── .github/workflows/ci.yml
├── docker-compose.yml · .env.example · README.md · .gitignore
```

## 2. Roadmap

Each milestone ends with: summary, changed-file list, tests run and passing, remaining work.

| # | Milestone | Deliverables | Done when |
|---|---|---|---|
| 1 | Backend setup + demo DB | `pyproject` (FastAPI, SQLAlchemy 2, pydantic-settings, sqlglot, pandas, pytest, ruff, mypy); app factory, config, error envelope, `/health`; init SQL, seed generator, roles; `docker-compose` with Postgres; `.env.example`, `.gitignore`, git init | `docker compose up postgres` seeds data; readonly role cannot `INSERT`; `/health` green; pytest passes |
| 2 | Schema inspection + AI generation | SchemaService (+ cache, relevance selection), provider protocol + OpenAI/Gemini/Fake, prompt builder, structured output parsing with retry, `/schema/*`, `/queries/generate` | Unit tests with fake provider incl. malformed output; manual run with a real key returns sensible SQL |
| 3 | Validation + secure execution | SqlValidator, QueryExecutor, ResultProcessor, `/validate`, `/execute`, `/ask`; security test corpus (≈50 attacks) | All security tests reject; timeout test passes; integration tests against real Postgres |
| 4 | Next.js dashboard + SQL editor | App shell, theme, nav, Settings, Explorer, Workspace with Monaco + generate/execute flow, loading/error states | `tsc --noEmit`, lint, build pass; workspace end-to-end against backend |
| 5 | Results + visualisations | Data table (sort, pagination, CSV export), ChartRecommender, Recharts panel, explanation panel, timing | Recommender unit tests; component tests |
| 6 | Conversation + history | Alembic models, conversation context in prompts, history & saved queries pages, dashboard stats | Follow-up test with fake provider; history persists across restart |
| 7 | Testing, Docker, deploy | Backend/frontend Dockerfiles, full compose, GitHub Actions, README with diagrams/screenshots/demo queries, SECURITY.md | `docker compose up` from clean clone works; CI green |
| 8+ | Advanced | SQL repair loop, CSV upload, EXPLAIN cost/monitoring, eval framework, BYO DB | Each with tests |

## 3. Key decisions (proposed)
- **Sync SQLAlchemy + psycopg 3** in a threadpool rather than async — simpler, adequate for this load, and SQLAlchemy inspection is sync anyway.
- **Generate and execute are separate** to allow human review/edits; `/ask` for one-shot.
- **Rule-based chart recommendation** (deterministic, testable) rather than asking the LLM.
- **No Redis in MVP** — introduced only if CSV ingestion or eval runs need background jobs.
- **No user auth in MVP** — single-user demo; noted as a production gap in SECURITY.md.
