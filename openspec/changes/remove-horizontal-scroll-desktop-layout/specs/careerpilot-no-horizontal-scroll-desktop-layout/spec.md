## ADDED Requirements

### Requirement: 桌面主页面不得出现页面级横向滚动
系统 SHALL 在桌面 Web 视口下保持主页面完整可见，不得依赖页面级横向滚动展示核心导航、标题、操作按钮或主要内容。

#### Scenario: 1280px 桌面视口
- **WHEN** 用户在 1280px 宽度的桌面浏览器中打开 CareerPilot
- **THEN** 系统 SHALL 在不左右拖动页面的情况下展示当前页面的核心内容和主要操作

#### Scenario: 1440px 桌面视口
- **WHEN** 用户在 1440px 宽度的桌面浏览器中打开 CareerPilot
- **THEN** 系统 SHALL 不产生页面级横向滚动条

#### Scenario: 1728px 桌面视口
- **WHEN** 用户在 1728px 宽度的桌面浏览器中打开 CareerPilot
- **THEN** 系统 SHALL 使用额外宽度提升舒适度，而不是改变核心信息架构

### Requirement: Resume Studio 应使用无页面横向滚动的桌面布局
系统 SHALL 将 Resume Studio 设计为 1280px 内完整可用的桌面编辑界面，核心编辑区和 A4 预览区同屏展示，辅助信息不得撑出页面宽度。

#### Scenario: 查看简历工作台
- **WHEN** 用户进入 Resume Studio 页面
- **THEN** 系统 SHALL 同屏展示结构化编辑区和 A4 预览区

#### Scenario: 查看 AI 建议和记录
- **WHEN** 用户需要查看 AI 建议、版本记录或导出记录
- **THEN** 系统 SHALL 在下方辅助区、tabs 或抽屉中展示这些内容，而不是依赖第三列导致页面横向滚动

#### Scenario: 编辑内容较长
- **WHEN** 简历字段、AI 建议或历史记录内容较长
- **THEN** 系统 SHALL 使用容器内部上下滚动、换行或截断保持页面宽度稳定

### Requirement: A4 预览不得撑破桌面页面宽度
系统 SHALL 保留 A4 简历预览的打印语义，同时控制编辑界面中的预览显示尺寸，使其不造成页面级横向滚动。

#### Scenario: 预览 A4 简历
- **WHEN** 用户在 Resume Studio 中查看简历预览
- **THEN** 系统 SHALL 保持 A4 画布的导出语义，并在预览容器内控制显示宽度

#### Scenario: 预览内容高度超过可视区域
- **WHEN** A4 预览内容高度超过当前可视区域
- **THEN** 系统 SHALL 允许预览容器内部上下滚动

#### Scenario: 布局空间不足
- **WHEN** 编辑区和预览区在 1280px 桌面宽度下并排展示
- **THEN** 系统 SHALL 不使用 `.paper { transform: scale(...) }` 作为主布局修复手段

### Requirement: Applications 应使用纵向投递管理布局
系统 SHALL 使用不依赖页面横向滚动的投递管理布局展示 Applications 页面。

#### Scenario: 查看投递页面
- **WHEN** 用户进入 Applications 页面
- **THEN** 系统 SHALL 展示状态筛选或状态分组，并以纵向列表展示投递记录

#### Scenario: 切换投递状态筛选
- **WHEN** 用户选择某个投递状态
- **THEN** 系统 SHALL 在当前页面宽度内更新投递列表，而不需要左右拖动页面

#### Scenario: 投递卡片存在长文本
- **WHEN** 投递卡片中存在长岗位名、公司名、备注或版本信息
- **THEN** 系统 SHALL 使用换行、截断或局部滚动，避免内容撑破页面宽度

### Requirement: 验证应覆盖无横向滚动桌面布局
系统 SHALL 为无页面横向滚动的桌面布局增加静态测试和截图检查。

#### Scenario: 运行前端静态测试
- **WHEN** 开发者运行测试
- **THEN** 测试 SHALL 检查页面级横向滚动规则、Resume Studio 布局、Applications 纵向布局和禁止 `.paper` transform 缩放等约束

#### Scenario: 生成桌面截图
- **WHEN** 开发者使用 Chrome headless 生成桌面截图
- **THEN** 截图 SHALL 覆盖 1280px、1440px 和 1728px 宽度下的 Dashboard、Resume Studio 和 Applications
