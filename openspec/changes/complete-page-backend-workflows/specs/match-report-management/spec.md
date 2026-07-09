## ADDED Requirements

### Requirement: 匹配报告应支持历史管理
系统 SHALL 支持按岗位、简历、来源和状态查询匹配报告历史。

#### Scenario: 筛选匹配报告
- **WHEN** 用户按岗位或简历筛选报告
- **THEN** 系统 SHALL 返回符合条件的匹配报告列表

#### Scenario: 删除匹配报告
- **WHEN** 用户删除匹配报告
- **THEN** 系统 SHALL 删除该报告记录，但不得删除关联简历版本

### Requirement: 匹配报告应记录重试
系统 SHALL 在重新生成匹配报告时记录重试关系和来源状态。

#### Scenario: 重试生成报告
- **WHEN** 用户基于旧报告重新生成报告
- **THEN** 系统 SHALL 创建新报告并记录其来源报告 ID
