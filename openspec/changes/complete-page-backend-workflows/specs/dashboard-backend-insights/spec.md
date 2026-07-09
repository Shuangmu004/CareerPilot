## ADDED Requirements

### Requirement: Dashboard 应提供增强聚合数据
系统 SHALL 提供 Dashboard 页面所需的增强聚合数据，包括投递漏斗、最近活动、待办优先级和资产数量。

#### Scenario: 查看增强 Dashboard
- **WHEN** 用户打开 Dashboard
- **THEN** 系统 SHALL 返回投递状态统计、待办事项、最近 AI 活动、简历版本数量和 PDF 导出数量

#### Scenario: 待办优先级排序
- **WHEN** 系统返回 Dashboard 待办
- **THEN** 待办 SHALL 按面试、待投递、跟进日期临近程度排序

### Requirement: Dashboard 应保持旧响应兼容
系统 SHALL 在增强 Dashboard 响应时保留当前前端依赖的字段。

#### Scenario: 旧字段仍存在
- **WHEN** 前端请求 `/api/dashboard`
- **THEN** 响应 SHALL 继续包含 `upcoming_followups`、`action_required` 和 `totals`
