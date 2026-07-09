## ADDED Requirements

### Requirement: 应用应声明桌面最小工作宽度
系统 SHALL 将 CareerPilot 前端定义为桌面 Web 工作台，并为应用 shell 声明最小桌面工作宽度。

#### Scenario: 桌面最小宽度
- **WHEN** 用户在桌面浏览器中打开应用
- **THEN** 系统 SHALL 使用不小于 1280px 的稳定工作台宽度

#### Scenario: 视口低于桌面最小宽度
- **WHEN** 浏览器视口宽度低于最小桌面工作宽度
- **THEN** 系统 SHALL 保持工作台布局并允许页面横向滚动，而不是强制折叠核心面板

### Requirement: Resume Studio 桌面布局应稳定
系统 SHALL 在桌面宽度下保持 Resume Studio 的结构化编辑区、A4 预览区、建议/记录区三块区域稳定，不得因桌面宽度变化出现错位。

#### Scenario: 1280px 桌面宽度
- **WHEN** 视口宽度为 1280px
- **THEN** Resume Studio SHALL 保持可操作布局，且编辑区、A4 预览区、建议/记录区不得互相遮挡

#### Scenario: 1440px 桌面宽度
- **WHEN** 视口宽度为 1440px
- **THEN** Resume Studio SHALL 保持稳定列宽和局部滚动，不得把核心区域折叠成移动布局

#### Scenario: 1728px 桌面宽度
- **WHEN** 视口宽度为 1728px
- **THEN** Resume Studio SHALL 利用额外空间展示更完整的三栏工作台，而不改变功能层级

### Requirement: A4 预览不应依赖 transform 缩放修复桌面布局
系统 SHALL 使用固定 A4 画布和外层滚动容器呈现简历预览，不得在桌面布局中依赖 `transform: scale()` 修复尺寸不足。

#### Scenario: 查看 A4 预览
- **WHEN** 用户进入 Resume Studio
- **THEN** A4 预览 SHALL 保持 210mm x 297mm 的稳定画布约束

#### Scenario: 预览区域空间不足
- **WHEN** 预览区域空间不足以完整展示 A4 画布
- **THEN** 系统 SHALL 在预览容器内滚动，而不是缩放画布导致布局计算不一致

### Requirement: Applications 看板应使用稳定列宽
系统 SHALL 使用稳定的投递管道列宽和横向滚动策略展示 Applications 页面。

#### Scenario: 查看投递管道
- **WHEN** 用户进入 Applications 页面
- **THEN** 系统 SHALL 使用稳定列宽展示所有状态列，并允许横向滚动

#### Scenario: 长岗位名称或备注
- **WHEN** 投递卡片中存在长岗位名称、公司名或备注
- **THEN** 系统 SHALL 截断、换行或局部滚动该内容，不得撑破管道列

### Requirement: 桌面布局验证应覆盖关键宽度
系统 SHALL 为桌面布局添加验证，覆盖 1280px、1440px 和 1728px 等关键桌面宽度。

#### Scenario: 运行前端静态测试
- **WHEN** 开发者运行测试
- **THEN** 测试 SHALL 检查桌面最小宽度、A4 画布、看板列宽和禁止桌面 transform 缩放等关键约束

#### Scenario: 运行桌面截图检查
- **WHEN** 开发者使用 Chrome headless 生成桌面截图
- **THEN** 截图 SHALL 覆盖至少 Dashboard 和 Resume Studio 的桌面布局
