## Why

CareerPilot 上线后的核心卖点是 AI 求职辅助，用户需要明确知道结果是否来自真实 AI 生成。当前规则降级结果可以继续进入匹配报告、简历定制和导出流程，容易让生产用户把兜底规则结果误认为正式 AI 结果，影响可信度。

同时，AI 接口失败、限流、超时、输出结构不合法等问题在线上不可避免，系统仍需要保留内部诊断和开发兜底能力，方便排查与测试。

## What Changes

- 增加生产环境 AI 输出策略：生产环境只把真实 AI 成功结果作为正式用户可用结果。
- 调整 AI 失败体验：AI 失败时前端显示明确失败状态、失败原因和重试入口，不自动把规则降级结果作为可继续使用的正式报告。
- 保留内部规则降级能力：开发、测试、诊断场景仍可生成规则报告，并记录 `fallback_reason`、`ai_call_id` 和调用状态。
- 增加环境配置：通过运行环境或显式配置区分生产严格模式与开发/测试降级模式。
- 更新测试覆盖：覆盖生产 AI 失败、开发降级、前端失败状态展示和重试流程。

## Capabilities

### New Capabilities

- `production-ai-output`: 约束生产环境 AI 结果展示、失败处理、内部降级记录和前端用户体验。

### Modified Capabilities

- 无

## Impact

- 后端 AI 匹配服务：`backend/app/services.py`、`backend/app/ai_engine.py`、`backend/app/schemas.py`
- 后端运行配置：`backend/app/runtime_config.py` 和 `.env` 配置读取
- 前端匹配报告与设置页：`frontend/src/main.jsx`
- 测试：`tests/test_services.py`、`tests/test_api_contract.py`、`tests/test_frontend_static.py`
- 文档：README 与前端 README 中的生产 AI 策略说明
