# API Contracts (v1)

Base path `/api/v1`. JSON only. FastAPI also serves OpenAPI at `/docs`.

## Error envelope (all non-2xx)
```json
{ "error": { "code": "SQL_VALIDATION_FAILED", "message": "Write operations are not allowed: DROP", "details": {} } }
```
Codes: `VALIDATION_ERROR` 422, `SQL_VALIDATION_FAILED` 400, `LLM_OUTPUT_INVALID` 502, `LLM_PROVIDER_ERROR` 502, `QUERY_TIMEOUT` 408, `DB_EXECUTION_ERROR` 400, `NOT_FOUND` 404, `INTERNAL_ERROR` 500.

## Health & config
| Method | Path | Response |
|---|---|---|
| GET | `/health` | `{status, db: "ok", providers: ["openai","gemini"]}` |
| GET | `/settings` | `{default_provider, providers:[{name, models[], configured}], max_rows, timeout_ms}` (never keys) |

## Schema
| Method | Path | Response |
|---|---|---|
| GET | `/schema/tables` | `[{name, schema, row_count, comment}]` |
| GET | `/schema/tables/{name}` | `{name, comment, columns:[{name,type,nullable,pk,comment}], foreign_keys:[{column, ref_table, ref_column}], indexes:[...]}` |
| GET | `/schema/tables/{name}/sample?limit=20` | `QueryResult` |

## Queries
**POST `/queries/generate`**
```json
// request
{ "question": "Top 10 customers by total spending", "conversation_id": null, "provider": "openai", "model": null }
// response 200
{
  "conversation_id": "uuid",
  "message_id": "uuid",
  "sql": "SELECT c.customer_id, ... LIMIT 10",
  "explanation": "Joins customers to orders ...",
  "tables_used": ["customers", "orders"],
  "assumptions": ["Spending = sum of delivered/shipped order totals"],
  "confidence": 0.86,
  "validation": { "valid": true, "errors": [], "normalized_sql": "..." },
  "provider": "openai", "model": "...", "llm_latency_ms": 1820
}
```

**POST `/queries/validate`** – `{sql}` → `{valid, errors[], normalized_sql}`

**POST `/queries/execute`**
```json
// request
{ "sql": "SELECT ...", "conversation_id": "uuid", "message_id": "uuid" }
// response 200
{
  "run_id": "uuid",
  "result": {
    "columns": [{ "name": "customer_name", "type": "string" }, { "name": "total_spent", "type": "number" }],
    "rows": [["Ada Lovelace", 12450.5]],
    "row_count": 10, "truncated": false, "duration_ms": 34
  },
  "chart": { "type": "bar", "x": "customer_name", "y": ["total_spent"], "reason": "1 categorical + 1 numeric column" }
}
```

**POST `/queries/ask`** – generate + validate + execute in one call; response = generate fields + `result` + `chart`. Validation/DB errors return 200 with `status` and `error` so the UI can still show the SQL.

**POST `/queries/explain-result`** – `{run_id}` → `{summary}` (LLM narrative of the result, using only a capped sample of rows).

**POST `/queries/repair`** (A1) – `{sql, error_message, question}` → same shape as `/generate`.

## Conversations & history
| Method | Path | Notes |
|---|---|---|
| GET | `/conversations` | paginated |
| GET | `/conversations/{id}` | with messages |
| DELETE | `/conversations/{id}` | |
| GET | `/history?status=&q=&page=` | query runs |
| GET | `/saved-queries` · POST · PATCH `/{id}` · DELETE `/{id}` | |
| GET | `/stats` | totals, success rate, avg latency, by provider (dashboard) |

## Uploads (A2)
`POST /uploads/csv` (multipart) → `{table_name, columns, row_count}`; table created in `uploads` schema.
