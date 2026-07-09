## Context

用户已明确：当前只要求桌面 Web 版，不要求移动端。当前样式的问题不是“移动端做得不够好”，而是桌面产品中混入了移动折叠逻辑，导致 1480px、1180px、860px 等断点触发时 Resume Studio、A4 预览和投递看板产生布局跳变。

当前 CSS 中的风险点包括：

- `.studio` 在 1480px 和 1180px 下改变列数。
- `.paper` 在 1180px 和 860px 下使用 `transform: scale()`，会影响视觉尺寸、滚动区域和周围布局计算。
- `.kanban` 和 `.dashboard-grid` 同时承担桌面和窄屏布局职责，导致列宽策略不稳定。
- 页面没有明确桌面最小工作宽度，浏览器变窄时会试图压缩复杂工作台。

调研结论：桌面工作台应优先采用明确的最小宽度、稳定 grid/flex 轨道、`minmax()`、`min-width: 0`、局部滚动和文本换行策略；当视口低于产品最小桌面宽度时，应保持工作台宽度并出现页面级滚动，而不是继续折叠复杂面板。

## Goals / Non-Goals

**Goals:**

- 将 CareerPilot 前端定义为桌面 Web 工作台，设定明确的最小桌面工作宽度。
- 保证 Dashboard、Jobs、Resume Studio、Applications 在 1280px、1440px、1728px 等桌面宽度下稳定。
- 移除或改写导致桌面错乱的移动断点和 `transform: scale()` 缩放策略。
- 让 Resume Studio 的编辑区、A4 预览区、右侧记录区使用稳定列宽和局部滚动。
- 让投递看板使用稳定列宽和横向滚动，而不是压缩到不可读。
- 增加桌面布局验证，覆盖 CSS 规则和截图检查。

**Non-Goals:**

- 不做手机端适配。
- 不把应用改成移动优先。
- 不引入新的 UI 组件库。
- 不修改后端 API、数据结构、AI 建议逻辑或 PDF 生成逻辑。

## Decisions

### 设定桌面最小工作宽度

应用 shell 设置桌面最小内容宽度，例如 `min-width: 1280px` 或使用 `--desktop-min-width` token。视口低于该宽度时允许页面横向滚动。

理由：CareerPilot 是桌面工作台，Resume Studio 和投递看板天然需要横向空间。强行在小宽度下折叠三栏会牺牲可用性并造成错乱。

备选方案：继续移动优先折叠。该方案与用户当前目标冲突，不采用。

### 桌面断点只用于优化，不用于结构性重排

保留少量桌面宽度优化，但不再在桌面范围内把核心工作区从三栏折叠成一栏。低于最小桌面宽度时，页面滚动承接空间不足。

理由：结构性折叠是当前错乱根因。桌面版应保持可预测布局。

### A4 预览使用固定画布和局部滚动

A4 预览区保持固定的 `210mm x 297mm` 简历画布。外层容器负责滚动，不使用 `transform: scale()` 作为桌面布局手段。

理由：`transform` 不参与正常布局尺寸计算，容易造成预览视觉尺寸和容器尺寸不一致，进而影响滚动和重叠判断。

### 看板使用固定列宽和横向滚动

Applications 管道列使用固定或范围稳定的列宽，例如 `minmax(240px, 280px)`，外层横向滚动。列内使用垂直滚动。

理由：看板适合横向扫描。压缩 7 列到同一视口会让文字和控件不可读。

### 长内容使用明确换行/截断/滚动策略

岗位描述、AI 建议、导出路径、简历 bullet 等长内容需要在具体容器内处理：正文可换行，路径/记录可 `overflow-wrap: anywhere`，卡片标题可单行省略。

理由：桌面布局稳定不仅取决于网格，也取决于内容不能撑爆轨道。

## Risks / Trade-offs

- [Risk] 低于 1280px 时出现横向滚动 -> Mitigation: 这是桌面版可接受行为，比折叠错乱更可控。
- [Risk] A4 预览不缩放后占用较大空间 -> Mitigation: 让预览区局部滚动，并保证工作台最小宽度。
- [Risk] 删除移动断点后手机访问体验下降 -> Mitigation: 本变更明确不支持手机端，后续如需要移动端可单独做 mobile proposal。
- [Risk] 页面截图验证依赖本机 Chrome -> Mitigation: 静态测试覆盖 CSS 关键约束，截图作为人工/本机验证补充。

## Migration Plan

1. 定义 `--desktop-min-width`、面板宽度、看板列宽和 A4 预览容器 token。
2. 移除 1180px/860px 下导致桌面结构变化的核心折叠规则。
3. 为 `.app-shell`、`.workspace`、`.studio`、`.preview-frame`、`.kanban` 添加稳定 min-width 与 overflow 策略。
4. 更新前端静态测试，禁止 `transform: scale()` 用于 `.paper` 桌面布局。
5. 使用 Chrome headless 截图验证 1280px、1440px、1728px 桌面宽度。
6. 运行 `npm run build` 和后端测试。

## Open Questions

- 桌面最小工作宽度最终定为 1280px 还是 1366px？
- Resume Studio 右侧记录区是否保持同屏，还是允许右侧列独立横向滚动？
