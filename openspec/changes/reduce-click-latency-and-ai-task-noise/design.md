## Context

当前桌面 Web 的交互延迟主要来自请求链路，而不是 AI worker 本身阻塞点击。前端 `loadAll()` 在初始化和许多点击操作后都会并发加载十几个资源，并包含 `/config/status`、`/config/health`、`/ai-tasks` 等运行时状态。后端日志显示普通操作后会出现多轮全量刷新，跨端口开发环境下还伴随大量 `OPTIONS` 预检。

AI 任务流还有额外噪声：`stream_ai_task_events()` 读取当前事件或快照后就返回，浏览器端 `EventSource` 连接结束后触发错误/重连，前端又调用 `refreshTask()`。任务运行时会形成 `/events` 与 `/ai-tasks/{id}` 的重复请求，进一步增加网络和 React state 更新压力。

## Goals / Non-Goals

**Goals:**

- 降低普通点击后的请求数量，让按钮、切页、筛选、删除、确认等操作尽快反馈。
- 保留初始化时的全量数据加载，但后续操作改为按领域局部刷新。
- 让 GET 请求成为简单请求，避免不必要 CORS 预检。
- 让 AI 任务 SSE 连接保持稳定，减少重连和轮询式 `refreshTask()`。
- 继续保留 AI 任务托盘、打字机效果、断网恢复、查看结果跳转到对应区域。
- 增加静态和服务测试，防止后续又把普通点击改回全量刷新。

**Non-Goals:**

- 不重构为 React Router 或引入新的前端状态管理库。
- 不改数据库 schema，不迁移已有业务数据。
- 不改变 AI worker 队列模型、并发限制或 AI provider 配置。
- 不做移动端专项优化。

## Decisions

### 1. 把 `loadAll()` 限定为启动和极少数跨域场景

保留 `loadAll()` 作为 bootstrap 方法，但新增领域刷新函数：

- `refreshJobsData()`: jobs、match reports、dashboard 的必要部分。
- `refreshResumeData()`: resumes、versions、suggestions、exports。
- `refreshApplicationsData()`: applications、dashboard。
- `refreshStrategyData()`: strategy reports、job priority scores、interview prep packs。
- `refreshEvidenceData()`: evidence items、candidates。
- `refreshTaskData()`: ai tasks 或单个 task。
- `refreshRuntimeStatus()`: config/status、config/health，仅启动和设置页使用。

普通 CRUD 操作只调用对应领域刷新，点击“查看结果”只刷新目标页面所需资源。

替代方案：引入全局 query cache。当前项目是单文件 React 结构，引入库会扩大改动面，不适合这次性能修复。

### 2. GET 请求不默认带 `Content-Type`

当前 `request()` 给所有请求加 `Content-Type: application/json`。GET 不需要 body，却会在跨端口开发中触发预检。改为：

- 有 body 或非 GET 写操作时才加 `Content-Type`。
- 保留自定义 headers 的能力。
- `streamRequest()` 继续对 POST 流式请求设置 JSON content type。

替代方案：只在 Vite 代理下绕过 CORS。生产和本地真实跨域仍会有问题，修 request 更根本。

### 3. 设置页运行时状态低频刷新，不混入普通页面刷新

`/config/status` 和 `/config/health` 可以保留 AI runtime 信息，但不应随每个业务动作刷新。前端只在以下时机加载：

- 应用启动。
- 用户进入 Settings。
- 用户执行清空缓存、清理历史记录等设置页动作。
- 可选低频轮询，间隔不低于 30 秒，并且仅设置页可见时启用。

替代方案：拆后端接口。可作为后续改进，但当前先通过前端调用策略降低噪声。

### 4. SSE 端点改成长连接语义

`stream_ai_task_events()` 应持续等待新事件，而不是无事件时立即返回。设计：

- 首次连接先发送 snapshot，便于前端立即显示当前状态。
- 使用 Redis stream/blocking read 或循环短等待读取新事件。
- 空闲期间发送 heartbeat/comment，保持连接活跃。
- 任务进入终态并发送终态事件后，允许连接结束。
- 设置最大空闲时长，避免永久占用异常连接。

替代方案：放弃 SSE 改成定时轮询。轮询简单，但用户要求流式输出和断网续传，SSE 更符合现有方向。

### 5. 前端 SSE 重连必须降噪

前端 `EventSource.onerror` 不应每次都立即 `refreshTask()`。改为：

- 只有离线、超过退避窗口、或缺失终态时才刷新单个 task。
- 使用指数或阶梯 backoff。
- 依赖 `Last-Event-ID`/`after` 恢复事件，不用靠频繁 GET 追进度。
- 终态任务关闭 SSE 后不再重连。

替代方案：保持当前快速重连。会继续制造请求风暴，不满足本 change 目标。

## Risks / Trade-offs

- [Risk] 局部刷新遗漏某些派生数据，页面短时间显示旧统计。→ 每个领域刷新包含与该领域相关的 dashboard/derived 数据，并用测试覆盖关键点击路径。
- [Risk] SSE 长连接占用 worker/API 连接资源。→ 设置 heartbeat、终态关闭、最大空闲时长，并避免无限连接。
- [Risk] 去掉 GET `Content-Type` 影响依赖该 header 的后端逻辑。→ 当前 FastAPI GET 不需要 JSON body；测试 request 生成逻辑。
- [Risk] 健康状态不再每次动作刷新，设置页外状态可能略滞后。→ 用户侧不再显示 worker 在线文案；设置页进入时刷新即可。
- [Risk] 局部刷新函数数量增加。→ 用清晰命名和静态测试约束常见 handler，避免又回退到 `loadAll()`。
