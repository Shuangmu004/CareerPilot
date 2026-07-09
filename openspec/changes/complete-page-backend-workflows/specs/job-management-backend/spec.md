## ADDED Requirements

### Requirement: 岗位列表应支持搜索和筛选
系统 SHALL 支持按关键词、状态、归档状态和分析状态筛选岗位列表。

#### Scenario: 关键词搜索岗位
- **WHEN** 用户使用关键词查询岗位
- **THEN** 系统 SHALL 返回公司、角色或描述中匹配关键词的岗位

#### Scenario: 筛选归档岗位
- **WHEN** 用户按归档状态筛选岗位
- **THEN** 系统 SHALL 只返回符合归档条件的岗位

### Requirement: 岗位应支持归档和状态管理
系统 SHALL 允许用户更新岗位状态并归档不再关注的岗位。

#### Scenario: 归档岗位
- **WHEN** 用户归档岗位
- **THEN** 系统 SHALL 标记岗位为 archived 并记录归档时间

#### Scenario: 批量分析岗位
- **WHEN** 用户请求批量分析待分析岗位
- **THEN** 系统 SHALL 为符合条件的岗位生成或刷新分析结果
