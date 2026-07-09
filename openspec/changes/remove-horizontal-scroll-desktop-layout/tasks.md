## 1. 页面级横向滚动治理

- [x] 1.1 在 `frontend/src/styles.css` 中移除 `html`、`body`、`.app-shell` 造成页面级横向滚动的 `overflow-x: auto` 和强制最小宽度策略。
- [x] 1.2 调整 `.workspace`、页面头部、面板、表单和列表容器，使其在 1280px 桌面宽度内使用 `min-width: 0`、`max-width: 100%` 和可控 grid/flex 轨道。
- [x] 1.3 保留桌面 Web 范围，不恢复手机端 `@media (max-width...)` 折叠规则。
- [x] 1.4 为长文本、路径、按钮组和状态标签补充换行、截断或内部滚动规则，避免内容撑出页面宽度。

## 2. Resume Studio 无横向滚动布局

- [x] 2.1 调整 `frontend/src/main.jsx` 中 Resume Studio 的结构，将 AI 建议、版本记录和导出记录从右侧第三列迁移到下方辅助区。
- [x] 2.2 为辅助区实现 tabs 或等价切换结构，至少覆盖 AI 建议、版本记录、导出记录。
- [x] 2.3 将 `.studio` 从三栏布局改为 1280px 内可完整展示的双栏核心布局。
- [x] 2.4 调整编辑区和预览区的高度、滚动和 sticky 规则，保证主要操作区可见且内容通过上下滚动访问。
- [x] 2.5 调整 A4 预览容器显示尺寸，保留导出语义但不撑破页面宽度。
- [x] 2.6 确认 `.paper` 不重新使用 `transform: scale(...)` 作为布局修复手段。

## 3. Applications 纵向投递管理

- [x] 3.1 将 Applications 默认视图从 7 列横向看板改为状态筛选加纵向投递列表。
- [x] 3.2 在 `frontend/src/main.jsx` 中增加当前状态筛选状态，并支持全部状态和单状态切换。
- [x] 3.3 为投递列表卡片展示岗位、公司、当前状态、关联版本、备注和状态修改控件。
- [x] 3.4 移除或停用 `.kanban`、`.pipeline-column` 等默认横向滚动看板样式。
- [x] 3.5 为投递卡片中的长岗位名、公司名、备注和版本信息添加防溢出规则。

## 4. 桌面验证与回归测试

- [x] 4.1 更新 `tests/test_frontend_static.py`，检查不存在页面级 `overflow-x: auto` 和强制桌面最小宽度导致的横向滚动策略。
- [x] 4.2 更新静态测试，检查 Resume Studio 使用双栏核心布局和辅助 tabs，而不是三栏横向溢出布局。
- [x] 4.3 更新静态测试，检查 Applications 使用纵向列表和状态筛选，不再依赖 7 列横向看板。
- [x] 4.4 运行 `npm run build` 验证前端构建通过。
- [x] 4.5 运行后端测试，确认布局改动未破坏 API 流程。
- [x] 4.6 使用 Chrome headless 生成 1280px、1440px、1728px 的 Dashboard、Resume Studio、Applications 截图。
- [x] 4.7 手动检查截图，确认无页面级横向滚动、无明显遮挡、核心操作在 1280px 内完整可见。
