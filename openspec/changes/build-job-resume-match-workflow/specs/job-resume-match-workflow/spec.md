## ADDED Requirements

### Requirement: 系统应生成岗位-简历匹配报告
系统 SHALL 允许用户基于一个目标岗位和一份简历生成结构化匹配报告。

#### Scenario: 成功生成匹配报告
- **WHEN** 用户选择目标岗位和简历并请求生成匹配报告
- **THEN** 系统 SHALL 返回包含总分、匹配项、缺失项、证据、风险和改写计划的匹配报告

#### Scenario: 岗位尚未分析
- **WHEN** 用户对尚未分析或分析已过期的岗位生成匹配报告
- **THEN** 系统 SHALL 先生成或刷新岗位分析，再生成匹配报告

#### Scenario: 简历或岗位不存在
- **WHEN** 用户使用不存在的岗位 ID 或简历 ID 请求匹配报告
- **THEN** 系统 SHALL 返回明确错误，不得创建无效报告

### Requirement: 匹配报告应包含可解释证据
系统 SHALL 为匹配报告提供可解释证据，使用户知道分数和建议来自哪些岗位要求和简历内容。

#### Scenario: 查看匹配证据
- **WHEN** 用户查看匹配报告
- **THEN** 系统 SHALL 展示至少一个岗位要求与简历摘要、项目、经历或技能字段之间的对应证据

#### Scenario: 查看缺失能力
- **WHEN** 岗位要求在简历中没有对应证据
- **THEN** 系统 SHALL 将该要求列为缺失项或风险项，并提供改写或补充建议

### Requirement: 系统应生成结构化改写计划
系统 SHALL 为匹配报告生成结构化改写计划，计划条目必须指向可操作的简历字段。

#### Scenario: 生成改写条目
- **WHEN** 系统完成匹配报告
- **THEN** 系统 SHALL 为摘要、项目 bullet、经历 bullet 或技能列表生成改写计划条目

#### Scenario: 查看改写对比
- **WHEN** 用户查看改写计划
- **THEN** 系统 SHALL 展示原文、建议改写、理由、对应岗位要求和优先级

#### Scenario: 改写计划为空
- **WHEN** 简历已经高度匹配岗位
- **THEN** 系统 SHALL 返回空改写计划或低优先级优化建议，并说明没有关键缺口

### Requirement: 系统应从匹配报告生成定制简历版本
系统 SHALL 允许用户从匹配报告生成新的岗位定制简历版本，不得覆盖基础简历。

#### Scenario: 生成定制版本
- **WHEN** 用户点击从匹配报告生成定制简历
- **THEN** 系统 SHALL 创建新的 ResumeVersion，并将其关联到目标岗位

#### Scenario: 保留原始简历
- **WHEN** 系统创建定制简历版本
- **THEN** 原始 Resume SHALL 保持不变

#### Scenario: 定制版本继续导出
- **WHEN** 用户打开生成的定制简历版本
- **THEN** 系统 SHALL 允许用户使用现有 A4 预览和 PDF 导出能力

### Requirement: 前端应提供匹配报告工作流入口
系统 SHALL 在桌面 Web 前端提供清晰入口，使用户可以从岗位或简历上下文进入匹配工作流。

#### Scenario: 从岗位卡片生成报告
- **WHEN** 用户在 Jobs 页面查看目标岗位
- **THEN** 系统 SHALL 提供生成匹配报告的操作入口

#### Scenario: 查看报告结果
- **WHEN** 匹配报告生成完成
- **THEN** 系统 SHALL 在前端展示总分、匹配证据、缺失项、风险和改写计划

#### Scenario: 从报告进入定制简历
- **WHEN** 用户从匹配报告生成定制版本
- **THEN** 系统 SHALL 提供进入 Resume Studio 或打开该定制版本的路径

### Requirement: 匹配工作流应可测试且可替换 AI 实现
系统 SHALL 使用稳定 API 合同和可测试的服务边界实现匹配工作流，使后续真实 LLM 接入不破坏前端合同。

#### Scenario: 使用确定性服务生成报告
- **WHEN** 开发者运行测试
- **THEN** 系统 SHALL 使用确定性规则生成可预测的匹配报告和改写计划

#### Scenario: 后续替换 AI 生成逻辑
- **WHEN** 后续将 mock AI 服务替换为真实 LLM
- **THEN** API 响应结构 SHALL 保持兼容
