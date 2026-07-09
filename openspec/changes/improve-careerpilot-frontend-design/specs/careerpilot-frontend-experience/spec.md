## ADDED Requirements

### Requirement: 前端应呈现专业工作台视觉系统
系统 SHALL 使用统一的颜色、字体层级、间距、边框、按钮和表单样式，使 CareerPilot 呈现为专业的 AI 求职 SaaS 工作台。

#### Scenario: 页面加载后视觉系统一致
- **WHEN** 用户打开任意主要页面
- **THEN** 系统 SHALL 使用一致的导航、页面标题、操作按钮、面板、表单和状态样式

#### Scenario: 页面不是营销落地页
- **WHEN** 用户打开应用首页
- **THEN** 系统 SHALL 直接展示可操作的 Dashboard，而不是 hero/营销介绍页

### Requirement: Dashboard 应能快速扫描求职进展
系统 SHALL 在 Dashboard 中清晰展示岗位数量、简历版本、投递状态、待处理事项和最近活动。

#### Scenario: 查看 Dashboard
- **WHEN** 用户进入 Dashboard
- **THEN** 系统 SHALL 展示关键指标、待处理任务、最近岗位和投递状态摘要

#### Scenario: 无数据或少数据状态
- **WHEN** 某类数据为空
- **THEN** 系统 SHALL 展示明确的空状态和下一步操作，而不是留下空白区域

### Requirement: Jobs 页面应突出 JD 分析和匹配度
系统 SHALL 让岗位录入、JD 分析结果、关键词、匹配度和推荐改进点形成清晰的信息层级。

#### Scenario: 查看已分析岗位
- **WHEN** 用户在 Jobs 页面查看已分析岗位
- **THEN** 系统 SHALL 优先展示岗位身份、分析状态、匹配分、关键词和推荐改进点

#### Scenario: 分析中或失败状态
- **WHEN** JD 分析正在进行或失败
- **THEN** 系统 SHALL 展示明确的 loading、错误和重试状态

### Requirement: Resume Studio 应提供稳定的三栏编辑体验
系统 SHALL 将 Resume Studio 组织为结构化编辑、A4 预览和 AI 建议/版本记录三块区域，并保持各区域尺寸稳定。

#### Scenario: 编辑简历内容
- **WHEN** 用户在 Resume Studio 修改简历字段
- **THEN** 系统 SHALL 在不造成布局跳动的情况下更新 A4 预览

#### Scenario: 查看 A4 预览
- **WHEN** 用户查看简历预览
- **THEN** 系统 SHALL 保持 A4 比例、稳定宽高约束和可读字号，且不得让预览内容与其他 UI 重叠

#### Scenario: 审查 AI 建议
- **WHEN** 用户查看 AI 建议
- **THEN** 系统 SHALL 清晰区分原文、建议、理由和接受/拒绝操作

### Requirement: Applications 页面应适合扫描和重复操作
系统 SHALL 将投递管道设计为可扫描的工作看板，清楚呈现岗位、公司、状态、关联简历和下一步动作。

#### Scenario: 查看投递管道
- **WHEN** 用户进入 Applications 页面
- **THEN** 系统 SHALL 展示状态列、投递卡片、岗位身份、关联简历和状态修改控件

#### Scenario: 管道列内容较多
- **WHEN** 投递记录超过单屏可见范围
- **THEN** 系统 SHALL 保持列宽稳定并允许横向或纵向滚动，不得压缩到文字不可读

### Requirement: 前端应具备响应式和文本防溢出约束
系统 SHALL 在桌面和移动宽度下保持可用布局，并避免文字、按钮、A4 预览或卡片互相遮挡。

#### Scenario: 桌面宽度
- **WHEN** 视口宽度大于等于 1280px
- **THEN** 系统 SHALL 使用适合工作台的多列布局，并保持主要操作可见

#### Scenario: 窄屏宽度
- **WHEN** 视口宽度小于 860px
- **THEN** 系统 SHALL 将多列布局折叠为单列或可滚动区域，并保持文字和按钮可读

#### Scenario: 长文本内容
- **WHEN** 岗位描述、AI 建议或简历 bullet 很长
- **THEN** 系统 SHALL 让文本在容器内换行或滚动，不得溢出遮挡相邻内容
