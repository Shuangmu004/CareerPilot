## ADDED Requirements

### Requirement: 用户可以编辑结构化简历内容
系统 SHALL 将简历保存为结构化数据，并为基本信息、摘要、教育经历、工作经历、项目经历和技能提供编辑控件。

#### Scenario: 编辑简历 section
- **WHEN** 用户修改结构化简历字段
- **THEN** 系统 SHALL 更新简历草稿数据，并在预览中反映该修改

#### Scenario: 保存简历草稿
- **WHEN** 用户保存简历草稿
- **THEN** 系统 SHALL 持久化结构化简历数据，且不得将其压平成纯文本

### Requirement: 用户可以将简历预览为 A4 文档
系统 SHALL 使用当前结构化简历数据，将选定简历模板渲染为可视化 A4 预览。

#### Scenario: 内容修改后预览更新
- **WHEN** 用户编辑简历内容
- **THEN** A4 预览 SHALL 在选定模板中展示修改后的内容

#### Scenario: 内容超过一页
- **WHEN** 渲染后的简历内容超过单页 A4
- **THEN** 系统 SHALL 显示溢出警告，并指出导致溢出的 section

### Requirement: 用户可以创建岗位定制简历版本
系统 SHALL 允许用户保存多个简历版本，并将某个版本关联到目标岗位机会。

#### Scenario: 保存定制版本
- **WHEN** 用户为目标岗位保存当前简历
- **THEN** 系统 SHALL 创建一个同时关联基础简历和目标岗位的版本记录

#### Scenario: 查看版本历史
- **WHEN** 用户打开简历版本历史
- **THEN** 系统 SHALL 展示已保存版本的目标岗位、创建时间、模板和导出状态

### Requirement: 用户可以导出 PDF 简历
系统 SHALL 将选定简历版本导出为与 A4 预览布局一致的 PDF。

#### Scenario: 导出 PDF
- **WHEN** 用户请求为某个简历版本导出 PDF
- **THEN** 系统 SHALL 生成 PDF 文件并提供下载链接

#### Scenario: PDF 导出失败
- **WHEN** PDF 生成失败
- **THEN** 系统 SHALL 记录失败状态，并向用户显示可重试的错误状态
