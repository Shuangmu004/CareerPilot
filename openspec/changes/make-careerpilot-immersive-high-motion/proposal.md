## Why

CareerPilot 已具备完整求职工作流，但当前视觉与交互仍偏静态工作台，无法充分表达“AI 职业作战室”的产品气质。用户明确希望整个产品升级为沉浸式高动态风格，因此需要把现有 Editorial Dashboard 方向扩展为全产品一致的深色沉浸体验。

## What Changes

- 将全产品视觉系统升级为沉浸式深色 Career War Room 风格，覆盖 Dashboard、Jobs、Resume Studio、Strategy、Evidence、Applications、Settings。
- 引入高动态但可控的桌面交互：页面入场、面板聚焦、状态扫光、进度脉冲、任务选中、AI 生成状态反馈、右侧信号栏、机会雷达或同等动态状态组件。
- 保留现有业务流程、API 契约、数据来源、AI 严格输出语义和投递/简历/素材工作流。
- Resume Studio 需要在沉浸式 shell 中保留 A4 简历预览的白纸可读性，不能把简历纸张本身改成深色。
- 所有动态效果必须支持 `prefers-reduced-motion` 降级，并保持桌面 Web 可读性与键盘可访问性。
- 不做移动端专项适配；本次目标是桌面 Web 产品体验。

## Capabilities

### New Capabilities

- `immersive-high-motion-experience`: 定义 CareerPilot 全产品沉浸式高动态桌面体验，包括视觉系统、动态交互、页面覆盖范围、无障碍和 reduced-motion 要求。

### Modified Capabilities

- None.

## Impact

- Affected frontend files:
  - `frontend/src/main.jsx`
  - `frontend/src/styles.css`
  - `tests/test_frontend_static.py`
- Affected UX surfaces:
  - Dashboard
  - Jobs
  - Resume Studio
  - Strategy
  - Evidence
  - Applications
  - Settings
- No backend API changes are expected.
- No new runtime dependencies are required by default. If implementation later needs animation helpers, it must justify the dependency and preserve build performance.
- Verification will include static frontend tests, Vite build, and desktop browser screenshots around 1440px.
