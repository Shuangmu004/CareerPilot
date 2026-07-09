## ADDED Requirements

### Requirement: 正式 AI 输出必须可追踪
系统 SHALL 将正式 AI 输出限定为真实 AI provider 调用结果，并为每个正式输出保存 `ai_call_id`、provider、model、用途、状态、耗时和失败原因。

#### Scenario: 简历建议生成真实 AI 结果
- **WHEN** 用户点击“生成 AI 建议”
- **THEN** 后端 MUST 调用配置的真实 AI provider，并为返回的每条建议保存非空 `ai_call_id`

#### Scenario: AI 调用失败不生成占位结果
- **WHEN** AI provider 超时、限流、key 无效、网络失败或返回结构非法
- **THEN** 系统 MUST 记录失败调用并返回中文错误，不得生成规则建议、mock 建议或假成功结果

#### Scenario: 生产或上线验收拒绝 mock provider
- **WHEN** `APP_ENV=production` 或上线检查要求 strict AI
- **THEN** 系统 MUST 拒绝 `mock`、`mock-fail`、`mock-invalid` provider 作为正式 AI provider

### Requirement: 历史不可追踪 AI 建议不得正式展示
系统 SHALL 清理或隐藏历史不可追踪 AI 建议，`ai_call_id` 为空的建议不得在简历工作台作为正式 AI 建议展示。

#### Scenario: 列表过滤不可追踪建议
- **WHEN** 前端加载 AI 建议列表
- **THEN** 默认展示内容 MUST 只包含具有有效 `ai_call_id` 的建议

#### Scenario: Settings 暴露历史污染状态
- **WHEN** 系统存在 `ai_call_id` 为空的历史建议
- **THEN** Settings 页面 MUST 用中文提示存在历史不可追踪建议，并提供清理入口或明确下一步

#### Scenario: 清理后不再出现旧规则建议
- **WHEN** 用户完成历史建议清理并刷新简历工作台
- **THEN** 页面 MUST 不再显示旧的规则生成建议

### Requirement: AI-only 覆盖所有现有 AI 工作流
系统 SHALL 对 JD 分析、匹配报告、简历建议、策略报告、岗位优先级、面试准备包和素材抽取执行同一套 AI-only 可追踪约束。

#### Scenario: 生成型记录带有调用记录
- **WHEN** 任一 AI 工作流成功生成正式记录
- **THEN** 该记录 MUST 关联非空 `ai_call_id`，且对应调用记录状态为 completed

#### Scenario: fallback 和 rules 不作为正式成功展示
- **WHEN** 生成型记录来源为 `rules` 或状态为 `fallback`
- **THEN** 前端 MUST 不把它展示成正式 AI 成功结果，并应提示其为历史降级记录或将其清理

#### Scenario: AI 结果结构校验失败
- **WHEN** AI 返回内容缺少必需字段或不是合法 JSON 结构
- **THEN** 系统 MUST 标记调用失败并返回中文错误，不得保存不完整正式结果
