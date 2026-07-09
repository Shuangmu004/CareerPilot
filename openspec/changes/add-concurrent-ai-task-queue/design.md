## Context

CareerPilot 现在已经具备 Postgres relational store、Redis runtime、真实 AI provider、AI call records、部分 SSE 流式输出和前端运行态显示。但长耗时 AI 工作流仍主要由 HTTP 请求直接触发：前端点击按钮后等待后端同步调用 AI，部分策略/面试任务通过 SSE generator 输出过程。这带来几个问题：

- 前端只有单一 `operationBusy` / `aiRun` 状态，多个任务同时启动时显示会互相覆盖。
- 普通同步请求和 SSE 连接都把任务观察与任务执行耦合在一起；浏览器断网、刷新、切页后很难判断后端任务是否继续跑。
- 后端没有统一的 task record，无法查询 queued/running/failed/succeeded，也无法安全恢复、取消、去重或重试。
- Redis 已经可用，但目前还没有作为 AI queue、stream、lock、rate limit 的统一运行时基础设施使用。

这个变更把 AI 长任务升级为“提交即返回 task_id、后台 worker 执行、SSE 可续接观察”的架构。

## Goals / Non-Goals

**Goals:**

- AI 长任务不再绑定浏览器连接或普通 HTTP 请求生命周期。
- 前端可以同时展示多个运行中任务，且刷新、断网、切页后能恢复。
- 后端真正并发执行任务，但并发量受控，避免打爆 AI provider。
- Postgres 保存任务主记录、最终结果和 AI call records；Redis 保存 queue、locks、rate limits、短期 events/token buffers。
- SSE 支持 `Last-Event-ID` 或 cursor 续接，断线后可以补发事件或回落到 Postgres snapshot。
- 现有 AI 工作流可分阶段迁移，避免一次性改坏所有入口。

**Non-Goals:**

- 不引入多用户权限系统；用户/会话并发可先用 session/client id 或匿名 client id。
- 不把 Redis 变成业务事实来源。
- 不要求第一版支持分布式无限 worker；先支持单机或少量 worker 的受控并发。
- 不把所有短 CRUD 操作改为任务系统；岗位/简历保存仍同步执行。
- 不用 Redis Lua 调外部 API 或写 Postgres。

## Decisions

### Decision 1: 提交同步，执行异步

选择：

- `POST /api/ai-tasks` 同步完成参数校验、Postgres task 创建、Redis enqueue，然后立即返回 `task_id`。
- Worker 异步取任务并执行 AI provider 调用。
- 前端通过 task list/detail/SSE 观察任务，而不是等待提交请求完成 AI 生成。

理由：

- 写一条 Postgres task 记录通常是毫秒级，相比 AI 调用的秒级/分钟级开销可以忽略。
- 先持久化 task 能保证刷新、断网、worker 崩溃后仍能恢复。
- 同步提交接口给前端一个明确的 task handle，避免“任务是否还在跑”的不确定性。

替代方案：

- 继续同步 HTTP 调 AI。实现少，但断线不可恢复，并发显示混乱。
- 前端只做多个 loading 状态。只能改善显示，不能保证后端任务可靠执行。

### Decision 2: Postgres 是事实来源，Redis 是运行时层

选择：

- Postgres 保存 `ai_tasks`、最终业务结果、`AiCallRecord` 和必要任务结果索引。
- Redis 保存 queue、stream events、locks、rate limits、短期 token delta cache。
- 任务创建必须先写 Postgres，再入 Redis queue。
- 任务完成必须先验证输出，再写业务表和任务终态。

理由：

- Redis 很适合快路径、短期缓冲和并发协调，但不适合作为最终业务事实。
- 如果 Redis stream TTL 到期，Postgres 仍能回答任务最终状态。
- 如果 worker 在 Redis 队列中途失败，Postgres task 记录可用于重试和审计。

替代方案：

- 先写 Redis，之后批量写 Postgres。响应快，但任务可能丢失，断网恢复和审计不可靠。
- 所有事件都持久化 Postgres。更可靠，但 token 流和高频进度会给数据库带来不必要写压力。

### Decision 3: Redis Lua 只做原子队列/锁/限流，不调 API 或写库

选择：

- Lua 脚本可用于原子 claim task、设置锁、检查限流、移动队列状态。
- Lua 不调用 AI provider，不调用 HTTP API，不写 Postgres。

理由：

- Redis Lua 运行在 Redis 内部，适合短小原子操作，不适合长任务或外部 I/O。
- 外部 API 和数据库写入应由 Worker 进程控制，便于超时、重试、错误处理和观测。

### Decision 4: Worker 使用受控并发池

选择：

- 第一版可以用独立 Python worker 进程。
- 如果 provider 调用保持同步 urllib 风格，可用 `ThreadPoolExecutor(max_workers=AI_WORKER_CONCURRENCY)`。
- 如果 provider 后续改为 async HTTP client，则优先用 `asyncio.Semaphore` + `httpx.AsyncClient`。
- 默认初始并发建议：
  - `AI_WORKER_CONCURRENCY=3`
  - `AI_PROVIDER_CONCURRENCY=2`
  - `AI_USER_CONCURRENCY=2`
  - `AI_QUEUE_MAX_PENDING=100`
  - `AI_TASK_TIMEOUT_SECONDS=120`
  - `AI_TASK_RETRY_COUNT=1`

理由：

- AI 调用是 I/O 型，适合 async 或小线程池。
- provider 常有 QPS/RPM/TPM 限制，无限并发会触发限流、超时和成本失控。
- 并发限制应在 worker 层，而不是 FastAPI 请求线程层。

替代方案：

- 在 FastAPI BackgroundTasks 里跑。实现快，但进程重启不可恢复，生命周期仍不够明确。
- 立刻引入 Celery/RQ/Arq。成熟但依赖和运维复杂度更高；可作为后续替换 worker 内核的路径。

### Decision 5: SSE 是观察通道，不是任务执行载体

选择：

- 任务执行独立于 SSE 连接。
- SSE 读取 Redis Stream 的事件并继续订阅 live events。
- 每个 event 带单调 event id；断线重连用 `Last-Event-ID` 续接。
- Redis Stream 过期后，后端返回 Postgres snapshot，并继续 live events。

理由：

- 浏览器断开不应取消后端任务。
- SSE 原生支持自动重连和 `Last-Event-ID`，比 WebSocket 更适合单向任务进度/token 输出。
- 多任务可使用每 task 独立 stream，也可增加全局 user/session stream 给任务托盘使用。

替代方案：

- WebSocket。双向能力更强，但当前需求主要是后端推送进度，复杂度更高。
- 纯轮询。简单可靠，但 token 流式体验差，延迟和请求量更高。

### Decision 6: 前端增加全局任务托盘

选择：

- 新增全局 task tray，显示所有 active tasks。
- 页面局部按钮只提交任务并展示与当前实体相关的 task summary。
- 前端把 active task ids 存入 localStorage/IndexedDB，同时启动时调用 active-task API 作为事实校准。

理由：

- 多页面、多任务同时运行时，单一页面状态不足以表达整体系统状态。
- 刷新后可以恢复任务，不会重复提交。
- 用户能看到任务是否排队、运行、完成、失败或需要重试。

## Risks / Trade-offs

- [Risk] Worker 没启动时任务一直 queued。→ Mitigation: runtime status 暴露 worker heartbeat，任务托盘显示“等待 worker”，Settings 标记 degraded。
- [Risk] Redis 事件丢失或过期。→ Mitigation: Postgres 保存 task snapshot 和结果；SSE 过期时回落 snapshot。
- [Risk] 并发过高导致 AI provider 限流。→ Mitigation: 全局/provider/user 三层并发限制，retry backoff 和 rate limit 事件。
- [Risk] 并发过低导致用户觉得慢。→ Mitigation: 默认 3 并发起步，通过环境变量调优，任务托盘显示排队位置。
- [Risk] 同步接口迁移造成前端行为不一致。→ Mitigation: 分阶段迁移，每个工作流有明确 task endpoint 和兼容策略。
- [Risk] 任务结果重复写入业务表。→ Mitigation: idempotency key、Redis lock、Postgres result uniqueness 和 final commit 前重新检查 task 状态。
- [Risk] 用户取消 running task 时 provider 可能已经完成。→ Mitigation: cancellation 是 best-effort；最终提交前检查 cancellation 状态，避免取消后写入成功结果。

## Migration Plan

1. 新增 `AiTask` Pydantic model、Postgres relational table、store contract 和 migration/init DDL。
2. 新增 task service：create/list/detail/cancel/retry/result APIs。
3. 新增 Redis queue/stream/lock/rate-limit helpers，扩展 runtime health/status。
4. 新增 worker entrypoint：claim queued tasks、执行 provider、写 progress events、写 final result。
5. 先迁移一个低风险 workflow，例如 JD 分析，验证 task lifecycle、SSE、断线恢复。
6. 迁移匹配报告、简历建议、策略报告、岗位优先级、面试准备包、素材抽取。
7. 前端增加 task tray，保留页面局部状态，但 task tray 作为运行中任务事实展示。
8. 更新 README，增加 worker 启动命令、环境变量和生产排障说明。

Rollback:

- 保留旧同步 AI endpoints 至少一个版本；如果 task queue 出现问题，可以临时让前端回退同步 endpoint。
- 如果 Redis 不可用，生产 readiness 标记 degraded；不应伪装为可恢复任务。
- 如果 worker 失败，已创建的 Postgres tasks 可标记 failed 或在修复后重试。

## Open Questions

- 第一版是否需要用户账号维度，还是用匿名 client/session id 做 per-user concurrency？
- 是否要求 token delta 全量归档到 Postgres，还是只保存 Redis Stream 短期事件和最终输出 summary？
- 任务托盘是否只显示当前浏览器创建的任务，还是显示所有 active backend tasks？
- 旧同步 endpoints 的兼容期保留多久？
