## Context

CareerPilot 当前是 React + Vite 单页应用，页面切换由 `active` tab state 和 URL hash 管理。Dashboard 已经升级为沉浸式动态指挥舱，但多数区域仍只是展示信息：用户看到指标、最近岗位、投递状态或下一步动作后，还需要手动去侧边栏找对应页面。

用户希望“首页增加点击跳转功能，尽量每个部分点击都可以跳转，可以新建一些页面”。这适合在现有单页架构上增强 Dashboard 的 clickthrough 行为，而不是引入完整路由系统。

## Goals / Non-Goals

**Goals:**

- 让 Dashboard 主要区域都成为明确可点击入口。
- 点击入口能跳到对应已有 tab、筛选状态、详情视图或新增的轻量内部页面。
- 保持当前沉浸式高动态视觉，所有可点击区域有 hover/focus/active 反馈。
- 支持键盘访问和清晰焦点状态。
- 不改变后端 API 契约。

**Non-Goals:**

- 不引入 React Router 或新的路由库。
- 不新增后端接口。
- 不做移动端专项适配。
- 不把所有业务页面重写为新架构。

## Decisions

### Decision 1: 扩展现有 hash/tab 模型，而不是引入路由库

选择：

- 继续使用 `switchTab(tabId)` 和 `TAB_HASH`。
- 新增必要的 hash，如 `#dashboard-action`, `#signal-focus`, `#advisor-focus`, `#job-focus`, `#pipeline-focus`, `#follow-up-focus`。
- 在 `App` 中增加轻量 selection state，用来承载从 Dashboard 点击传递的上下文，例如目标 job id、application status、action id、follow-up application id。

理由：

- 当前项目是单文件 React，没有路由库。
- hash/tab 模式已被测试覆盖，改动更小。
- 用户需要的是首页跳转和内部详情，不是完整 URL 路由系统。

替代方案：

- 引入 React Router。URL 表达更强，但会扩大范围并影响现有测试与页面结构。

### Decision 1.1: Focus 小页面进入左侧二级子导航

选择：

- 主导航仍保持 7 项：总览、岗位、简历工作台、策略、素材、投递、设置。
- 在父导航下显示可展开/收起的二级子导航：
  - 总览：行动详情、优先信号、顾问建议。
  - 岗位：岗位聚焦。
  - 投递：管道聚焦、跟进提醒。
- 当前激活子页时，父导航和子项都高亮；从 Dashboard clickthrough 跳转时自动展开对应父导航。
- 子导航只负责呈现轻量 Focus 页面，不改变主模块页面职责。

理由：

- 第一轮 Focus 页面只能通过点击进入，用户无法从全局导航发现。
- 子导航能表达 Focus 与父模块的关系，同时避免把主导航从 7 项扩张成过多平级入口。
- 继续使用现有 hash/tab state，保持桌面 Web 范围和无新依赖约束。

### Decision 2: Dashboard 区域使用语义化 clickable component

选择：

- 指标卡、最近岗位、投递状态、任务行、顾问提示等使用 `<button>` 或带键盘处理的语义元素。
- 提供统一 class，如 `clickthrough-card`、`clickthrough-row`、`clickthrough-target`。
- 点击后调用明确 handler，例如 `openSignalFocus()`, `openAdvisorFocus()`, `openActionFocus(actionId)`, `openJobFocus(jobId)`, `openPipelineFocus(status)`, `openFollowUpFocus(applicationId)`。
- Dashboard 入口必须按语义分流，避免 3 个以上区域落到同一个页面：
  - CareerPilot Advisor 按钮 → Strategy 主页面。
  - 优先信号整块 → Signal Focus。
  - 目标岗位指标 → Jobs 主页面。
  - 简历指标 → Resume Studio 主页面。
  - 投递指标 → Pipeline Focus 汇总视图。
  - 待处理指标 → Action Focus 列表视图。
  - 顾问提示 → Advisor Focus。
  - 下一步动作行 → Action Focus。
  - 最近岗位行 → Job Focus。
  - 投递状态行 → Pipeline Focus。
  - 跟进提醒行 → Follow-up Focus。

理由：

- 保证键盘可访问。
- 让视觉反馈和测试更容易统一。
- 每个 Dashboard 区块的“查看”语义不同，必须落到不同上下文，而不是偷懒复用主页面。

替代方案：

- 使用普通 div + onClick。实现快，但可访问性差。

### Decision 3: 新增轻量 Focus 视图，而不是创建完整独立页面文件

选择：

- 在 `main.jsx` 内新增几个 Dashboard-driven 视图组件：
  - `ActionFocus`
  - `SignalFocus`
  - `AdvisorFocus`
  - `JobFocus`
  - `PipelineFocus`
  - `FollowUpFocus`
- 它们仍然复用现有 `jobs`、`applications`、`resumes`、`versions`、`matchReports` 数据。

理由：

- 当前前端所有页面组件都在 `main.jsx`，继续沿用项目模式。
- 不需要新增后端 API。
- 可以满足“可以新建一些页面”的用户诉求，同时保持范围可控。
- 新页面按真实语义拆开：Signal 关注 brief/workflow stage，Advisor 关注顾问说明和统计依据，Follow-up 关注日期提醒和关联投递。

替代方案：

- 新建多文件页面模块。长期更干净，但当前代码库并未采用这种组织方式。

### Decision 4: Clickthrough 不伪造数据，只做已有数据的聚合

选择：

- Focus 视图只展示已有前端 state 和后端返回记录。
- 如果缺少关联记录，展示可行动空状态，例如“回到岗位页补充 JD”。

理由：

- CareerPilot 已有严格 AI 输出和真实素材约束。
- 首页跳转不能变成假详情或假实时数据。

## Risks / Trade-offs

- 首页可点击区域过多可能造成用户迷失 → 使用统一 hover/focus 样式和明确 CTA 文案。
- 新 hash 状态可能和现有 tab 切换冲突 → 集中维护 `TAB_HASH` / `TAB_TO_HASH` 和 clickthrough state 初始化。
- Focus 视图可能重复已有页面信息 → 只做聚合和上下文承接，不替代完整 Jobs/Applications 页面。
- 单文件 `main.jsx` 会继续变大 → 保持新增组件小而独立，后续可再拆分。

## Migration Plan

1. 更新静态测试，锁定二级子导航 class、hash、父子高亮结构和新 Focus 组件。
2. 在 `main.jsx` 中新增 `NAV_ITEMS` 子导航模型、展开状态和 Dashboard clickthrough handler。
3. 新增 `SignalFocus`、`AdvisorFocus`、`FollowUpFocus`，并调整 `ActionFocus` 支持无选中时的待处理列表。
4. 按映射表改造 Dashboard 11 个可点击区域，避免过度复用 Jobs/Applications/Strategy。
5. 在 `styles.css` 中增加沉浸式子导航、focus 统计、提醒详情样式，保留已有 clickthrough 和 reduced-motion 行为。
6. 运行静态测试、Vite build，并截取 Dashboard 与至少两个新 Focus 页面 1440px 桌面截图验证。
