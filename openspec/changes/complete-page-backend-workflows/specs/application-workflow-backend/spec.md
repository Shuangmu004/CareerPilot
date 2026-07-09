## ADDED Requirements

### Requirement: 投递记录应支持时间线
系统 SHALL 支持为投递记录添加时间线事件，包括跟进、面试、备注和状态变化。

#### Scenario: 添加跟进事件
- **WHEN** 用户为投递添加跟进记录
- **THEN** 系统 SHALL 创建 ApplicationEvent 并关联到该投递

#### Scenario: 查看投递时间线
- **WHEN** 用户查看投递详情
- **THEN** 系统 SHALL 返回按时间排序的事件列表

### Requirement: 投递记录应支持面试轮次和邮件草稿
系统 SHALL 支持记录面试轮次，并生成或保存跟进邮件草稿。

#### Scenario: 添加面试轮次
- **WHEN** 用户添加面试事件
- **THEN** 系统 SHALL 保存面试标题、说明和日期

#### Scenario: 保存邮件草稿
- **WHEN** 用户保存跟进邮件草稿
- **THEN** 系统 SHALL 将草稿作为投递事件保存
