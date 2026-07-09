## Why

当前 AI 工作流仍以同步 HTTP 请求和页面内单一运行状态为主，用户同时启动多个 JD 分析、匹配报告、简历建议或策略任务时，前端显示会互相覆盖，SSE 连接断开时也无法可靠判断后端任务是否仍在执行。随着 Postgres、Redis 和真实 AI provider 已接入，需要把长耗时 AI 工作流升级为可并发、可恢复、可观测的后台任务系统。

## What Changes

- 新增 AI task 生命周期：提交任务时先创建持久化任务记录，立刻返回 `task_id`，任务执行与 HTTP 请求生命周期解耦。
- 新增 Redis 队列和 Worker 执行器：AI 长任务进入 Redis queue，由受控并发 worker 执行，支持全局、provider/model、用户/会话级并发限制。
- 新增任务状态 API：前端可以查询 queued/running/succeeded/failed/cancelled/stale 等状态，刷新页面后仍能恢复运行中任务。
- 新增 SSE 事件流续接：任务进度、阶段、token delta 和完成/失败事件通过 SSE 输出；断网重连后使用 `Last-Event-ID` 或 cursor 继续接收。
- 新增前端任务托盘：多个任务同时显示，局部页面状态不再互相覆盖，用户切换页面或刷新后仍能看到任务。
- 将现有 AI 工作流逐步迁移到任务系统：JD 分析、匹配报告、简历建议、策略报告、岗位优先级、面试准备包、素材抽取。
- Redis 只承担队列、锁、限流、事件缓冲和短期缓存；Postgres 仍是任务和最终业务结果的事实来源。

## Capabilities

### New Capabilities

- `ai-task-lifecycle`: 定义 AI 任务创建、状态查询、结果读取、失败/取消/恢复语义，以及 Postgres 持久化要求。
- `ai-task-queue-workers`: 定义 Redis queue、worker 并发、去重锁、rate limit、重试、超时和 provider 并发控制。
- `ai-task-sse-resume`: 定义任务事件流、SSE token/progress 输出、断线续接、前端任务托盘和多任务显示要求。

### Modified Capabilities

- None.

## Impact

- Affected backend files:
  - `backend/app/schemas.py`
  - `backend/app/services.py`
  - `backend/app/main.py`
  - `backend/app/postgres_relational_store.py`
  - `backend/app/redis_runtime.py`
  - `backend/app/ai_engine.py`
  - new worker/task modules such as `backend/app/ai_tasks.py`, `backend/app/task_worker.py`, or scripts under `backend/scripts/`
- Affected frontend files:
  - `frontend/src/main.jsx`
  - `frontend/src/styles.css`
- Affected tests:
  - `tests/test_api_contract.py`
  - `tests/test_services.py`
  - `tests/test_store_contract.py`
  - `tests/test_frontend_static.py`
  - new task queue/SSE tests as needed
- Runtime/deployment impact:
  - Requires a worker process alongside FastAPI for production AI execution.
  - Uses Redis for queue, stream, locks, rate limits, and short-term event buffers.
  - Adds environment variables for worker concurrency, provider concurrency, task timeout, retry count, event TTL, queue limits, and optional Redis-required behavior.
  - API contracts for AI generation endpoints may gain async task variants; existing sync endpoints can be retained temporarily for compatibility during migration.
