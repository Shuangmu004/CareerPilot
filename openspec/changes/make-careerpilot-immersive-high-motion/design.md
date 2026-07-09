## Context

CareerPilot 当前是 React + Vite 单页桌面 Web 应用，主要前端实现集中在 `frontend/src/main.jsx` 和 `frontend/src/styles.css`。现有产品已经覆盖岗位、简历、策略、素材、投递和设置等完整求职工作流，并已将 Dashboard 升级为 Editorial 职业顾问风格与动态职业指挥舱。

用户现在明确要求“整个产品都变成沉浸式高动态风格”。这意味着改造范围从 Dashboard 扩展到所有主页面。设计参考 `ui-ux-pro-max` 对“immersive dark high motion desktop dashboard”的建议：高视觉差异、高动效、深色优先、密集 dashboard，同时必须规避慢渲染、低对比度和不可控动效。

当前约束：

- 不改变后端 API 和数据契约。
- 不做移动端专项适配。
- 不引入新依赖作为默认方案。
- 现有静态测试禁止旧式移动折叠规则和 `transform: scale`。
- Resume Studio 的 A4 简历预览必须保持白纸可读性。

## Goals / Non-Goals

**Goals:**

- 将所有主页面统一到沉浸式深色 Career War Room 产品外观。
- 在全产品范围引入可感知的动态交互：页面入场、面板 hover、状态扫光、进度脉冲、任务选中、AI 状态动效、信号栏或雷达式信息组件。
- 保持桌面 Web 工作台效率，信息密度不降级。
- 保持现有业务流程和状态语义，所有建议文案必须来自确定性前端状态或已有后端数据。
- 支持 `prefers-reduced-motion`，确保高动态体验可降级。
- 保留简历纸张、PDF 预览和导出相关内容的白色 A4 表达。

**Non-Goals:**

- 不重写为新路由架构。
- 不新增后端接口。
- 不引入 Three.js、GSAP 或其他动画依赖作为必要条件。
- 不做移动端适配。
- 不把 Resume A4 纸张、PDF 预览或导出内容改成深色主题。

## Decisions

### Decision 1: 全产品使用沉浸式深色 shell，而不是只改 Dashboard

选择：

- 将 `:root` token 改为深色优先：近黑背景、深墨蓝绿 surface、暖金/铜棕强调、低饱和状态色。
- Sidebar、workspace、panel、form、list、badge、notice、AI 状态、Settings 卡片等共享组件全部切换到沉浸式视觉。

理由：

- 用户明确要求“整个产品都变成沉浸式”。
- 当前前端大量复用 CSS class，调整共享 token 和组件样式可以覆盖多数页面，不需要大规模重写组件。

替代方案：

- 只让 Dashboard / Strategy 深色化，其他页面保留浅色。这更稳，但不满足用户这次的明确方向。

### Decision 2: 使用 CSS keyframes + React state，而不是引入动画库

选择：

- 页面入场、扫光、glow、进度脉冲、hover、选中态等使用 CSS transition/keyframes。
- 需要交互状态时使用当前 React state 模式。

理由：

- 项目当前无动画依赖，Vite 构建很轻。
- 这次动效以产品状态反馈为主，不需要复杂时间线或跨路由共享元素动画。
- 避免新增依赖造成生产构建、测试和性能风险。

替代方案：

- 使用 GSAP/Flip。`ui-ux-pro-max` 对复杂动效有 GSAP 建议，但当前项目没有路由过渡系统，也没有共享视觉元素迁移需求，收益不足以抵消依赖成本。

### Decision 3: Resume Studio 使用“深色工作台 + 白色纸张孤岛”

选择：

- Resume Studio 外壳、编辑器、AI 建议和版本记录跟随沉浸式深色主题。
- `.paper`、A4 预览、PDF 预览相关样式保持白色纸张和打印友好排版。

理由：

- 简历编辑的核心任务是检查真实 PDF/A4 输出，深色纸张会破坏用户判断。
- 白纸在深色工作台中会形成明确焦点，反而更有“专业工作室”感。

替代方案：

- 全部深色化。视觉一致但会伤害简历预览准确性。

### Decision 4: 动效表达状态，不做纯装饰背景主导

选择：

- 动效优先服务状态：AI 运行、任务选中、阶段推进、数据卡片、策略扫描、素材候选、投递管道。
- 背景可有暗色 glow、scanline、sweep，但不能压过文本。

理由：

- CareerPilot 是生产力工具，用户需要扫描、比较和重复操作。
- 纯装饰动效容易降低可读性和专业感。

替代方案：

- 大量动态背景和全局场景动画。沉浸感更强，但会干扰工作流。

### Decision 5: 继续以桌面 1440px 为主要验收视口

选择：

- 实现和截图验收优先覆盖 1280px、1440px 和宽屏桌面。
- 不新增移动端折叠规则。

理由：

- 用户已明确只要桌面 Web。
- 现有项目历史上有去除移动折叠规则和桌面横向滚动稳定性的要求。

替代方案：

- 同时做响应式移动体验。范围更大，且与用户当前要求冲突。

## Risks / Trade-offs

- 全产品深色化可能降低表单和长文本可读性 → 使用高对比文本 token、清晰边框、受控 glow，并用桌面截图检查。
- 高动态可能影响性能或造成眩晕 → 使用 CSS-only 轻量动画，提供 `prefers-reduced-motion` 降级。
- Resume Studio 可能因深色外壳影响纸张判断 → 保留 `.paper`、`.full-preview-paper .paper`、PDF 相关白色纸张样式。
- 全局 token 改动可能影响所有页面 → 加静态测试覆盖关键 class/token，并跑 Vite build 与桌面浏览器截图。
- “AI 建议”视觉可能被误解为实时 AI 输出 → 动态文案必须保留当前 AI 调用状态和已存在数据语义，不得新增假实时数据。

## Migration Plan

1. 新增静态测试，锁定沉浸式全产品 token、关键动态 class、Resume 白纸例外和 reduced-motion。
2. 重构 `styles.css` token 和共享组件样式，先覆盖全站视觉。
3. 扩展 `main.jsx` 中需要新动态结构的页面区域，优先复用现有数据和组件。
4. 检查 Resume Studio A4 预览和 PDF 预览没有被深色 token 污染。
5. 运行 `backend/.venv/bin/pytest tests/test_frontend_static.py -q`。
6. 运行 `cd frontend && npm run build`。
7. 生成 1440px 桌面截图，检查主页面首屏可读性和明显布局问题。

Rollback strategy:

- 如果沉浸式样式导致关键页面不可读，回退 `frontend/src/styles.css` 的全局 token 和共享组件改动。
- 如果某个页面的动态结构引入回归，保留全局主题，单独回退该页面的 JSX 动态结构。
