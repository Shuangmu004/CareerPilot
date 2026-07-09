## Why

当前 CareerPilot 已经有求职助手的主要页面和后端能力，但现有链路里仍混有历史规则降级数据、不可完整管理的业务记录、英文状态文案和部分未接入前端的接口能力。用户看到大量“AI 建议”时无法判断是否真实来自 DashScope，影响项目可信度，也会让上线前验收不可靠。

本次变更只完善现有功能，不新增业务模块。目标是把已有岗位、简历、AI 建议、素材、投递、PDF 和策略链路补齐为可上线、可追踪、可清理、可中文展示的闭环。

## What Changes

- 补齐现有业务对象的增删改查和前端入口，包括简历、简历版本、AI 建议、素材、投递、投递事件、PDF 导出记录和生成型 AI 记录的必要删除/清理能力。
- 清理并阻断历史规则/假 AI 建议：`ai_call_id` 为空或来源不可追踪的建议不得再作为正式 AI 建议展示。
- 简历 AI 建议改为真实 AI-only 链路，生成时必须调用配置的真实 provider，并保存 `ai_call_id`、provider、model 和失败原因；失败时明确报错，不生成规则占位建议。
- 检查并加固 JD 分析、匹配报告、简历建议、策略报告、岗位优先级、面试准备包和素材抽取等现有 AI 功能，确保正式输出可追踪，不把 fallback/rules 包装成 AI 成功结果。
- 前端把已有后端能力全部接上：列表中的编辑、删除、归档、恢复、重命名、复制、回滚、下载、清理等操作都必须有真实 API 调用和中文状态反馈。
- 全页面展示中文化：按钮、页头、状态值、枚举值、AI 元信息、简历预览标题和错误提示都不得直接暴露英文内部枚举。
- Settings 页面继续保留上线检查，并明确提示当前 AI 是否 strict、是否真实 provider、是否存在历史不可追踪建议。
- 不增加新页面或新业务方向，只完善当前桌面 Web 版已有页面和后端工作流。

## Capabilities

### New Capabilities

- `existing-workflow-crud-completeness`: 约束现有业务对象必须具备可用的管理接口和前端操作入口，避免记录只能新增不能编辑、删除或清理。
- `ai-only-traceable-outputs`: 约束正式 AI 输出必须来自真实 AI provider，并具备调用记录、状态和失败原因；历史假 AI 数据必须可清理且不能继续展示为正式结果。
- `localized-desktop-workflows`: 约束桌面 Web 的可见文案、状态、枚举和简历预览标题必须中文化，并且所有操作有中文反馈。
- `end-to-end-existing-flow-integrity`: 约束现有岗位、简历、匹配、建议、PDF、素材、投递和策略链路必须端到端可执行，不留空按钮、死链接或假成功。

### Modified Capabilities

- 无。

## Impact

- 后端：`backend/app/main.py`、`backend/app/services.py`、`backend/app/schemas.py`、`backend/app/store.py`、`backend/app/postgres_store.py`、`backend/app/runtime_config.py`。
- 前端：`frontend/src/main.jsx`、`frontend/src/styles.css`，以及重新构建后的 `frontend/dist`。
- 测试：补充 API contract、服务层、前端静态审计和打包 smoke 测试，覆盖 CRUD、AI-only、中文文案和现有链路。
- 数据：需要一次性清理 Postgres 中历史不可追踪的 AI 建议和规则降级输出；清理逻辑不得删除用户真实录入的简历、岗位、素材和投递记录。
- 配置：上线目标要求 `AI_PROVIDER=dashscope`、真实 API key、`AI_OUTPUT_MODE=strict`、Postgres store 可用；本地开发可以启动，但不应把规则结果显示为正式 AI 成果。
