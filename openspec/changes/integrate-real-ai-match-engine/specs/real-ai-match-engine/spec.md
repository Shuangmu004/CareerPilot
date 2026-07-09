## ADDED Requirements

### Requirement: 系统应支持真实 AI 匹配引擎
系统 SHALL 在生成岗位-简历匹配报告时优先使用可配置的真实 AI provider，并在响应中保留与现有匹配报告兼容的结构化结果。

#### Scenario: 使用真实 AI 生成匹配报告
- **WHEN** 用户请求生成匹配报告且真实 AI provider 配置有效
- **THEN** 系统 SHALL 调用 AI provider 生成总分、匹配项、缺失项、证据、风险和改写计划

#### Scenario: API 合同保持兼容
- **WHEN** 系统返回 AI 生成的匹配报告
- **THEN** 响应 SHALL 保留现有匹配报告主体字段，使现有前端工作流可以继续展示报告并生成定制简历版本

### Requirement: 系统应管理 Prompt 模板
系统 SHALL 使用独立 Prompt 构建逻辑组合岗位、岗位分析、简历内容和输出 schema，不得把 prompt 拼接散落在路由或前端代码中。

#### Scenario: 构建匹配报告 Prompt
- **WHEN** 系统准备调用 AI provider 生成匹配报告
- **THEN** 系统 SHALL 构建包含岗位 JD、岗位分析、简历结构化内容、输出格式和约束规则的 prompt

#### Scenario: 约束 AI 不得捏造经历
- **WHEN** 系统构建匹配报告 Prompt
- **THEN** Prompt SHALL 要求 AI 不得编造简历中不存在的经历、公司、项目、技能或量化结果

### Requirement: 系统应校验 AI 结构化输出
系统 SHALL 在保存 AI 结果前解析并校验 AI 输出，只有符合内部 schema 的结果才能作为 AI 成功报告保存。

#### Scenario: AI 输出合法
- **WHEN** AI provider 返回可解析且符合 schema 的 JSON
- **THEN** 系统 SHALL 将其转换为 `MatchReport` 兼容结构并保存

#### Scenario: AI 输出不合法
- **WHEN** AI provider 返回无法解析、字段缺失、分数越界或改写目标不合法的内容
- **THEN** 系统 SHALL 不得保存为成功 AI 报告，并 SHALL 触发降级流程

### Requirement: 系统应提供失败降级
系统 SHALL 在真实 AI 不可用时降级到现有确定性规则引擎，并明确标记报告来源和降级原因。

#### Scenario: 缺少 AI 配置
- **WHEN** 用户请求生成匹配报告但未配置 AI provider 或 API key
- **THEN** 系统 SHALL 使用规则引擎生成匹配报告，并在报告中标记降级原因

#### Scenario: AI 调用失败
- **WHEN** AI provider 调用超时、网络失败或返回错误
- **THEN** 系统 SHALL 使用规则引擎生成匹配报告，并记录失败摘要

#### Scenario: 降级报告仍可生成定制简历
- **WHEN** 用户基于降级生成的匹配报告创建定制简历版本
- **THEN** 系统 SHALL 继续创建新的 `ResumeVersion`，不得要求用户重新生成 AI 报告

### Requirement: 系统应记录 AI 调用状态
系统 SHALL 为匹配报告生成过程保存 AI 调用记录，用于调试、展示和测试。

#### Scenario: 记录成功调用
- **WHEN** AI provider 成功生成合法匹配报告
- **THEN** 系统 SHALL 保存 provider、model、状态、耗时、关联报告 ID 和输出摘要

#### Scenario: 记录失败调用
- **WHEN** AI provider 调用失败或输出校验失败
- **THEN** 系统 SHALL 保存失败状态、错误摘要、耗时和关联报告 ID 或请求上下文摘要

#### Scenario: 避免保存完整隐私内容
- **WHEN** 系统保存 AI 调用记录
- **THEN** 系统 SHALL 不保存完整简历正文和完整岗位 JD 原文

### Requirement: 前端应展示 AI 生成状态
系统 SHALL 在桌面 Web 前端展示匹配报告的 AI 来源、生成状态、模型信息、降级提示和重试入口。

#### Scenario: 展示 AI 成功状态
- **WHEN** 用户查看由真实 AI 生成的匹配报告
- **THEN** 前端 SHALL 展示 AI 来源、模型信息和成功状态

#### Scenario: 展示降级状态
- **WHEN** 用户查看由规则降级生成的匹配报告
- **THEN** 前端 SHALL 展示降级提示和降级原因

#### Scenario: 重试生成报告
- **WHEN** AI 配置恢复或用户希望重新生成匹配报告
- **THEN** 前端 SHALL 提供从同一岗位和简历重新生成报告的操作入口

### Requirement: 匹配引擎应可测试
系统 SHALL 提供稳定的 mock provider 和规则 fallback，使自动化测试不依赖真实网络或真实 AI 密钥。

#### Scenario: 测试使用 mock provider
- **WHEN** 开发者运行后端测试
- **THEN** 系统 SHALL 能使用 mock provider 返回可预测的结构化匹配报告

#### Scenario: 测试覆盖降级路径
- **WHEN** mock provider 被配置为失败或返回不合法输出
- **THEN** 测试 SHALL 验证系统降级到规则引擎并返回可用匹配报告
