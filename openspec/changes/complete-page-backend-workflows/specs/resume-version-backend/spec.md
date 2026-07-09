## ADDED Requirements

### Requirement: 简历版本应支持管理操作
系统 SHALL 支持复制、重命名、删除和查看简历版本详情。

#### Scenario: 复制简历版本
- **WHEN** 用户复制一个简历版本
- **THEN** 系统 SHALL 创建内容相同但 ID 不同的新版本

#### Scenario: 重命名简历版本
- **WHEN** 用户修改版本标题
- **THEN** 系统 SHALL 更新该版本标题且不改变版本内容

#### Scenario: 删除简历版本
- **WHEN** 用户删除未被投递记录使用的版本
- **THEN** 系统 SHALL 删除该版本

### Requirement: 简历版本应支持回滚
系统 SHALL 支持把某个版本内容回滚到基础简历或创建新的回滚版本。

#### Scenario: 创建回滚版本
- **WHEN** 用户从历史版本执行回滚
- **THEN** 系统 SHALL 创建一个新的 ResumeVersion，保留原版本不变
