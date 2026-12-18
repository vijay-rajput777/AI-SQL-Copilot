# AI SQL Copilot — Product Requirements Document

**Status:** Draft v1 · **Date:** 2026-12-19

## 1. Problem

Analysts, PMs and engineers who need answers from a relational database must either know SQL well, know the schema well, or wait on someone who does. Generic chatbots can write SQL but have no schema awareness, no safety guarantees and no execution loop.

## 2. Goal

A developer-grade web app that turns a natural-language question into a **validated, read-only SQL query**, executes it safely against PostgreSQL, and returns results, a recommended chart and a plain-English explanation — with conversational follow-ups and history.

Secondary goal: be a portfolio piece that demonstrates LLM integration, secure SQL execution, clean backend architecture and a polished frontend.

## 3. Users

| Persona | Need |
|---|---|
| Business analyst | Ask questions without writing SQL; export/visualise results |
| Developer / data engineer | Draft complex SQL fast, then edit it in a real editor |
| Interviewer / reviewer | See security, architecture and testing done properly |

## 4. Scope

### MVP (Milestones 1–7)
- **F1 Demo database** — preloaded e‑commerce Postgres DB (customers, products, orders, order_items, payments), thousands of rows.
- **F2 Schema explorer** — list tables, columns, types, PKs/FKs, row counts, sample rows.
- **F3 NL → SQL** — question + relevant schema → LLM → structured JSON `{sql, explanation, tables_used, assumptions, confidence}`.
- **F4 Provider abstraction** — OpenAI and Gemini behind one interface, selectable per request/settings; a deterministic fake provider for tests.
- **F5 SQL validation** — SQLGlot AST validation: single `SELECT`/`WITH` statement only, table/schema allowlist, function denylist, auto‑`LIMIT`.
- **F6 Secure execution** — read-only DB role, read-only transaction, `statement_timeout`, row cap, returns columns/rows/timing.
- **F7 Workspace UI** — NL input, Generate, Monaco SQL editor, Execute, results table, chart panel, explanation, timing, errors.
- **F8 Chart recommendation** — rule-based on result shape (time series → line, category+measure → bar, share → pie, two measures → scatter, else table).
- **F9 Conversation context** — follow-ups use prior turns (question + SQL + result summary) of the same conversation.
- **F10 Query history** — every generation/execution persisted; re-run, save/star, rename.
- **F11 Settings** — provider/model, max rows, timeout, theme.

### Advanced (post‑MVP)
- A1 SQL error analysis & AI fix suggestion (feed DB error back to LLM, re-validate).
- A2 CSV upload → loaded into an isolated `uploads` schema, then queryable.
- A3 Execution monitoring: `EXPLAIN` cost estimate before run, latency/row metrics dashboard.
- A4 Evaluation framework: golden question → expected-result set; scores execution accuracy per provider.
- A5 Bring-your-own database connection (server-side stored, encrypted, never sent to frontend).

### Out of scope
Write queries of any kind, multi-tenant auth/billing, non-Postgres target DBs (designed for, not built), fine-tuning.

## 5. Functional requirements (key acceptance criteria)

| ID | Criterion |
|---|---|
| F3 | "Top 10 customers by total spending" produces a JOIN + GROUP BY + ORDER BY + LIMIT query that executes and returns 10 rows |
| F3 | Malformed model output (non-JSON, missing `sql`) → retried once, then a clean `422` error, never a crash |
| F5 | `DROP`, `INSERT`, `UPDATE`, `DELETE`, `ALTER`, `CREATE`, `GRANT`, `COPY`, `;`-stacked statements, `pg_sleep`, `pg_read_file`, `dblink`, access to `pg_catalog`/`information_schema` → rejected with a reason |
| F5 | Query without LIMIT gets `LIMIT max_rows` injected; larger LIMIT is clamped |
| F6 | Query exceeding timeout is cancelled and reported as `QUERY_TIMEOUT` |
| F6 | Even if validation were bypassed, the DB role cannot write (defence in depth) |
| F9 | "Now only for 2024" after a previous question modifies the prior query rather than starting over |
| F10 | History survives backend restart |

## 6. Non-functional requirements
- **Security:** credentials only in backend env; LLM SQL never executed unvalidated; app DB (history) and analytics DB use different roles.
- **Performance:** p95 execution overhead < 50 ms beyond query time; UI shows progress for LLM calls (typically 1–5 s).
- **Reliability:** every external failure (LLM, DB) mapped to a typed error code.
- **Quality:** typed Python (mypy-clean), TS strict, ≥ 80 % backend coverage on services, CI on every push.
- **Portability:** `docker compose up` brings up everything.

## 7. Success metrics (for the demo)
- ≥ 85 % execution accuracy on the bundled eval set (≈30 questions) with the default provider.
- 100 % rejection on the security test corpus.
- Cold start to first answer in < 5 minutes from clone.

## 8. Risks
| Risk | Mitigation |
|---|---|
| LLM hallucinates columns | Schema-grounded prompt + validation against real schema + error-repair loop (A1) |
| Prompt injection via question text | LLM output treated as untrusted; validator + read-only role are the real guarantees |
| Large schemas exceed context | Relevance-based table selection (keyword + FK expansion) |
| API cost/quotas | Fake provider for tests; small default models; response caching optional |
