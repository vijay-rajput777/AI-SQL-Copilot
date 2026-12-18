#!/bin/bash
# Runs once, on first start of an empty Postgres volume (docker-entrypoint-initdb.d).
# Creates roles and databases, then builds and seeds the demo database.
set -euo pipefail

: "${APP_DB_PASSWORD:?APP_DB_PASSWORD must be set}"
: "${READONLY_DB_PASSWORD:?READONLY_DB_PASSWORD must be set}"

PSQL=(psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER")

"${PSQL[@]}" --dbname postgres \
  -v app_pw="$APP_DB_PASSWORD" -v ro_pw="$READONLY_DB_PASSWORD" <<'EOSQL'
CREATE ROLE copilot_app LOGIN PASSWORD :'app_pw';
CREATE ROLE copilot_readonly LOGIN PASSWORD :'ro_pw' CONNECTION LIMIT 20;

CREATE DATABASE demo;
CREATE DATABASE copilot OWNER copilot_app;

-- Nobody connects anywhere unless explicitly granted.
REVOKE CONNECT ON DATABASE postgres FROM PUBLIC;
REVOKE CONNECT ON DATABASE copilot FROM PUBLIC;
GRANT CONNECT ON DATABASE copilot TO copilot_app;
EOSQL

"${PSQL[@]}" --dbname copilot <<'EOSQL'
REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA app AUTHORIZATION copilot_app;
ALTER ROLE copilot_app IN DATABASE copilot SET search_path = app;
EOSQL

for f in /docker-entrypoint-sql/demo/*.sql; do
  echo "demo <- $f"
  "${PSQL[@]}" --dbname demo -f "$f"
done
