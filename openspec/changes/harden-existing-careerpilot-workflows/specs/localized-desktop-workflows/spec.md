## ADDED Requirements

### Requirement: 桌面 Web 可见文案中文化
桌面 Web 前端 SHALL 将所有面向用户的页面标题、按钮、标签、状态、枚举、错误和空状态文案显示为中文。

#### Scenario: 页面页头为中文
- **WHEN** 用户访问总览、岗位、简历工作台、策略、素材、投递和设置页面
- **THEN** 页面主标题、说明和导航 MUST 使用中文，不得把 `Overview`、`Jobs`、`Resume Studio` 作为主要展示文案

#### Scenario: 状态枚举中文展示
- **WHEN** 页面展示投递、建议、候选素材、匹配报告、导出记录或 AI 调用状态
- **THEN** 前端 MUST 将 `saved`、`ready-to-apply`、`applied`、`interview`、`offer`、`rejected`、`archived`、`fallback`、`rules` 等内部值映射为中文

#### Scenario: AI 元信息中文展示
- **WHEN** 页面展示 provider、model、ai_call_id 或输出模式
- **THEN** 前端 MUST 使用“服务商”“模型”“调用编号”“输出模式”等中文标签

### Requirement: 简历预览模板中文化
简历 A4 预览和导出模板 SHALL 使用中文 section 标题，避免显示英文模板占位标题。

#### Scenario: A4 预览中文标题
- **WHEN** 用户打开简历工作台或整页预览
- **THEN** 预览中的 `Profile`、`Projects`、`Experience`、`Skills` MUST 显示为“个人简介”“项目经历”“工作经历”“技能”

#### Scenario: 导出文件中文标题一致
- **WHEN** 用户导出 PDF 或 HTML 预览
- **THEN** 导出文件中的简历 section 标题 MUST 与页面预览的中文标题一致

### Requirement: 操作反馈中文且可执行
系统 SHALL 对所有现有操作提供中文成功、失败、处理中和空状态反馈。

#### Scenario: 保存和删除反馈中文
- **WHEN** 用户保存、删除、归档、恢复、复制、重命名或回滚记录
- **THEN** 页面 MUST 显示中文反馈，并说明结果或失败原因

#### Scenario: 网络错误中文可操作
- **WHEN** 浏览器无法连接后端或接口失败
- **THEN** 页面 MUST 显示中文提示，说明需要确认后端服务、API 地址或配置
