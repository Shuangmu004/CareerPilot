## Context

CareerPilot 后端已经有 `JsonStore`、`PostgresStore`、AI provider 配置、AI cache、生产 readiness 检查和 JSON 导入脚本，但这些能力还没有形成完整生产架构：

- `PostgresStore` 当前主要是 `careerpilot_records(collection, id, payload JSONB)` 兼容层，适合第一阶段迁移，不适合作为长期业务 schema。
- `JsonStore` 仍可能在非生产路径被当作主数据源，前端看到的数据仍来自 `/api/*` 背后的 store 选择。
- Redis 当前只在 runtime config/health 中露出，没有实际承载缓存、锁、限流或幂等。
- AI runtime 已支持 provider/model/key/base URL/output mode，但需要把真实 API 调用、缓存命中、重试、超时、结构化校验和调用记录串成一条可靠路径。

用户明确希望“把给你的 PG 用上、Redis 也用上、AI 服务接入 API、建库建表、把原来前端 JSON 的存储全部改掉”。因此本变更以生产后端基础设施为目标，而不是继续做临时兼容层。

## Goals / Non-Goals

**Goals:**

- 生产环境使用 Postgres 作为唯一业务持久化 store。
- 建立明确业务表，覆盖 jobs、analyses、resumes、versions、applications、application events、AI outputs、evidence、exports 和 AI call records。
- 提供可重复运行的 schema 初始化/迁移脚本，并支持从现有 JSON 文件显式导入到 Postgres。
- 保持前端 API 合同不变，前端不再感知 JSON 文件存储。
- Redis 用于 AI 结果缓存、请求幂等/锁、轻量限流和健康检查。
- AI provider API 走真实配置，生产环境禁止 mock/fallback 输出。
- `/api/config/status` 和 `/api/config/health` 显示 Postgres/Redis/AI 是否真正启用，并且不泄露密钥或 DSN。
- 测试覆盖 store 合同、schema 初始化、JSON 导入、Redis fallback、AI runtime 和生产门禁。

**Non-Goals:**

- 不引入用户账号、多租户、权限系统。
- 不把 PDF/HTML 导出二进制文件存入 Postgres；导出文件仍保留在 exports 目录，数据库存元数据。
- 不在本变更中改前端 API 调用路径。
- 不要求 Redis 成为业务数据持久层。
- 不把真实数据库密码、Redis 密码或 AI key 写入仓库。

## Decisions

### Decision 1: Postgres 使用明确业务表，保留 JSONB 辅助列

选择：

- 建立 `careerpilot_jobs`、`careerpilot_job_analyses`、`careerpilot_resumes`、`careerpilot_resume_versions`、`careerpilot_applications`、`careerpilot_application_events`、`careerpilot_match_reports`、`careerpilot_ai_suggestions`、`careerpilot_strategy_reports`、`careerpilot_job_priority_scores`、`careerpilot_interview_prep_packs`、`careerpilot_evidence_items`、`careerpilot_evidence_candidates`、`careerpilot_evidence_usages`、`careerpilot_pdf_exports`、`careerpilot_ai_call_records` 等表。
- 高频筛选/关联字段使用显式列，例如 `job_id`、`resume_id`、`status`、`source`、`provider`、`model`、`created_at`、`updated_at`。
- 复杂嵌套内容使用 `payload JSONB NOT NULL` 或明确 JSONB 字段，例如 resume content、rewrite plan、evidence arrays。
- 每张表都以 `id TEXT PRIMARY KEY` 对齐现有 Pydantic model id，降低迁移风险。

理由：

- 单表 JSONB 已经满足兼容，但不利于索引、统计、筛选和后续维护。
- 完全关系化拆到每个子结构会显著扩大实现量，尤其是 resume content、AI 输出和 evidence 结构。
- “显式列 + JSONB payload”能在生产可查询性和 Pydantic 结构演进之间取得平衡。

替代方案：

- 继续使用 `careerpilot_records` 单表。实现快，但不符合“建库建表”和生产可维护性目标。
- 全量关系化拆表。数据库范式更强，但当前业务模型仍在快速演进，成本和迁移风险过高。

### Decision 2: 新增 `PostgresRelationalStore`，保留 `PostgresStore` 作为迁移兼容工具

选择：

- 新增生产 store，例如 `PostgresRelationalStore`，实现现有 `BaseStore` 协议。
- 旧 `PostgresStore` JSONB 单表可以保留给迁移测试或短期回滚，但生产配置默认指向 relational store。
- `choose_store()` 在 `APP_ENV=production` 时必须使用 Postgres relational store，否则 fail fast。
- 本地开发可继续使用 JSON store，但只作为 dev fallback；README 明确不用于生产。

理由：

- 不破坏现有 API/service 调用边界。
- 允许逐步迁移：先实现合同一致，再优化 service 级查询。
- 避免一次性把 `CareerPilotService` 全部改成 SQL 查询。

替代方案：

- 直接删除 JSON store。生产更硬，但会破坏大量本地测试和开发启动。
- 把 service 全部改为 repository/query 方法。长期更好，但当前变更范围会过大。

### Decision 3: Schema 脚本应可重复执行，迁移脚本显式执行

选择：

- `backend/scripts/init_db.py` 创建所有表、索引和必要扩展；重复执行不得破坏数据。
- `backend/scripts/import_json_to_postgres.py` 从指定 JSON 文件读取 `ApiState`，按表 upsert，不自动 seed。
- 应用启动只做 schema readiness 检查或可选初始化，不自动导入 JSON。
- 导入脚本输出记录数量和 collection/table 统计，不输出 DSN 或密码。

理由：

- 自动导入 JSON 容易覆盖生产数据。
- 显式迁移更容易审计和回滚。
- 可重复 schema 初始化便于部署脚本和本地重试。

### Decision 4: Redis 用于运行时能力，不承担最终业务事实

选择：

- Redis key namespace 使用 `careerpilot:<env>:...`。
- AI exact cache 写入 Redis，支持 TTL，key 由 provider/model/purpose/input hash 组成。
- AI 生成类请求使用短 TTL lock 防止重复并发生成同一目标资源。
- 对 AI API 请求增加轻量限流计数器，例如 per provider / per endpoint / per minute。
- Redis 不可用时：
  - 本地开发可降级到 in-memory cache/lock。
  - 生产环境如果配置要求 Redis，则 readiness fail fast。

理由：

- AI 结果缓存和锁非常适合 Redis。
- Redis 不应成为 job/resume/application 的事实来源。
- 本地开发不应因为没 Redis 而无法启动。

替代方案：

- 把缓存继续放本地文件或内存。部署后多进程不一致，无法可靠限流。
- 用 Postgres 实现所有缓存/锁。可行但会增加数据库写压力和锁复杂度。

### Decision 5: AI provider API 统一走 OpenAI-compatible 请求模型

选择：

- 保留 `AI_PROVIDER`、`AI_MODEL`、`CAREERPILOT_AI_BASE_URL`、`OPENAI_API_KEY` / `CAREERPILOT_AI_API_KEY` / `DASHSCOPE_API_KEY` 等配置。
- Provider adapter 统一接收 prompt 和 purpose，输出 raw text/json，随后进入既有 Pydantic validator。
- 生产环境要求：
  - provider 不能是 mock/mock-fail/mock-invalid。
  - API key 必须配置。
  - `AI_OUTPUT_MODE=strict`。
  - AI 输出不合法时失败并记录，不生成 fallback 业务结果。
- 所有 AI 调用记录写入 `careerpilot_ai_call_records`，包括 provider、model、purpose、status、cache hit、latency、sanitized error、output summary。

理由：

- 当前项目已有结构化输出约束和 AI call records 概念，应继续强化而不是绕开。
- OpenAI-compatible base URL 能覆盖 OpenAI、DashScope 兼容模式和其他网关。
- 严格模式能防止伪造业务内容。

替代方案：

- 每个 provider 写完全独立实现。更灵活，但重复请求/重试/校验逻辑。
- 在 provider 内直接返回业务 model。会把网络层和业务校验耦合起来。

## Risks / Trade-offs

- [Risk] 从 JSONB 单表迁移到多表可能漏字段。→ Mitigation: 每个 model 增加 round-trip store 合同测试，`ApiState -> Postgres -> ApiState` 必须等价。
- [Risk] 真实 PG/Redis/AI 依赖让 CI 不稳定。→ Mitigation: 普通测试使用 fake/in-memory；真实集成测试通过 `TEST_DATABASE_URL`、`TEST_REDIS_URL`、`TEST_AI_API_ENABLED` 显式启用。
- [Risk] 生产环境配置错误导致启动失败。→ Mitigation: readiness/status 给出明确缺失项，错误消息不泄露凭证。
- [Risk] Redis 缓存返回过期 AI 结果。→ Mitigation: cache key 包含 model、purpose、schema version 和 input hash；支持清缓存 endpoint。
- [Risk] AI provider 响应格式漂移。→ Mitigation: 所有输出必须通过 Pydantic validator，失败记录 `ai_call_records` 并返回可解释错误。
- [Risk] 前端仍显示旧数据但后端换 store。→ Mitigation: 不改 API 合同；迁移后用 API 合同测试和页面工作流测试验证。

## Migration Plan

1. 新增 Postgres relational schema 和初始化脚本。
2. 新增 `PostgresRelationalStore` 并通过现有 `BaseStore` 合同测试。
3. 扩展 JSON 导入脚本，把 `ApiState` 导入 relational tables，重复运行使用 upsert。
4. 调整 `choose_store()`，生产环境强制 Postgres relational store，本地保留 JSON fallback。
5. 新增 Redis runtime adapter，接入 AI exact cache、lock 和限流。
6. 调整 AI provider adapter，确保真实 API、Redis cache、strict validation 和 call records 串联。
7. 更新 `/api/config/status`、`/api/config/health`、README 和 Settings 状态文案。
8. 运行普通测试；在有 `TEST_DATABASE_URL` / `TEST_REDIS_URL` / AI test env 时运行集成测试。
9. 部署步骤：
   - 设置 `DATABASE_URL`、`REDIS_URL`、AI provider/key/model。
   - 运行 `backend/scripts/init_db.py`。
   - 如有真实旧 JSON 数据，运行 `backend/scripts/import_json_to_postgres.py --json <path>`。
   - 启动 API，确认 `/api/config/status` production readiness ready。

Rollback:

- 如果 schema 迁移失败，保留旧 JSON 文件，不执行导入或不切换生产流量。
- 如果 Redis 失败，本地可临时关闭 Redis required；生产修复 Redis 配置后再启动。
- 如果 AI provider 失败，生产不应回退 mock；应修复 key/base URL/model 或降级对应 AI 功能入口。

## Open Questions

- 用户提供的真实 Postgres 连接信息是否已经写入 `.env`，以及数据库用户是否有 `CREATE TABLE` 权限？
- Redis 是否必须在生产 readiness 中强制 required，还是允许第一版只作为 AI cache 增强能力？
- AI provider 最终使用 OpenAI、DashScope 还是 OpenAI-compatible 网关作为默认生产 provider？
- 是否需要同时支持从旧 `careerpilot_records` JSONB 单表迁移到新 relational tables？
