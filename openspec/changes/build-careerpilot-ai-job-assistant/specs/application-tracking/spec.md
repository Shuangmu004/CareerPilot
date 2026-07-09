## ADDED Requirements

### Requirement: 用户可以追踪投递状态
系统 SHALL 允许用户通过定义好的投递管道追踪每个目标岗位。

#### Scenario: 创建投递记录
- **WHEN** 用户选择对某个目标岗位进行投递
- **THEN** 系统 SHALL 创建一条投递记录，状态为 `saved`、`ready-to-apply`、`applied`、`interview`、`offer`、`rejected` 或 `archived`

#### Scenario: 更新投递状态
- **WHEN** 用户将投递记录移动到另一个状态
- **THEN** 系统 SHALL 持久化新状态，并在对应管道列中展示该投递记录

### Requirement: 投递记录关联岗位和简历材料
系统 SHALL 将每条投递记录关联到目标岗位，并可选关联该投递使用的定制简历版本和导出的 PDF。

#### Scenario: 关联定制简历
- **WHEN** 用户为投递记录选择一个定制简历版本
- **THEN** 系统 SHALL 在投递详情页展示该版本及其最新 PDF 导出

#### Scenario: 缺少定制简历
- **WHEN** 某条投递记录没有关联定制简历
- **THEN** 系统 SHALL 显示清晰提示，引导用户创建或关联一个简历版本

### Requirement: 用户可以维护投递备注和跟进事项
系统 SHALL 允许用户为每条投递记录保存备注、下一步事项、截止时间和面试准备内容。

#### Scenario: 添加跟进备注
- **WHEN** 用户为投递记录添加备注或截止时间
- **THEN** 系统 SHALL 保存该内容，并在投递详情页展示

#### Scenario: Dashboard 展示即将到来的跟进事项
- **WHEN** 用户打开 Dashboard
- **THEN** 系统 SHALL 展示即将到来的跟进事项和需要处理的投递记录
