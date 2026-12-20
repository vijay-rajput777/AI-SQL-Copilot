# Security

AI SQL Copilot runs SQL written by a language model (and edited by users) against a database. The
design assumes that SQL is **untrusted** and limits what it can do at four independent layers.

## Layers

1. **Prompt** – the model is told to write one read-only `SELECT`. This is a hint, never a control.
2. **Validator** (`backend/app/services/sql_validator.py`) – SQLGlot parses the statement and rejects
   anything that is not a single query: writes, DDL, `COPY`, `SET`, `SELECT INTO`, row locks, stacked
   statements, unknown or non-`shop` tables (including `pg_catalog` and `information_schema`), and
   dangerous functions (`pg_*`, `lo_*`, `dblink*`, `set_config`, …). `LIMIT` is added or clamped. What
   runs is the regenerated SQL, not the original text. `/execute` re-validates every time.
3. **Executor** – a read-only transaction with `SET LOCAL statement_timeout`, a fixed `search_path`,
   a row cap (`fetchmany(max+1)`), and rollback on exit.
4. **Database role** – `copilot_readonly` has `SELECT` on the `shop` schema only, read-only
   transactions by default, a role-level statement timeout, and no access to the app database.
   Even if layers 1–3 failed, writes are refused by Postgres.

Application state (history, conversations) lives in a separate database used by a separate role,
`copilot_app`, which cannot read the demo data.

## Tests

`backend/tests/unit/test_security_corpus.py` holds 60+ attack statements that must all be rejected.
`backend/tests/integration/` checks the real role privileges and timeout against Postgres.

## Secrets

Database URLs and API keys exist only in backend environment variables (`.env`, never committed).
`/settings` and `/health` report whether a key is configured, never its value. The frontend bundle
contains only `NEXT_PUBLIC_API_URL`.

## Known gaps (this is a demo, not a production service)

- **No authentication or authorisation.** Anyone who can reach the API can query the demo data and
  read all history. Put it behind an authenticating proxy, or add auth, before exposing it.
- **No rate limiting** on LLM calls or query execution; cost and load are unbounded.
- **Question and SQL text are sent to the configured LLM provider**, together with the schema (not
  row data). Do not point it at a schema you cannot share with that provider.
- **Stored history** contains the questions and SQL users typed.
- CORS allows only the configured origins, but there is no CSRF protection because there are no cookies.
- Resource limits are per query (timeout, row cap); concurrent heavy queries can still load the database.

## Reporting a vulnerability

Open a private security advisory on the repository, or contact the maintainer directly. Please do
not file public issues for exploitable bypasses of the validator.
