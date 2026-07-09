## Context

CareerPilot 现在已经有真实 AI、Postgres 持久化、PDF 导出和基础页面，但页面背后的后端仍偏 MVP：

- Dashboard 只有基础数量和待办。
- Jobs 缺少搜索、筛选、归档和批量分析。
- Resume Studio 版本管理偏弱，缺少复制、重命名、删除和回滚。
- Match Report 能生成，但历史管理、删除和重试记录不足。
- Applications 只有状态、备注和 follow-up 日期，缺少时间线、面试轮次和跟进记录。
- Settings 能展示配置状态，但缺少真实连接健康检查摘要。

本变更补齐页面级后端工作流，不做大规模前端视觉重构。

## Goals / Non-Goals

**Goals:**

- 为每个页面提供更完整的后端 API 和 schema。
- 让 Dashboard 能呈现有业务意义的聚合数据。
- 让 Jobs、Resume Studio、Applications 和 Match Reports 支持常见管理动作。
- 让 Settings 展示真实健康检查摘要。
- 保持现有前端桌面布局和 API 主体兼容。

**Non-Goals:**

- 不引入登录、多用户、权限控制。
- 不做移动端适配。
- 不重做 UI 视觉体系。
- 不引入后台任务队列。
- 不实现复杂全文搜索或向量检索。

## Decisions

### 后端优先，前端轻量接入

本变更优先补 schema、service、API 和测试。前端只增加必要入口和展示，不做页面大改。

理由：当前缺口主要是“页面背后没有足够业务能力”，不是视觉问题。

### Applications 新增时间线模型

新增 `ApplicationEvent` 表示投递过程事件：

- `application_id`
- `event_type`: `status-change`、`follow-up`、`interview`、`note`、`email-draft`
- `title`
- `detail`
- `due_date`
- `created_at`

理由：时间线比把所有内容塞进 `notes` 更适合承载面试轮次、提醒和跟进记录。

### Jobs 使用轻量查询参数

`GET /api/jobs` 增加可选查询参数：

- `q`
- `status`
- `archived`
- `analysis`

新增字段：

- `status`: `active`、`watching`、`applied`、`archived`
- `archived_at`

理由：先满足页面管理需求，不引入复杂搜索服务。

### Resume Version 操作保持版本不可变

复制、重命名、删除、回滚都围绕 `ResumeVersion` 操作，不直接覆盖基础 `Resume`，除非用户显式执行“回滚到基础简历”动作。

理由：求职场景需要保留不同岗位版本，避免误覆盖。

### Match Report 增加历史管理而非重做 AI 引擎

新增报告删除、筛选、重试记录和状态，不改变现有 AI provider 逻辑。

理由：AI 引擎已经完成，当前缺的是报告管理能力。

### Settings 健康检查不泄露敏感信息

健康检查只返回状态、耗时和错误摘要，不返回密码、完整 DSN、API key。

## Risks / Trade-offs

- [Risk] 一次覆盖多个页面导致任务过大。→ Mitigation: API 按页面分组实现，每组有独立测试。
- [Risk] 新字段影响旧 Postgres JSONB 数据。→ Mitigation: Pydantic 字段使用默认值，旧数据可加载。
- [Risk] 前端接入变复杂。→ Mitigation: 先做列表、按钮和摘要，不做复杂交互。
- [Risk] 健康检查触发外部服务慢。→ Mitigation: 设置短超时，只返回摘要。

## Migration Plan

1. 新增 schema 默认字段和集合，保证旧数据兼容。
2. 增加 Dashboard 聚合服务。
3. 增加 Jobs 查询和归档能力。
4. 增加 ResumeVersion 管理端点。
5. 增加 MatchReport 管理端点。
6. 增加 ApplicationEvent 和邮件草稿能力。
7. 增加 Settings 健康检查。
8. 前端轻量接入新增 API。
9. 运行后端测试、前端构建和关键页面截图。

## Open Questions

- 邮件模板是否只生成草稿文本，还是后续接真实邮件发送？
- 面试轮次是否需要独立模型，还是先用 `ApplicationEvent` 承载？
