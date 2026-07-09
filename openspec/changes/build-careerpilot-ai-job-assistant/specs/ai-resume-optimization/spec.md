## ADDED Requirements

### Requirement: 系统生成可审查的简历建议
系统 SHALL 将 AI 简历优化结果生成为可审查的修改建议，而不是自动覆盖用户简历内容。

#### Scenario: 为目标岗位生成建议
- **WHEN** 用户请求为某份简历和已分析目标岗位生成优化建议
- **THEN** 系统 SHALL 为相关简历 section 生成建议，并提供与目标岗位相关的理由

#### Scenario: 应用建议
- **WHEN** 用户接受一条建议
- **THEN** 系统 SHALL 只将该建议应用到简历草稿，并保留用户继续手动编辑的能力

#### Scenario: 拒绝建议
- **WHEN** 用户拒绝一条建议
- **THEN** 系统 SHALL 保持原始简历内容不变

### Requirement: 系统支持定向内容优化
系统 SHALL 支持对个人摘要、经历 bullet、项目 bullet、关键词匹配和一页简历压缩进行定向 AI 优化。

#### Scenario: 优化 bullet point
- **WHEN** 用户请求优化选定工作经历或项目经历的 bullet
- **THEN** 系统 SHALL 返回保留事实内容、并在可用时强调可量化影响的改写 bullet

#### Scenario: 压缩为一页
- **WHEN** 简历超过一页 A4 且用户请求压缩
- **THEN** 系统 SHALL 建议更短表述或建议移除低优先级内容，且不得改变事实

### Requirement: 系统记录 AI 生成上下文
系统 SHALL 记录 AI 建议的 prompt 意图、来源简历版本、目标岗位、生成结果和用户操作。

#### Scenario: 记录生成建议
- **WHEN** 系统生成一条 AI 建议
- **THEN** 系统 SHALL 持久化生成上下文，并将建议标记为 pending、accepted、rejected 或 superseded

#### Scenario: 查看建议理由
- **WHEN** 用户打开建议详情
- **THEN** 系统 SHALL 展示来源 section、建议替换内容和建议理由
