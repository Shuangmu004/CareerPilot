## Why

当前 CareerPilot 前端已经能跑通核心流程，但界面仍像功能原型：视觉层级弱、信息密度不稳定、Resume Studio 和投递管道缺少专业 SaaS 工作台质感。需要在不改变后端能力的前提下重构前端体验，让项目更像可展示、可试用、可信的 AI 求职产品。

## What Changes

- 重设计 CareerPilot 前端信息架构和视觉系统，使页面更安静、清晰、工作型，而不是临时 demo。
- 优化 Dashboard，让用户能快速看到求职进展、待处理事项、最近岗位和简历状态。
- 优化 Jobs 页面，强化 JD 分析结果、匹配度、关键词和建议的展示层级。
- 优化 Resume Studio，提供更合理的三栏布局、A4 预览尺寸控制、编辑区域组织和 AI 建议审查体验。
- 优化 Applications 投递管道，让状态、岗位、简历版本和下一步动作更容易扫描。
- 增加前端响应式约束，避免文字挤压、卡片嵌套、A4 预览错位和移动端布局失控。
- 不改变现有 API 行为，不新增后端业务能力。

## Capabilities

### New Capabilities

- `careerpilot-frontend-experience`: 覆盖 CareerPilot 前端的页面布局、视觉系统、信息层级、响应式行为和核心工作流可用性。

### Modified Capabilities

- 无。

## Impact

- 主要影响 `frontend/src/main.jsx` 和 `frontend/src/styles.css`。
- 可能拆分前端组件文件以降低单文件复杂度。
- 不修改后端 API 契约。
- 不修改数据库或持久化格式。
- 需要重新运行前端构建和现有测试，必要时增加前端静态/烟雾测试。
