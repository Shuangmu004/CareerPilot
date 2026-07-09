## Context

CareerPilot 现有能力已经包括：

- 岗位 JD 存储和 `JobAnalysis` 分析。
- 简历结构化数据、`ResumeVersion` 版本和 A4/PDF 导出。
- `FitAssessment` 即时匹配结果。
- `AiSuggestion` 简历优化建议。
- 前端 Dashboard、Jobs、Resume Studio、Applications。

当前缺口是这些能力没有形成“选择岗位 -> 查看匹配差距 -> 生成改写计划 -> 产出定制版简历”的连续工作流。用户仍需要在 Jobs、Resume Studio、AI 建议和导出之间手动拼接。

本变更把匹配从一次性分数升级为可追踪的工作流结果：报告可保存、可回看、可驱动简历版本生成。

## Goals / Non-Goals

**Goals:**

- 新增岗位-简历匹配报告，结构化保存分数、匹配证据、缺口、风险和改写建议。
- 新增改写计划，把岗位要求映射到简历字段和可操作建议。
- 支持从匹配报告生成岗位定制简历版本，保留原始简历不被覆盖。
- 前端提供清晰的匹配报告页面或面板，能从报告进入定制简历预览和 PDF 导出。
- 使用确定性规则和现有 mock AI 服务边界，保证测试稳定。

**Non-Goals:**

- 不接入真实 LLM API。
- 不实现复杂向量检索、RAG 或外部岗位数据抓取。
- 不改造 PDF 导出系统。
- 不新增登录、多用户权限或云端同步。
- 不重做现有 Resume Studio 版式。

## Decisions

### 新增持久化匹配报告模型

新增 `MatchReport` 模型，而不是只返回临时 `FitAssessment`。

建议字段：

- `id`
- `job_id`
- `resume_id`
- `resume_version_id`
- `score`
- `matched_requirements`
- `missing_requirements`
- `evidence`
- `risks`
- `rewrite_plan`
- `created_at`

理由：报告需要被前端回看，也需要作为生成定制简历版本的依据。

备选方案：继续只用 `FitAssessment` 即时返回。该方案无法支撑“报告历史”和“从报告生成版本”的工作流。

### 改写计划使用结构化 patch 风格

`rewrite_plan` 不保存自由文本大段内容，而保存结构化条目：

- `target_section`: `summary`、`projects.0.bullets.0`、`experience.0.bullets.1`、`skills`
- `original`
- `proposed`
- `rationale`
- `job_requirement`
- `priority`

理由：结构化条目可以直接展示为对比视图，也可以逐条应用到新版本。

备选方案：保存整份改写后的简历文本。该方案不可控，不利于用户审查。

### 从报告生成新版本，不覆盖原简历

新增“生成定制版”动作：以基础简历内容为源，应用已选择或默认推荐的改写计划，创建新的 `ResumeVersion`，并关联 `target_job_id`。

理由：用户需要保留基础简历，同时为不同岗位维护不同版本。

### AI 服务仍保持可替换边界

当前实现使用确定性规则：

- 关键词交集计算匹配项。
- 缺失技能生成优先级。
- 针对摘要、项目、经历 bullet 生成可预测改写。

后续真实 LLM 接入时，只替换服务内部生成逻辑，不改变 API 合同。

### 前端入口放在 Jobs 和 Resume Studio 之间

推荐在 Jobs 页面每个岗位卡片增加“生成匹配报告”，并在 Resume Studio 中展示最近匹配报告入口。

前端信息架构：

```text
Jobs
  └─ 选择岗位 + 当前简历 -> 生成匹配报告

Match Report
  ├─ 总分与能力雷达/分组
  ├─ 匹配证据
  ├─ 缺口与风险
  ├─ 改写计划对比
  └─ 生成定制版简历

Resume Studio
  └─ 打开定制版 -> 预览 -> 导出 PDF
```

## Risks / Trade-offs

- [Risk] 规则生成的建议可能显得机械 -> Mitigation: 保持建议可编辑、可拒绝，后续接真实 LLM 时替换生成层。
- [Risk] 数据模型增加后前端复杂度上升 -> Mitigation: 把报告展示做成独立组件，避免继续膨胀主页面逻辑。
- [Risk] 生成版本覆盖用户修改 -> Mitigation: 永远创建新 `ResumeVersion`，不直接修改 `Resume`。
- [Risk] 分数被误解为真实招聘概率 -> Mitigation: UI 文案明确为“简历与 JD 的材料匹配度”，不是录用概率。

## Migration Plan

1. 新增后端 schema：匹配报告、匹配证据、改写计划条目。
2. 扩展本地 JSON state，加入 `match_reports`。
3. 新增服务方法：生成报告、列出报告、按 ID 查询报告、从报告生成简历版本。
4. 新增 API 端点。
5. 前端新增匹配报告入口、报告展示和生成定制版动作。
6. 更新测试：服务层、API 合同、前端静态入口。
7. 确认生成的定制版本可继续使用现有 A4 预览和 PDF 导出。

## Open Questions

- 第一版是否允许用户选择“应用哪些改写条目”，还是先默认全部应用高优先级建议？
- 匹配报告入口放在 Jobs 页面为主，还是新增独立 Match 页面？
