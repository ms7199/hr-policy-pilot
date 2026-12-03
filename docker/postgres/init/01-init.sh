#!/usr/bin/env bash
# Runs once, when the Postgres data volume is first created.
# - creates the limited app role (non-owner, so Row-Level Security applies to it)
# - creates the test database
# - enables pgvector and grants privileges in both databases
# Production (Supabase) gets the same setup through a migration / SQL script.
set -euo pipefail

: "${APP_DB_USER:?APP_DB_USER must be set}"
: "${APP_DB_PASSWORD:?APP_DB_PASSWORD must be set}"

TEST_DB="${POSTGRES_DB}_test"

psql -v ON_ERROR_STOP=1 \
     --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     -v app_user="$APP_DB_USER" -v app_password="$APP_DB_PASSWORD" \
     -v test_db="$TEST_DB" <<'SQL'
CREATE ROLE :"app_user" LOGIN PASSWORD :'app_password'
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE DATABASE :"test_db";
SQL

for db in "$POSTGRES_DB" "$TEST_DB"; do
  psql -v ON_ERROR_STOP=1 \
       --username "$POSTGRES_USER" --dbname "$db" \
       -v app_user="$APP_DB_USER" -v db="$db" <<'SQL'
CREATE EXTENSION IF NOT EXISTS vector;

REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"db" TO :"app_user";
GRANT USAGE ON SCHEMA public TO :"app_user";

-- Tables are created later by migrations (owner role); give the app role
-- data access to them automatically, but never DDL.
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"app_user";
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO :"app_user";
SQL
done

echo "init: role '$APP_DB_USER', databases '$POSTGRES_DB' and '$TEST_DB' ready"
