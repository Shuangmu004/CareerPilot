## Why

CareerPilot 已进入上线准备阶段，仓库中仍保留示例 JSON、自动种子数据、本地规则结果和 mock provider，这些会让生产环境看起来像真实数据但实际是占位内容。上线版本需要明确要求真实 Postgres 数据和真实 AI 接口，避免用户看到“林知远 / Nova AI”等样例数据或规则生成内容。

同时，测试仍需要可控数据和 mock 能力，否则每次测试都会依赖真实 AI 和远程数据库，成本高且不稳定。因此本变更要把生产运行和测试能力隔离，而不是简单删除所有测试工具。

## What Changes

- **BREAKING**: 生产环境不再允许 JSON fallback 作为业务存储，必须使用 Postgres。
- **BREAKING**: 生产环境不再自动写入种子岗位、简历或投递记录。
- **BREAKING**: 生产环境不再允许 `mock`、`mock-fail`、`mock-invalid` provider。
- **BREAKING**: 生产环境 JD 分析、匹配报告、简历建议必须走真实 AI provider；失败时返回失败状态或错误，不生成规则占位结果。
- 清空或移除仓库中的示例业务 JSON 和样例导出文件，避免上线包携带演示数据。
- 保留测试专用数据构造能力，但必须限定在 tests 或显式 test/local 环境中。
- 更新设置页和健康检查，让生产必需项缺失时明确显示不可上线。
- 更新文档，说明生产需要 Postgres、真实 AI key、strict AI 输出策略和空库启动流程。

## Capabilities

### New Capabilities

- `production-runtime-gates`: 约束生产环境的数据源、AI provider、种子数据和健康检查门禁。
- `ai-only-business-workflows`: 约束 JD 分析、匹配报告和简历建议在生产环境必须使用真实 AI 接口。

### Modified Capabilities

- 无

## Impact

- 后端启动与存储选择：`backend/app/store.py`、`backend/app/seed.py`、`backend/app/main.py`
- AI 配置和 provider 选择：`backend/app/ai_engine.py`、`backend/app/services.py`、`backend/app/schemas.py`
- 运行配置和健康检查：`backend/app/runtime_config.py`
- 仓库数据和导出目录：`backend/data/careerpilot.json`、`backend/exports/*`
- 前端空状态、设置页和 AI 状态展示：`frontend/src/main.jsx`
- 测试数据构造：`tests/*`
- 文档：README、frontend README、backend README
