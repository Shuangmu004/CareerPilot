## Why

CareerPilot 的前端页面已经覆盖 Dashboard、Jobs、Resume Studio、Applications 和 Settings，但后端仍偏基础 CRUD，很多页面缺少真正支撑日常使用的业务接口。下一阶段需要补齐页面背后的后端工作流，让产品从“能演示”升级为“能持续管理求职过程”。

## What Changes

- Dashboard 增强：新增求职漏斗、最近 AI 活动、待办优先级、简历版本数量、PDF 导出数量等聚合数据。
- Jobs 增强：新增岗位搜索、筛选、归档、状态字段和批量分析入口。
- Resume Studio 增强：新增简历版本复制、重命名、删除、回滚到基础简历/指定版本等后端能力。
- Match Reports 增强：新增报告删除、按岗位/简历筛选、报告重试记录和历史管理。
- Applications 增强：新增投递时间线、跟进记录、面试轮次、提醒日期和邮件模板草稿。
- Settings 增强：新增 Postgres/Redis/AI provider 的健康检查摘要，区分“配置存在”和“连接可用”。
- 前端页面只做必要接入，重点是后端 API、schema、服务方法和测试补齐。

## Capabilities

### New Capabilities

- `dashboard-backend-insights`: 覆盖 Dashboard 页面聚合统计、活动摘要、待办优先级和趋势数据。
- `job-management-backend`: 覆盖岗位搜索、筛选、归档、状态管理和批量分析。
- `resume-version-backend`: 覆盖简历版本复制、重命名、删除、回滚和版本元数据。
- `match-report-management`: 覆盖匹配报告历史、筛选、删除、重试记录和报告状态。
- `application-workflow-backend`: 覆盖投递时间线、跟进记录、面试轮次、提醒和邮件模板草稿。
- `settings-health-backend`: 覆盖基础设施和 AI provider 健康检查状态。

### Modified Capabilities

- 无。

## Impact

- 后端会新增多个 schema、服务方法和 API 端点。
- Postgres/JSON store 需要兼容新增集合和字段。
- 前端 Dashboard、Jobs、Resume Studio、Applications、Settings 会接入新增 API，但不进行大规模视觉重构。
- 测试需要覆盖 API 合同、服务层行为、Postgres JSONB 兼容和前端静态入口。
- 不引入登录、多用户权限、移动端布局或大型前端重构。
