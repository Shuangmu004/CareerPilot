## Why

匹配报告任务出现长期停留在 `queued`，前端显示“AI 正在思考”，但后端证据显示任务从未开始：worker 心跳早于任务创建时间，且 Redis `queue_depth()` 超时会让 worker 主循环退出。需要把 worker 队列访问、运行状态诊断和前端任务文案一起收紧，避免用户把“worker 已离线”误解成“AI 正在生成”。

## What Changes

- worker 访问 Redis 队列时必须对 `queue_depth()`、`claim_task()` 等运行时异常做容错，短暂 Redis timeout 不得杀死 worker 进程。
- worker 主循环必须捕获单轮异常，记录可诊断错误并继续下一轮轮询。
- AI runtime status 必须根据 worker 心跳时间返回明确在线状态，而不是只返回历史心跳字符串。
- 前端任务托盘必须使用 worker 在线状态区分 `等待 AI worker`、`排队中`、`AI 正在处理`，禁止 queued 任务在 worker 离线时继续显示“AI 正在思考”。
- 增加测试覆盖 Redis 队列异常、worker loop 不退出、worker 心跳过期、前端状态文案。

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `ai-task-queue-workers`: 强化 Redis queue/worker 容错、worker 在线状态、queued 任务诊断语义。

## Impact

- Affected backend files:
  - `backend/app/task_worker.py`
  - `backend/app/services.py`
  - `backend/app/redis_runtime.py` if health helpers need minor support
- Affected frontend files:
  - `frontend/src/main.jsx`
- Affected tests:
  - `tests/test_ai_tasks.py`
  - `tests/test_services.py`
  - `tests/test_frontend_static.py`
- Runtime impact:
  - No new external dependency.
  - Existing worker startup command remains unchanged.
  - Existing queued tasks should resume once a healthy worker is restarted and Redis queue entries are available.
