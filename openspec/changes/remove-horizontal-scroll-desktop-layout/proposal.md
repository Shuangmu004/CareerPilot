## Why

上一版桌面布局通过页面级横向滚动避免折叠错乱，但用户反馈不喜欢“界面不完整还要左右拖”的体验。现在需要把桌面网页版重新收敛为 1280px 内完整可用的工作台：允许上下滚动和模块内滚动，但不允许主页面横向拖动。

## What Changes

- 移除 CareerPilot 前端的页面级横向滚动策略，桌面主工作区在 1280px 宽度内应完整可见。
- 将 Resume Studio 从强制三栏同屏改为“编辑 + A4 预览”为核心的双栏桌面布局，AI 建议、版本记录和导出记录改为下方 tabs 或右侧抽屉，避免横向溢出。
- 将 Applications 投递看板从 7 列横向滚动改为纵向友好的状态筛选/分组列表，保证所有关键操作不依赖左右拖动。
- 保持桌面 Web 范围，不重新引入手机端适配或移动端折叠规则。
- 保留 A4 预览的真实画布约束，但通过预览容器内部滚动和合理宽度控制避免撑破页面。
- 更新前端静态测试和桌面截图验证，确保不存在页面级横向滚动、`min-width: 1280px` 造成的横向溢出或核心区域互相遮挡。
- 不修改后端 API、AI 服务、PDF 生成逻辑或数据模型。

## Capabilities

### New Capabilities

- `careerpilot-no-horizontal-scroll-desktop-layout`: 覆盖 CareerPilot 桌面 Web 的无页面级横向滚动布局、Resume Studio 双栏/下方辅助区、Applications 纵向投递管理和桌面验收规则。

### Modified Capabilities

- 无。

## Impact

- 主要影响 `frontend/src/styles.css` 和 `frontend/src/main.jsx` 中 Resume Studio、Applications 的页面结构。
- 更新 `tests/test_frontend_static.py`，增加禁止页面级横向滚动和桌面完整可见的静态约束。
- 需要重新生成并检查 1280px、1440px、1728px 桌面截图。
- 不影响 `backend/app/*` 的 API、数据存储、AI 分析、简历导出或 PDF 生成能力。
