## Why

当前后端仍以 JSON store 为主要开发路径，Postgres 只提供了 JSONB 单表兼容实现，Redis 也只停留在配置/健康检查层面。要把 CareerPilot 变成可长期运行的后端服务，需要把业务数据、AI 调用缓存/限流、以及真实 AI API 接入整理成可部署、可迁移、可观测的生产基础设施。

## What Changes

- **BREAKING**: 生产环境不再允许使用 JSON 文件作为业务数据源；`APP_ENV=production` 必须使用 Postgres。
- 将 Postgres 从单表 JSONB 兼容 store 升级为应用默认生产 store，提供明确建库建表、迁移、索引和合同测试。
- 保留 JSON store 仅作为本地开发/迁移源，不再作为前端或生产业务运行的主存储。
- 引入 Redis 作为后端运行时基础设施，用于 AI 结果缓存、幂等/锁、轻量限流和健康检查。
- 将 AI 服务接入真实 provider API，统一 OpenAI-compatible / DashScope-style 配置、请求、重试、超时、结构化输出校验和调用记录。
- 更新启动配置、README、健康检查和 Settings 可见状态，明确 Postgres/Redis/AI 是否真正作为运行时启用。
- 不改变前端 API 路由合同；前端继续调用现有 `/api/*`。

## Capabilities

### New Capabilities

- `production-postgres-persistence`: 定义生产环境 Postgres 业务存储、建表、迁移、JSON fallback 禁用和数据合同。
- `redis-runtime-services`: 定义 Redis 在 AI 缓存、锁/幂等、限流和健康检查中的运行时职责。
- `real-ai-api-runtime`: 定义真实 AI provider API 接入、结构化输出校验、调用记录、缓存和生产运行门禁。

### Modified Capabilities

- None.

## Impact

- Affected backend files:
  - `backend/app/store.py`
  - `backend/app/postgres_store.py`
  - `backend/app/ai_cache.py`
  - `backend/app/ai_engine.py`
  - `backend/app/runtime_config.py`
  - `backend/app/services.py`
  - `backend/app/main.py`
  - `backend/app/schemas.py`
  - `backend/scripts/init_db.py`
  - `backend/scripts/import_json_to_postgres.py`
  - new migration/schema scripts if needed
- Affected tests:
  - `tests/test_store_contract.py`
  - `tests/test_api_contract.py`
  - `tests/test_services.py`
  - new Postgres/Redis/AI runtime tests gated by environment variables where external services are required
- Dependencies likely affected:
  - Postgres driver remains required, currently `psycopg`.
  - Redis client dependency may be added.
  - AI HTTP client may continue using stdlib or be upgraded if already acceptable for the project.
- Runtime configuration affected:
  - `DATABASE_URL`
  - `CAREERPILOT_STORE`
  - `REDIS_URL`
  - `AI_PROVIDER`
  - `AI_MODEL`
  - `OPENAI_API_KEY` / `CAREERPILOT_AI_API_KEY` / DashScope-compatible variables
  - AI timeout/retry/output-mode variables
