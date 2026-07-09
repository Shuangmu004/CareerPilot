## Why

CareerPilot 首页已经具备沉浸式指挥舱视觉，但很多区域仍只是展示信息，用户需要先判断再手动找入口。将首页改造成“可点击导航中枢”可以让指标、信号、任务、岗位、投递状态等区域直接跳到对应工作流或详情页，减少操作摩擦。

## What Changes

- 首页 Dashboard 的主要区域都变成可点击入口，包括职业简报、优先信号、指标卡、顾问提示、下一步动作、最近岗位、投递状态和跟进提醒。
- 点击行为应跳转到对应已有页面、筛选后的页面状态，或新增的轻量详情页。
- 可新增桌面 Web 内部页面/视图，例如：
  - Dashboard Action Detail：展示单个下一步动作的详情、关联岗位、投递记录和建议动作。
  - Job Focus Detail：展示首页最近岗位或优先信号关联岗位的聚合信息。
  - Pipeline Focus View：展示从投递状态点击进入的对应状态记录。
- 所有可点击区域必须有明确 hover/focus 状态、可键盘访问，并与当前沉浸式高动态视觉保持一致。
- 不改变后端 API 契约；优先基于现有前端数据和 hash/tab 状态实现。
- 不做移动端专项适配；目标仍是桌面 Web。

## Capabilities

### New Capabilities

- `dashboard-clickthrough-navigation`: 定义 Dashboard 各区域可点击跳转、详情视图、筛选跳转和可访问交互状态。

### Modified Capabilities

- None.

## Impact

- Affected frontend files:
  - `frontend/src/main.jsx`
  - `frontend/src/styles.css`
  - `tests/test_frontend_static.py`
- No backend API changes are expected.
- No new runtime dependencies are expected.
- Verification should include static frontend tests, Vite build, and desktop screenshots of Dashboard plus at least one clicked-through target view.
