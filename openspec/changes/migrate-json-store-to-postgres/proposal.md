## Why

CareerPilot 已经接入真实 AI、PDF 导出和服务器基础设施配置，但核心业务数据仍保存在本地 JSON 文件中。下一阶段需要把岗位、简历、匹配报告、投递记录等数据迁移到 Postgres 持久化，让项目具备真实 Web 应用的后端工程含金量和部署可用性。

## What Changes

- 新增 Postgres 持久化能力，以环境变量 `DATABASE_URL` / `POSTGRES_*` 读取数据库连接。
- 新增 repository/store 抽象，使业务服务不直接依赖 JSON 文件实现。
- 新增 Postgres store，实现现有 `ApiState` 主要集合的读写：jobs、analyses、match_reports、ai_call_records、resumes、versions、suggestions、exports、applications。
- 保留 JSON store fallback：未配置数据库或数据库不可用时，本地开发仍可继续运行。
- 新增初始化/迁移脚本，用于创建表结构并可选导入当前 JSON 数据。
- 新增数据迁移验证，确保 JSON 导入 Postgres 后，现有 API 合同不变。
- 更新配置状态接口，让 Settings 页面能区分“Postgres 已配置”和“Postgres 当前作为业务存储启用”。
- 不把数据库密码写入源码、OpenSpec 或 README。

## Capabilities

### New Capabilities

- `postgres-persistence`: 覆盖 Postgres 连接、数据表初始化、JSON 到 Postgres 的迁移、store 抽象、fallback 策略和 API 兼容性。

### Modified Capabilities

- 无。

## Impact

- 后端新增数据库依赖、store/repository 实现、初始化脚本和测试工具。
- 后端服务构造方式会从固定 `JsonStore` 改为根据配置选择 `PostgresStore` 或 `JsonStore`。
- 现有 API 路由、前端调用和 PDF 导出接口保持兼容。
- 测试需要覆盖 JSON fallback、Postgres store、迁移导入和敏感配置脱敏。
- 前端只需轻量更新 Settings 文案，业务页面不应感知存储实现变化。
