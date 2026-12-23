# AI SQL Copilot

Ask questions about a PostgreSQL database in plain English. The app generates SQL with an LLM, validates it, runs it safely as read-only, and shows the results as a table and a chart.

## Screenshots

![Workspace with SQL editor and revenue chart](docs/screenshots/workspace.png)

| Dashboard | Schema explorer | Settings |
|---|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Schema explorer](docs/screenshots/explorer.png) | ![Settings](docs/screenshots/settings.png) |

The workspace shot shows hand-written SQL; no AI key was configured when it was captured.

## How it works

```mermaid
flowchart LR
  U[Browser<br/>Next.js] -->|REST| API[FastAPI]
  API --> LLM[OpenAI / Gemini]
  API --> V[SQL validator<br/>SQLGlot]
  V --> X[Executor<br/>read-only, timeout, row cap]
  X --> DEMO[(demo DB<br/>copilot_readonly)]
  API --> APPDB[(app DB<br/>history, conversations)]
```

Generating and running are separate steps, so you can review and edit the SQL first. Every run re-validates the SQL. Details: [docs/](docs/) (PRD, architecture, database, API) and [SECURITY.md](SECURITY.md).

## Features

- Natural language → SQL with an explanation, assumptions and a confidence score
- Follow-up questions that use earlier turns of the conversation as context
- Monaco SQL editor, validate button, Ctrl+Enter to run
- Results table with sorting, paging and CSV export; automatic bar / line / pie / scatter chart
- Schema explorer with columns, foreign keys and sample rows
- History of runs (searchable, filterable), saved queries, conversations, usage stats
- OpenAI and Gemini providers, plus a fake provider for tests
- Settings for provider, model, max rows, timeout and theme, saved in the browser; the server's limits are the ceiling

## Quick start (Docker)

Requires Docker.

```powershell
Copy-Item .env.example .env   # then replace every change-me password and add an API key
docker compose up -d --build
```

- App: http://localhost:3000
- API docs: http://localhost:8000/docs
- Postgres: `localhost:5433`

The backend applies its database migrations on start. Set `OPENAI_API_KEY` or `GEMINI_API_KEY` in `.env` to generate SQL; without a key you can still use the explorer and write SQL by hand. To rebuild the demo data from scratch: `docker compose down -v; docker compose up -d --build`.

## Demo database

E-commerce schema `shop` in database `demo`: customers (2,000), products (200), orders (15,000, 2023–2025), order_items (~45k), payments (~17k). Try:

- Top 10 customers by total spending
- Monthly revenue for 2024
- Which product categories sell best?
- *(follow-up)* Now only for customers in California

## Development

Backend (Python 3.12):

```powershell
cd backend
python -m venv .venv; .venv\Scripts\activate
pip install -e ".[dev]"
pytest                  # integration tests need the compose Postgres, otherwise they are skipped
ruff check .; mypy app
alembic upgrade head    # app-database migrations
uvicorn app.main:app --reload
```

Frontend (Node 20.9+; Node 22 recommended):

```powershell
cd frontend
npm ci
npm run dev             # http://localhost:3000, expects the backend on :8000
npm run typecheck; npm run lint; npm test; npm run build
```

`NEXT_PUBLIC_API_URL` (see `frontend/.env.example`) is the backend URL the browser calls.

CI (`.github/workflows/ci.yml`) runs lint, types, unit tests, integration tests against Postgres, the frontend checks and both Docker builds.

## Security model (summary)

AI-generated SQL runs only as `copilot_readonly`: `SELECT` on `shop`, read-only transactions, a statement timeout, no access to the app database. Before that, an AST validator allows a single `SELECT` over known tables and blocks dangerous functions. There is **no user authentication** in this demo. See [SECURITY.md](SECURITY.md).

## Status

Milestones 1–7 of [the roadmap](docs/05-STRUCTURE-AND-ROADMAP.md) are implemented. Not yet built: SQL repair loop, CSV upload, EXPLAIN cost, eval framework, bring-your-own database (milestone 8).
