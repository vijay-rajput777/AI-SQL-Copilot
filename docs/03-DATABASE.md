# Database Design

## 1. Demo database (`demo`, schema `shop`)

```mermaid
erDiagram
  customers ||--o{ orders : places
  orders ||--|{ order_items : contains
  products ||--o{ order_items : "sold as"
  orders ||--o{ payments : "paid by"

  customers {
    int customer_id PK
    text first_name
    text last_name
    citext email UK
    text city
    text state
    text country
    text segment "consumer|corporate|small_business"
    timestamptz created_at
  }
  products {
    int product_id PK
    text sku UK
    text name
    text category
    text subcategory
    numeric unit_price
    numeric unit_cost
    bool is_active
    timestamptz created_at
  }
  orders {
    int order_id PK
    int customer_id FK
    timestamptz order_date
    text status "pending|shipped|delivered|cancelled|returned"
    text channel "web|mobile|store"
    numeric shipping_cost
    numeric total_amount
  }
  order_items {
    int order_item_id PK
    int order_id FK
    int product_id FK
    int quantity
    numeric unit_price
    numeric discount
  }
  payments {
    int payment_id PK
    int order_id FK
    timestamptz paid_at
    numeric amount
    text method "card|paypal|bank_transfer|gift_card"
    text status "succeeded|failed|refunded"
  }
```

### Constraints & indexes
- FKs with `ON DELETE RESTRICT`; `CHECK` constraints on enums, `quantity > 0`, `unit_price >= 0`, `discount BETWEEN 0 AND 1`.
- Indexes: `orders(customer_id)`, `orders(order_date)`, `orders(status)`, `order_items(order_id)`, `order_items(product_id)`, `payments(order_id)`, `products(category)`, `customers(country, state)`.
- `COMMENT ON TABLE/COLUMN` for every object — the schema service feeds these comments into prompts, improving generation quality.

### Seed volume (generated deterministically, fixed random seed)
| Table | Rows |
|---|---|
| customers | 2,000 |
| products | 200 (≈10 categories) |
| orders | 15,000 spread over 2023‑01 → 2025‑12 with seasonality |
| order_items | ≈ 40,000 |
| payments | ≈ 15,500 (some failed/retried, refunds for returns) |

Seed is generated **inside Postgres** by `database/sql/demo/03_seed.sql` using `generate_series` and `setseed(0.42)`, so it is deterministic, needs no Python, and keeps the repo small. Actual counts: 2,000 / 200 / 15,000 / 45,225 / 17,158. `orders.total_amount` is computed from line items after insert so data stays consistent.

### Init scripts (`database/init/00_init.sh` creates roles and databases, then runs `database/sql/demo/*.sql` against `demo`)
1. `00_init.sh` – roles `copilot_app`, `copilot_readonly` (passwords from env), databases `demo` and `copilot`, `app` schema.
2. `01_schema.sql` – `shop` schema, tables, constraints, comments.
3. `02_indexes.sql`
4. `03_seed.sql`
5. `04_grants.sql` – readonly grants, `ALTER ROLE copilot_readonly SET default_transaction_read_only = on; SET statement_timeout = '10s'`.

## 2. App database (`copilot`, schema `app`, managed by Alembic)

| Table | Key columns |
|---|---|
| `conversations` | `id uuid PK`, `title`, `created_at`, `updated_at` |
| `messages` | `id`, `conversation_id FK`, `role (user/assistant)`, `content`, `sql`, `explanation`, `result_summary jsonb`, `created_at` |
| `query_runs` | `id`, `conversation_id FK null`, `question`, `sql`, `provider`, `model`, `status (success/validation_error/db_error/timeout)`, `error_code`, `error_message`, `row_count`, `duration_ms`, `llm_latency_ms`, `prompt_tokens`, `completion_tokens`, `created_at` |
| `saved_queries` | `id`, `name`, `question`, `sql`, `chart_spec jsonb`, `created_at` |

`query_runs` doubles as the monitoring source (A3) and powers the dashboard stats.
