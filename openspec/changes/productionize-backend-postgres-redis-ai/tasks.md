## 1. Test Baseline And Contracts

- [x] 1.1 Add failing tests that production mode rejects JSON fallback and requires Postgres relational storage.
- [x] 1.2 Add failing schema tests that assert required Postgres tables and indexes are created idempotently.
- [x] 1.3 Add failing store contract tests for `PostgresRelationalStore` covering every `ApiState` collection.
- [x] 1.4 Add failing JSON import tests proving repeated imports upsert without duplicates.
- [x] 1.5 Add failing config/status tests proving `/api/config/status` and `/api/config/health` hide DSN/password/API keys.
- [x] 1.6 Add Redis runtime tests with a fake adapter and optional `TEST_REDIS_URL` integration path.
- [x] 1.7 Add AI runtime tests for real-provider config gates, strict output validation, cache hit records, retry/timeout metadata, and sanitized errors.

## 2. Postgres Schema And Store

- [x] 2.1 Define Postgres table DDL for all core collections listed in `production-postgres-persistence`.
- [x] 2.2 Add indexes for high-frequency lookup fields such as `job_id`, `resume_id`, `application_id`, `status`, `source`, `provider`, `model`, and `created_at`.
- [x] 2.3 Implement idempotent schema initialization in `backend/scripts/init_db.py` or a dedicated schema module.
- [x] 2.4 Implement `PostgresRelationalStore` with the existing `BaseStore` methods.
- [x] 2.5 Preserve model round-trip behavior by validating all loaded rows through existing Pydantic models.
- [x] 2.6 Update `choose_store()` so production requires Postgres relational storage and local development can still use JSON fallback.
- [x] 2.7 Keep the old JSONB `PostgresStore` only as a migration/compatibility utility or remove it if fully superseded by tests.

## 3. JSON-To-Postgres Migration

- [x] 3.1 Update `backend/scripts/import_json_to_postgres.py` to import `ApiState` into relational tables.
- [x] 3.2 Ensure import validates JSON through existing schemas before writing any records.
- [x] 3.3 Ensure import is idempotent and uses upsert semantics.
- [x] 3.4 Print collection/table counts without printing credentials or full DSNs.
- [x] 3.5 Document migration commands and rollback expectations.

## 4. Redis Runtime Services

- [x] 4.1 Add a Redis client dependency and a small Redis runtime adapter interface.
- [x] 4.2 Implement Redis-backed AI exact cache with TTL, namespace, provider/model/purpose/schema/input-hash keys.
- [x] 4.3 Implement in-memory fallback adapter for local development only.
- [x] 4.4 Implement Redis-backed locks for duplicate concurrent AI generation contexts.
- [x] 4.5 Implement Redis-backed lightweight AI rate-limit counters.
- [x] 4.6 Update `/api/ai/cache` and related service code to clear Redis cache when active.
- [x] 4.7 Update health/status reporting to distinguish configured, active, fallback, and failed Redis states.

## 5. Real AI API Runtime

- [x] 5.1 Audit existing provider code and identify all AI workflows that must use the shared runtime path.
- [x] 5.2 Implement or harden OpenAI-compatible provider request handling with configured base URL, model, API key, timeout, and retry count.
- [x] 5.3 Preserve DashScope-compatible configuration where supported by current env variables.
- [x] 5.4 Enforce production gates: no mock providers, API key required, strict output mode required.
- [x] 5.5 Check Redis cache before external provider calls and write validated successful results back to cache.
- [x] 5.6 Ensure every AI call or cache hit creates a sanitized `AiCallRecord` in Postgres.
- [x] 5.7 Ensure invalid provider output fails validation and does not create fallback business artifacts in production.
- [x] 5.8 Ensure provider errors, timeouts, and retries return deterministic user-facing errors without leaking keys or headers.

## 6. Runtime Configuration, API Status, And Documentation

- [x] 6.1 Update `runtime_config_status()` to report storage mode, Postgres relational readiness, Redis runtime state, AI provider readiness, and production readiness checks.
- [x] 6.2 Update `runtime_health_status()` to perform bounded TCP/adapter health checks for Postgres and Redis.
- [x] 6.3 Update Settings page data mapping only if existing status fields are renamed or expanded.
- [x] 6.4 Update `backend/app/README.md` with required environment variables and safe placeholder examples.
- [x] 6.5 Ensure `.env` examples or docs never include real database, Redis, or AI credentials.

## 7. Verification

- [x] 7.1 Run `backend/.venv/bin/pytest tests/test_store_contract.py -q`.
- [x] 7.2 Run the full backend test suite with JSON local fallback enabled.
- [x] 7.3 If `TEST_DATABASE_URL` is configured, run Postgres relational store and migration integration tests. (`TEST_DATABASE_URL` not configured in this session; optional tests skipped.)
- [x] 7.4 If `TEST_REDIS_URL` is configured, run Redis cache/lock/rate-limit integration tests. (`TEST_REDIS_URL` not configured in this session; fake adapter tests passed.)
- [x] 7.5 If AI test credentials are explicitly enabled, run a smoke test against the configured AI provider. (`TEST_AI_API_ENABLED` not configured in this session.)
- [x] 7.6 Run frontend static/build checks to ensure status/config UI still compiles.
- [x] 7.7 Manually inspect `/api/config/status` and `/api/config/health` output for readiness accuracy and secret redaction.
