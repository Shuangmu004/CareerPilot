## ADDED Requirements

### Requirement: Settings 应提供健康检查状态
系统 SHALL 提供 Postgres、Redis 和 AI provider 的健康检查摘要。

#### Scenario: 查看健康检查
- **WHEN** 用户打开 Settings
- **THEN** 系统 SHALL 返回各基础设施的配置状态、连接状态和错误摘要

#### Scenario: 健康检查脱敏
- **WHEN** 健康检查失败
- **THEN** 响应 SHALL 不包含数据库密码、完整 DSN 或 API key

### Requirement: 健康检查应有短超时
系统 SHALL 为外部服务健康检查设置短超时，避免 Settings 页面长期阻塞。

#### Scenario: 外部服务超时
- **WHEN** Postgres、Redis 或 AI provider 健康检查超时
- **THEN** 系统 SHALL 返回 degraded 状态和脱敏错误摘要
