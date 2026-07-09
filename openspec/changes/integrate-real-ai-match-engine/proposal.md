## Why

CareerPilot 目前已经有岗位-简历匹配报告和定制简历版本生成，但核心分析仍是确定性规则，AI 可信度和项目含金量不足。下一阶段需要把“规则匹配”升级为可配置、可验证、可降级的真实 AI 匹配引擎，让项目体现完整的 AI 应用工程能力。

## What Changes

- 新增真实 AI 匹配引擎服务边界，用于生成岗位-简历匹配报告、证据解释、风险判断和改写计划。
- 支持通过配置选择 AI provider、model、超时、重试次数和 mock fallback。
- 新增 Prompt 模板管理，将岗位 JD、岗位分析、简历内容、目标输出 schema 组合成稳定请求。
- 新增结构化 JSON 输出校验，AI 返回必须被解析并验证为系统内部 `MatchReport` 兼容结构。
- 新增失败降级策略：AI 调用失败、超时、结构不合法或缺少密钥时，系统应明确标记来源并降级到现有确定性规则。
- 新增 AI 调用记录，保存 provider、model、状态、耗时、错误摘要、输入输出摘要和关联报告 ID，便于调试与展示工程完整性。
- 前端匹配报告展示 AI 来源、生成状态、降级提示和重试入口，保持桌面 Web 体验，不引入移动端布局。
- 保持 Python FastAPI + React JavaScript 架构，不使用 TypeScript。

## Capabilities

### New Capabilities

- `real-ai-match-engine`: 覆盖真实 AI 匹配分析、Prompt 模板、结构化输出校验、失败降级、调用记录和前端状态展示。

### Modified Capabilities

- 无。

## Impact

- 后端新增 AI provider 抽象、Prompt 模板、结构化解析与校验服务、调用记录模型和配置读取。
- 后端现有匹配报告生成流程会改为优先调用真实 AI，引擎不可用时降级到现有确定性规则。
- API 响应需要增加 AI 来源、生成状态、降级原因和调用记录引用，但保持现有匹配报告主体结构兼容。
- 前端 Jobs / 匹配报告区域新增生成中、AI 成功、降级、失败、重试等状态展示。
- 测试需要覆盖 mock provider、结构化输出校验、降级路径、API 合同和前端关键文本入口。
- 不修改 PDF 导出系统，不重做 Resume Studio，不引入登录、多用户、向量数据库或外部岗位抓取。
