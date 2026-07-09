## ADDED Requirements

### Requirement: AI 操作必须展示统一运行状态
系统 SHALL 为现有 AI 操作提供统一、中文、可追踪的运行状态，覆盖准备上下文、缓存查询、调用模型、校验输出、保存结果、完成和失败。

#### Scenario: 用户触发 AI 操作后立即看到状态
- **WHEN** 用户点击生成 JD 分析、匹配报告、简历建议、策略报告、岗位优先级、面试准备包或素材抽取
- **THEN** 前端 MUST 在 100ms 内显示对应操作的中文运行状态，并禁用重复提交

#### Scenario: AI 操作完成后展示调用元信息
- **WHEN** AI 操作成功保存正式结果
- **THEN** 前端 MUST 展示服务商、模型、调用编号、总耗时和缓存命中状态

#### Scenario: AI 操作失败展示中文原因
- **WHEN** AI provider 超时、返回非法结构、Redis 不可用或后端保存失败
- **THEN** 前端 MUST 展示中文失败原因，并不得显示为正式 AI 成果

### Requirement: AI 调用记录必须包含运行指标
系统 SHALL 在 AI 调用记录或等价元信息中保存运行指标，用于页面展示、调试和上线验收。

#### Scenario: 记录模型调用耗时
- **WHEN** 后端完成一次 AI 工作流
- **THEN** 系统 MUST 保存 provider、model、purpose、status、duration_ms、cache_hit 和错误原因

#### Scenario: 流式调用记录首事件耗时
- **WHEN** AI 工作流通过 SSE 返回过程事件
- **THEN** 系统 MUST 记录首个事件耗时或首 token 耗时，用于判断首字延迟

### Requirement: Settings 展示 AI 运行健康状态
系统 SHALL 在 Settings 页面展示 AI 运行体验相关状态，且不得泄露敏感配置。

#### Scenario: 查看 AI 运行健康
- **WHEN** 用户打开 Settings 页面
- **THEN** 页面 MUST 展示 Redis 健康、缓存启用状态、流式启用状态、最近 AI 调用耗时摘要和历史失败数量

#### Scenario: 隐藏敏感字段
- **WHEN** 页面展示缓存或 AI 运行信息
- **THEN** 页面 MUST 不展示 API key、Redis 密码、完整 prompt、完整 cache key 或数据库连接串
