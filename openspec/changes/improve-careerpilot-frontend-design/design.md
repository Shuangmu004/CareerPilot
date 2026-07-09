## Context

CareerPilot 当前前端已经实现核心功能，但页面仍是原型式拼装：视觉风格偏粗糙，Dashboard 信息价值弱，Jobs 分析结果不够突出，Resume Studio 三栏布局和 A4 预览缺少精细约束，Applications 看板扫描效率不高。

这次改动只处理前端体验，不改变后端 API、数据模型或 AI/PDF 服务行为。

## Goals / Non-Goals

**Goals:**

- 把 CareerPilot 调整为更像真实工作型 SaaS 的前端界面。
- 提升 Dashboard、Jobs、Resume Studio、Applications 四个核心页面的信息层级和可用性。
- 建立统一视觉系统，包括颜色、间距、字体、按钮、表单、面板和状态样式。
- 保证 A4 简历预览尺寸稳定，避免页面元素重叠、挤压和跳动。
- 增加响应式约束，让窄屏下仍能浏览和操作。

**Non-Goals:**

- 不改后端 API。
- 不新增真实 LLM 能力。
- 不重做产品范围或业务流程。
- 不引入大型 UI 组件库。
- 不制作营销首页或 landing page。

## Decisions

### 保持轻量 React + CSS 实现

继续使用现有 React JavaScript 和 CSS，不引入大型组件库。必要时可以把 `main.jsx` 拆成多个组件文件，但不为了样式重构引入额外框架。

理由：当前项目规模仍适合手写样式。引入大型 UI 库会让定制 A4 预览、工作台布局和视觉风格受限，也会增加依赖复杂度。

### 采用工作型 SaaS 视觉方向

界面应偏安静、清晰、信息密度适中，避免过大的装饰图形、营销式 hero、过多渐变和卡片套卡片。页面应优先服务扫描、比较和重复操作。

理由：CareerPilot 是求职工作台，不是宣传页面。用户核心任务是分析岗位、改简历、导出材料和推进投递。

### Resume Studio 作为重点页面重构

Resume Studio 应使用清晰的三块结构：左侧结构化编辑，中间 A4 预览，右侧 AI 建议/版本/导出记录。A4 预览必须有固定尺寸和缩放策略，不能挤压其他面板。

理由：简历 PDF 是产品可信度最高的展示点。只要这里显得粗糙，整个项目都会显得像玩具 demo。

### 样式使用设计 token

在 CSS 中集中定义颜色、背景、线条、文本、间距、阴影和状态色变量，减少页面之间风格漂移。

理由：当前样式直接散落在页面规则中，后续继续改会越来越不一致。设计 token 能让视觉统一，同时不引入新依赖。

## Risks / Trade-offs

- [Risk] 只改样式但信息架构仍乱 -> Mitigation: 同时调整页面 DOM 结构、标题层级和区域分组。
- [Risk] Resume Studio 三栏在小屏不可用 -> Mitigation: 桌面三栏，窄屏折叠为单列，并让 A4 预览独立滚动/缩放。
- [Risk] 视觉变漂亮但功能不可测 -> Mitigation: 保留现有 API 调用和测试，并增加前端静态 smoke 检查。
- [Risk] 过度设计拖慢实现 -> Mitigation: 聚焦四个核心页面，不做主题系统、动画系统或复杂拖拽。

## Migration Plan

1. 先重构 CSS token 和基础布局。
2. 再分别优化 Dashboard、Jobs、Resume Studio 和 Applications。
3. 保持现有 API 调用路径不变。
4. 运行 `npm run build` 和后端测试，确认功能未回归。
5. 如有必要，更新前端静态测试以覆盖关键页面标识和 A4 约束。

## Open Questions

- 是否需要后续加入浅色/深色主题切换？
- Resume Studio 是否要继续保留三栏，还是改成编辑/预览双栏加右侧抽屉？
- 是否需要为简历模板增加第二个视觉风格，还是先打磨当前 modern 模板？
