## 1. 测试准备

- [x] 1.1 新增 Dashboard 增强聚合 API 测试
- [x] 1.2 新增 Jobs 搜索、筛选、归档和批量分析测试
- [x] 1.3 新增 ResumeVersion 复制、重命名、删除和回滚测试
- [x] 1.4 新增 MatchReport 筛选、删除和重试记录测试
- [x] 1.5 新增 ApplicationEvent 时间线、面试轮次和邮件草稿测试
- [x] 1.6 新增 Settings 健康检查脱敏测试
- [x] 1.7 新增前端静态测试，确认页面接入新增后端入口

## 2. Schema 与数据兼容

- [x] 2.1 扩展 JobOpportunity，新增状态、归档时间和管理字段
- [x] 2.2 扩展 ResumeVersion，新增版本来源、父版本和状态字段
- [x] 2.3 扩展 MatchReport，新增来源报告 ID、重试次数和报告状态字段
- [x] 2.4 新增 ApplicationEvent、ApplicationEventIn 和邮件草稿相关 schema
- [x] 2.5 扩展 DashboardSummary，新增漏斗、活动、资产统计和趋势字段
- [x] 2.6 扩展 ApiState，确保 Postgres JSONB 和旧 JSON 数据可加载

## 3. Dashboard 后端

- [x] 3.1 实现增强 Dashboard 聚合服务
- [x] 3.2 返回最近 AI 调用、匹配报告、PDF 导出和投递事件活动
- [x] 3.3 实现待办优先级排序
- [x] 3.4 保持现有 Dashboard 字段兼容

## 4. Jobs 后端

- [x] 4.1 为 `GET /api/jobs` 增加查询参数 `q`、`status`、`archived`、`analysis`
- [x] 4.2 新增岗位归档/恢复端点
- [x] 4.3 新增岗位状态更新端点
- [x] 4.4 新增待分析岗位批量分析端点
- [x] 4.5 前端 Jobs 页面轻量接入搜索、筛选和归档入口

## 5. Resume Studio 后端

- [x] 5.1 新增复制 ResumeVersion 服务和端点
- [x] 5.2 新增重命名 ResumeVersion 服务和端点
- [x] 5.3 新增删除 ResumeVersion 服务和端点，并阻止删除已被投递引用的版本
- [x] 5.4 新增从历史版本创建回滚版本服务和端点
- [x] 5.5 前端 Resume Studio 轻量接入版本复制、重命名和删除入口

## 6. Match Report 后端

- [x] 6.1 为 `GET /api/match-reports` 增加岗位、简历、来源和状态筛选
- [x] 6.2 新增删除匹配报告端点
- [x] 6.3 新增基于旧报告重试生成报告端点
- [x] 6.4 保存新报告的来源报告 ID 和重试次数
- [x] 6.5 前端匹配报告面板轻量接入筛选、删除和重试入口

## 7. Applications 后端

- [x] 7.1 新增 ApplicationEvent 创建、列表和删除端点
- [x] 7.2 状态变更时自动记录 status-change 事件
- [x] 7.3 新增面试轮次事件类型和日期字段支持
- [x] 7.4 新增跟进邮件草稿保存能力
- [x] 7.5 Dashboard 待办和跟进提醒读取 ApplicationEvent
- [x] 7.6 前端 Applications 页面轻量接入时间线和事件创建入口

## 8. Settings 健康检查

- [x] 8.1 新增基础设施健康检查服务，覆盖 Postgres、Redis 和 AI provider
- [x] 8.2 健康检查设置短超时，失败返回 degraded
- [x] 8.3 响应中脱敏数据库密码、完整 DSN 和 API key
- [x] 8.4 前端 Settings 页面展示连接状态和错误摘要

## 9. 验证

- [x] 9.1 运行后端测试，确认新增 API 和现有 API 合同通过
- [x] 9.2 运行前端构建，确认页面轻量接入可构建
- [x] 9.3 使用 Postgres store 运行关键 API smoke flow
- [x] 9.4 截图检查 Dashboard、Jobs、Resume Studio、Applications、Settings 桌面布局无横向错乱
