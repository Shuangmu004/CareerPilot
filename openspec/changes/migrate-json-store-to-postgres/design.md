## Context

当前后端围绕 `JsonStore` 工作，`CareerPilotService` 通过以下接口访问数据：

- `load()`
- `save(state)`
- `get_item(collection, id)`
- `upsert_item(collection, item)`
- `delete_item(collection, id)`
- `update_item(collection, id, updater)`

这让迁移有一个天然边界：只要新增的 `PostgresStore` 实现相同接口，API 路由和前端大部分可以保持不变。当前 `ApiState` 包含多个集合，且每个 Pydantic model 都已经能 JSON 序列化，因此第一阶段适合采用“每个集合一张表 + JSONB payload”的方式，而不是立刻做完全关系化拆表。

## Goals / Non-Goals

**Goals:**

- 新增 Postgres store，实现与 `JsonStore` 兼容的数据访问接口。
- 根据环境变量选择 `PostgresStore` 或 `JsonStore`。
- 提供初始化表结构的脚本。
- 提供从 JSON 文件导入 Postgres 的迁移脚本。
- 保持现有 API 合同和前端行为不变。
- Settings/配置状态能显示当前业务存储是否启用 Postgres。

**Non-Goals:**

- 不在第一版做完整关系化 schema，如 jobs 表拆字段、resume_content 拆子表。
- 不引入复杂权限、多租户、软删除、审计日志。
- 不把 PDF 文件存入数据库。
- 不把数据库密码写入仓库文件。
- 不要求 Redis 参与本变更。

## Decisions

### Postgres 第一版采用 JSONB payload 表

建议表结构：

```sql
CREATE TABLE careerpilot_records (
  collection TEXT NOT NULL,
  id TEXT NOT NULL,
  payload JSONB NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now(),
  updated_at TIMESTAMPTZ DEFAULT now(),
  PRIMARY KEY (collection, id)
);

CREATE INDEX idx_careerpilot_records_collection
  ON careerpilot_records (collection);
```

理由：

- 当前 Pydantic 模型已经稳定，JSONB 可以低成本保留结构。
- 服务层不需要一次性重写大量业务查询。
- 后续如果需要统计或搜索，可以逐步把高频字段拆成列或建 JSONB 索引。

备选方案：为每个业务实体设计关系化表。该方案更“数据库原生”，但会显著增加迁移、联表、测试和字段演进成本，不适合当前阶段。

### 保持 Store 接口兼容

新增 `BaseStore` 协议或抽象类，`JsonStore` 与 `PostgresStore` 都实现同一组方法。`CareerPilotService` 构造函数接受这个抽象，而不是写死 `JsonStore` 类型。

理由：最小化改动面，确保现有 API 测试可以直接复用。

### 根据配置选择 store

建议配置：

- `CAREERPILOT_STORE=json|postgres`
- `DATABASE_URL=postgresql://...`

选择策略：

```text
CAREERPILOT_STORE=postgres 且 DATABASE_URL 可用
  -> 使用 PostgresStore
否则
  -> 使用 JsonStore
```

如果 Postgres 连接失败，开发环境可以 fallback 到 JSON；生产环境可以通过配置选择 fail fast。

### 迁移脚本独立于应用启动

新增脚本：

- `backend/scripts/init_db.py`：创建表结构。
- `backend/scripts/import_json_to_postgres.py`：读取现有 JSON，导入到 Postgres。

应用启动不自动导入 JSON。

理由：自动导入容易造成重复数据、覆盖用户数据或启动变慢。迁移应是显式操作。

### 测试优先使用 fake/in-memory 或临时 Postgres

由于本地/CI 不一定有 Postgres，测试分两层：

- Store 合同测试：使用 `JsonStore` 和可替代的临时 store 测接口一致性。
- Postgres 集成测试：当 `TEST_DATABASE_URL` 存在时才运行真实数据库测试。

理由：不让普通测试依赖外部数据库，同时保留真实数据库验证路径。

## Risks / Trade-offs

- [Risk] JSONB 表不能充分体现关系型查询能力。→ Mitigation: 第一阶段目标是可靠持久化和低风险迁移，后续可逐步关系化高频实体。
- [Risk] Postgres 连接失败影响启动。→ Mitigation: 配置 `CAREERPILOT_STORE` 和 fallback 策略，开发默认 JSON。
- [Risk] JSON 导入重复。→ Mitigation: 使用 `(collection, id)` 主键 upsert，脚本输出导入统计。
- [Risk] payload schema 演进导致旧数据不兼容。→ Mitigation: 继续通过 Pydantic `ApiState` / model validation 读取，必要时增加轻量迁移函数。
- [Risk] 数据库密码泄露。→ Mitigation: 只从环境变量读取，日志和状态接口不输出完整 DSN。

## Migration Plan

1. 新增 store 抽象和合同测试。
2. 调整 `JsonStore` 实现抽象接口。
3. 新增 Postgres 依赖和 `PostgresStore`。
4. 新增数据库初始化脚本。
5. 新增 JSON 导入 Postgres 脚本。
6. 调整 `default_store()` 或服务启动逻辑，根据配置选择 store。
7. 更新 `/api/config/status`，显示当前业务 store 模式。
8. 运行现有 API 测试，确保前端 API 合同不变。
9. 在配置了 `TEST_DATABASE_URL` 或真实 `DATABASE_URL` 时运行 Postgres 集成验证。

回滚方式：把 `CAREERPILOT_STORE` 改回 `json` 或移除 `DATABASE_URL`，应用继续使用本地 JSON store。

## Open Questions

- 第一版是否安装 `psycopg[binary]` 作为唯一数据库依赖，还是引入 SQLAlchemy？
- 是否需要在导入脚本中清空目标表，还是只做 upsert？
- 生产环境 Postgres 是否允许应用直接公网连接，还是后续通过内网/SSH tunnel/Nginx 网络策略处理？
