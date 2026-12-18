# AI SQL Copilot

Ask questions about a PostgreSQL database in plain English. The app generates SQL with an LLM, checks it, runs it safely as read-only, and shows the results with charts.

> Status: **Milestone 1 of 7**: backend skeleton and demo database. See [docs/](docs/) for the PRD, architecture, database design, API contracts and roadmap.

## Quick start

Requires Docker, and Python 3.12 for local backend development.

```powershell
Copy-Item .env.example .env   # then replace every change-me password
docker compose up -d --build
curl http://localhost:8000/api/v1/health
```

The API docs are at http://localhost:8000/docs. Postgres is on `localhost:5433`.

## Backend development

```powershell
cd backend
python -m venv .venv; .venv\Scripts\activate
pip install -e ".[dev]"
pytest              # integration tests run when the compose Postgres is up, otherwise they are skipped
ruff check .; mypy app tests
uvicorn app.main:app --reload
```

## Demo database

E-commerce schema `shop` in database `demo`: customers (2,000), products (200), orders (15,000, 2023–2025), order_items (~45k), payments (~17k). The seed data is the same on every fresh volume. To rebuild it from scratch: `docker compose down -v; docker compose up -d`.

## Security model (summary)

AI-generated SQL runs only as `copilot_readonly`. That role has `SELECT` on `shop` and nothing else. It also has read-only transactions by default, a 10 s statement timeout, and no access to the app database. App state uses a separate `copilot_app` role. See [docs/02-ARCHITECTURE.md](docs/02-ARCHITECTURE.md#4-sql-security-model-defence-in-depth).
