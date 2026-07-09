## ADDED Requirements

### Requirement: Redis 只用于 AI 精确缓存
系统 SHALL 使用 Redis 缓存完全相同输入的已校验 AI 输出，不得将相似问题缓存作为正式求职材料结果。

#### Scenario: 完全相同输入命中缓存
- **WHEN** 工作流类型、provider、model、prompt 版本、输入数据版本和关键参数全部一致
- **THEN** 后端 MAY 从 Redis 读取已校验结构化输出，并保存为当前请求的正式结果

#### Scenario: 输入版本变化导致缓存失效
- **WHEN** 简历版本、岗位、素材、prompt 版本、模型或关键参数任一发生变化
- **THEN** 后端 MUST 生成不同 cache key，并重新调用真实 AI provider

#### Scenario: 禁止相似缓存生成正式结果
- **WHEN** 两次请求只有语义相似但输入版本或关键参数不完全一致
- **THEN** 系统 MUST NOT 将旧缓存结果保存为正式简历建议、匹配报告、策略报告、岗位优先级或面试准备包

### Requirement: 缓存命中仍必须可追踪
系统 SHALL 在缓存命中时创建新的调用记录或缓存命中记录，保留当前请求的可追踪性。

#### Scenario: 缓存命中保存调用记录
- **WHEN** AI 工作流命中 Redis 缓存
- **THEN** 系统 MUST 记录 purpose、provider、model、cache_hit=true、duration_ms 和当前业务记录关联关系

#### Scenario: 缓存命中展示中文状态
- **WHEN** 前端展示缓存命中的 AI 结果
- **THEN** 页面 MUST 显示“缓存命中”或等价中文说明，并继续展示调用编号

### Requirement: Redis 不可用不阻断 strict AI
系统 SHALL 将 Redis 视为加速层，Redis 不可用时不得阻断真实 AI 调用。

#### Scenario: Redis 连接失败
- **WHEN** 后端查询或写入 Redis 失败
- **THEN** 系统 MUST 记录缓存不可用状态，并继续调用真实 AI provider

#### Scenario: 缓存数据非法
- **WHEN** Redis 中的缓存值无法解析或不符合当前 schema
- **THEN** 系统 MUST 丢弃该缓存值并重新调用真实 AI provider

### Requirement: 缓存管理必须安全
系统 SHALL 提供缓存配置和可控清理能力，且不泄露敏感信息。

#### Scenario: Settings 查看缓存状态
- **WHEN** 用户打开 Settings 页面
- **THEN** 页面 MUST 展示缓存是否启用、Redis 是否连通、缓存 TTL 和最近缓存命中统计

#### Scenario: 清空 AI 缓存
- **WHEN** 用户点击清空 AI 缓存
- **THEN** 系统 MUST 只删除 Redis 中的 AI cache key，不得删除 Postgres 中的正式简历、岗位、素材、投递或 AI 结果记录
