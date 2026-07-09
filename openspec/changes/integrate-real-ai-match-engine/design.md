## Context

CareerPilot 当前已有完整的岗位-简历匹配工作流：用户可以在 Jobs 页面生成匹配报告，再从报告生成岗位定制简历版本，并继续使用 Resume Studio 的 A4 预览和 PDF 导出。现有实现的优势是稳定、可测试，但核心分析来自确定性关键词规则，不足以体现真实 AI 应用开发能力。

本变更把匹配报告生成层改造成“AI 优先、规则兜底”的引擎。前端和 API 仍围绕现有 `MatchReport` 工作流展开，避免重做已经稳定的桌面布局、PDF 导出和简历编辑体验。

## Goals / Non-Goals

**Goals:**

- 支持真实 LLM provider 生成匹配报告、证据解释、风险判断和改写计划。
- 保留确定性规则作为 fallback，确保没有 API key、网络失败或 AI 输出异常时系统仍可运行。
- 使用 Prompt 模板和结构化 JSON schema 约束输出，减少自由文本不可控问题。
- 记录 AI 调用状态，便于调试、展示和测试。
- 前端明确展示 AI 来源、生成状态、降级原因和重试入口。
- 继续使用 Python FastAPI + React JavaScript，不引入 TypeScript。

**Non-Goals:**

- 不引入登录、多用户权限、云端同步或计费。
- 不引入向量数据库、RAG、爬虫或外部岗位聚合。
- 不重做 Resume Studio、PDF 导出和桌面端布局。
- 不保证第一版 AI 结果达到商业级招聘顾问质量，重点是建立可迭代的工程边界。

## Decisions

### 使用 AI provider 抽象，而不是把 OpenAI 调用写进业务服务

新增 `AiProvider` 风格边界，建议包含：

- `provider_name`
- `model`
- `generate_match_report(prompt, schema) -> raw_result`

业务服务只依赖抽象接口，由配置决定使用 `mock`、`openai` 或未来其他 provider。

理由：真实 AI 服务有密钥、网络、超时、模型升级和输出漂移问题，必须隔离在可替换层。这样测试可以使用 mock provider，生产或演示可以切换真实 provider。

备选方案：直接在 `CareerPilotService.create_match_report` 中调用 LLM。该方案短期快，但会让业务逻辑、网络错误、prompt 和解析混在一起，后续难测试。

### Prompt 模板独立管理

新增 Prompt 构建模块，将以下内容组合成稳定输入：

- 岗位基本信息和 JD
- 已有 `JobAnalysis`
- 简历结构化内容
- 输出 JSON schema
- 约束规则：不得捏造经历、必须引用简历证据、改写建议必须可编辑

理由：AI 应用的核心不是单次调用，而是可维护的 prompt 和输出合同。模板独立后，后续可以版本化和测试。

### AI 输出必须先验证，再写入 MatchReport

AI 返回结果必须经过 Pydantic schema 校验，再转换为现有 `MatchReport` 兼容结构。建议扩展 `MatchReport` 字段：

- `source`: `ai` 或 `rules`
- `generation_status`: `completed`、`fallback`、`failed`
- `provider`
- `model`
- `fallback_reason`
- `ai_call_id`

若 AI 输出缺字段、分数越界、改写计划 target 不合法或 JSON 无法解析，则不得直接保存为成功 AI 报告。

备选方案：前端直接展示 AI 原文。该方案不可测试，也无法稳定驱动“生成定制版简历”。

### 失败时自动降级到现有规则引擎

匹配报告生成流程：

```text
POST /api/match-reports
  │
  ├─ 确认岗位与简历存在
  ├─ 确认或刷新 JobAnalysis
  ├─ 构建 AI prompt
  ├─ 调用 AI provider
  │    ├─ 成功且结构合法 -> 保存 AI MatchReport
  │    └─ 失败/超时/结构不合法 -> 调用现有规则逻辑
  └─ 保存 MatchReport + AiCallRecord
```

理由：用户需要稳定使用项目，尤其是本地开发和答辩演示场景。AI 不可用时不能让核心流程完全不可用。

### 新增 AI 调用记录

新增 `AiCallRecord`，建议字段：

- `id`
- `purpose`: `match-report`
- `provider`
- `model`
- `status`: `completed`、`failed`、`fallback`
- `duration_ms`
- `error_message`
- `input_summary`
- `output_summary`
- `related_report_id`
- `created_at`

记录中不保存完整简历和完整 JD 原文，避免本地数据膨胀和隐私泄漏；保存摘要、状态和错误即可。

### 前端展示状态，不重做页面结构

前端继续使用当前 Jobs 与匹配报告面板，只增加必要状态：

- 生成中 loading。
- “AI 生成”或“规则降级”标签。
- 降级原因提示。
- 重试按钮。
- 调用耗时和模型名的轻量展示。

理由：当前桌面端布局已经过多轮调整，应避免再次引发布局风险。

## Risks / Trade-offs

- [Risk] 真实模型输出不稳定，可能不符合 schema。→ Mitigation: 强制 JSON 解析和 Pydantic 校验，失败后降级。
- [Risk] 用户没有配置 API key。→ Mitigation: 默认 mock/rules 模式可运行，前端显示“未配置真实 AI”。
- [Risk] AI 可能编造经历。→ Mitigation: Prompt 明确禁止捏造，并要求每条证据绑定简历字段；后端校验 evidence 和 target_section。
- [Risk] 网络调用拖慢接口。→ Mitigation: 配置超时和有限重试，第一版保持同步请求但限制最长等待。
- [Risk] 调用记录泄漏隐私。→ Mitigation: 只保存摘要和错误，不保存完整 prompt 与完整输出。

## Migration Plan

1. 扩展 schema：AI 来源、生成状态、调用记录、fallback 原因。
2. 新增配置读取：provider、model、API key、超时、重试、fallback 开关。
3. 抽取现有规则匹配逻辑为 fallback 引擎。
4. 新增 Prompt 构建和 AI provider 抽象。
5. 实现 mock provider 和真实 provider。
6. 在 `create_match_report` 中串联 AI 优先与规则兜底。
7. 前端增加 AI 状态、降级提示和重试入口。
8. 补充测试：mock 成功、provider 失败、schema 校验失败、无 key 降级、API 响应兼容。

回滚策略：保留规则 fallback，只要配置关闭真实 AI 或 provider 不可用，系统仍回到当前确定性匹配行为。

## Open Questions

- 第一版真实 provider 使用 OpenAI 兼容接口，还是只做 provider 抽象与 mock provider，等用户配置密钥后再接真实调用？
- 是否允许在本地 JSON 中保存完整 AI 输出用于调试？当前设计默认不保存完整内容，只保存摘要。
