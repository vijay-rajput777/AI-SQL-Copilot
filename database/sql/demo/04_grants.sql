-- Least privilege for the role that runs AI-generated SQL.
-- Even if application-level validation were bypassed, this role cannot write.
REVOKE ALL ON DATABASE demo FROM PUBLIC;
GRANT CONNECT ON DATABASE demo TO copilot_readonly;

REVOKE ALL ON SCHEMA public FROM PUBLIC;

GRANT USAGE ON SCHEMA shop TO copilot_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA shop TO copilot_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA shop GRANT SELECT ON TABLES TO copilot_readonly;

ALTER ROLE copilot_readonly SET default_transaction_read_only = on;
ALTER ROLE copilot_readonly SET statement_timeout = '10s';
ALTER ROLE copilot_readonly SET idle_in_transaction_session_timeout = '30s';
ALTER ROLE copilot_readonly SET search_path = shop;
