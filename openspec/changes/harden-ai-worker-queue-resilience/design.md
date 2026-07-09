## Context

AI 任务系统已经具备 Postgres task record、Redis queue、worker、SSE 事件和前端任务托盘。当前故障显示：匹配报告任务创建后一直保持 `queued`，`started_at` 和 `heartbeat_at` 为空；worker 最后心跳早于任务创建时间；历史崩溃栈显示 Redis `queue_depth()` timeout 未被捕获，导致 worker 进程退出。

这说明问题不是 AI provider 生成慢，而是任务执行器已经不可用，前端仍把 queued 任务呈现为“AI 正在思考”。修复需要同时覆盖 worker 进程韧性、runtime status 诊断和前端文案。

## Goals / Non-Goals

**Goals:**

- Redis 短暂 timeout 或队列读取异常不得终止 worker 主循环。
- worker 在线状态必须基于心跳新鲜度判断，不能把历史心跳当作在线。
- queued 任务在 worker 离线时必须显示为“等待 AI worker”，避免误导用户。
- runtime status 必须暴露足够信息用于判断：worker 是否在线、最后心跳时间、最后运行时错误、active task 数。
- 对当前卡住的 queued 任务提供明确恢复路径：重启 worker 后继续消费，必要时重试任务。

**Non-Goals:**

- 不重新设计 AI task 架构。
- 不引入 Celery/RQ 等新队列框架。
- 不改变 worker 启动命令或生产部署拓扑。
- 不把 Redis 替换为 Postgres queue。
- 不在本变更中解决所有 provider 输出结构问题；已知 rewrite plan 数组兼容属于独立修复。

## Decisions

### Decision 1: 在 worker 层包裹 Redis 队列操作

`AiTaskWorker.run_once()` 不直接调用 `queue_depth()` 和 `claim_task()`，而是通过小的 wrapper 方法：

- `_queue_depth()` 捕获异常，写入 `task_runtime.last_error`，返回 `0`。
- `_claim_task()` 捕获异常，写入 `task_runtime.last_error`，返回 `None`。
- `_ack_task()`、`_requeue_task()`、`release_concurrency_slot()` 如发生异常，也不能掩盖任务执行结果；但需要记录错误。

理由：

- Redis 是运行时协调层，短暂 timeout 应该降级为本轮没有拿到任务，而不是杀死 worker。
- 这保持现有 Redis runtime API 不变，修改范围最小。

替代方案：

- 在 `RedisRuntime` 内部吞掉所有异常。这样会影响 API health、缓存、SSE 等调用方，诊断反而不清晰。
- 把 queue 操作迁到 Postgres。改动大且偏离当前架构。

### Decision 2: worker 主循环必须兜底捕获单轮异常

`run_forever()` 每轮调用 `run_once()` 时捕获未预期异常：

- 记录 `task_runtime.last_error`。
- sleep 一个短间隔后继续下一轮。
- 不让单个 runtime 异常或任务异常退出进程。

理由：

- 已知 `_run_task_id()` 内部会处理任务级异常，但 Redis runtime、线程池边界、future result 仍可能抛出非任务级异常。
- 生产 worker 应该除非收到进程信号或配置错误，否则尽量保持活着。

替代方案：

- 依赖外部进程管理器自动重启。仍会产生用户可见的 queued 卡住窗口，且本地开发没有完整进程守护。

### Decision 3: 后端计算 worker online，而不是前端猜

`ai_runtime_status()` 增加 worker 在线判断：

- `worker.heartbeat_at` 保留原始时间。
- `worker.online` 表示心跳未过期。
- `worker.heartbeat_age_seconds` 可用于诊断。
- 心跳阈值使用已有 task runtime TTL 或固定保守阈值，例如 30-90 秒。

理由：

- 前端只拿到字符串很容易把旧心跳误判为在线。
- 在线判断靠后端统一处理时区和过期逻辑，前端只消费布尔值。

替代方案：

- 前端自行解析时间。会重复逻辑，也容易受本机时间和格式影响。

### Decision 4: 前端状态文案按任务真实阶段降级

任务托盘状态优先级：

1. terminal status：显示成功、失败、已取消等终态。
2. task stage：显示明确阶段。
3. `queued && !worker.online`：显示“等待 AI worker”。
4. `queued && worker.online`：显示“排队中”。
5. `running`：显示“AI 正在处理”。

queued 任务不应默认显示“AI 正在思考”。“AI 正在思考”只适用于已被 worker 接收后的 running/stage 文案。

理由：

- 用户看到“AI 正在思考”会认为 provider 正在执行；实际 queued 且 worker 离线时这是错误状态。

替代方案：

- 保持现有文案，只在 runtime status 页面提示 worker 离线。用户主要看任务托盘，提示不够直接。

## Risks / Trade-offs

- [Risk] Redis 持续不可用时 worker 会一直循环报错。→ Mitigation: 记录 `last_error`，使用 poll sleep/backoff，runtime status 显示 degraded。
- [Risk] 心跳阈值过短导致 worker 忙于长任务时被误判离线。→ Mitigation: worker 在主循环和任务运行期间更新心跳，阈值不低于 30 秒。
- [Risk] 只修 worker 不处理已经丢失的 Redis queue entry。→ Mitigation: apply 时增加诊断；如果任务仍 queued 但队列无条目，通过 retry/cancel 生成新任务。
- [Risk] 捕获过宽异常可能隐藏编程错误。→ Mitigation: 只在主循环和 Redis boundary 兜底，并把错误写入 runtime status/tests。

## Migration Plan

1. 增加 worker Redis failure 测试，先复现 `queue_depth()` 或 `claim_task()` 抛错时 `run_once()` 不应抛出。
2. 实现 worker wrapper 和 `run_forever()` 兜底。
3. 增加 runtime status worker online 测试。
4. 更新前端 task tray 使用 `worker.online`。
5. 重启 worker，观察当前 queued 任务是否进入 running/succeeded。
6. 如果当前任务仍无法消费，取消旧任务并通过 retry 创建新任务。

Rollback:

- 如果前端 online 字段兼容有问题，可临时回退为旧的 heartbeat 字符串判断；worker 容错保留。
- 如果 wrapper 引入误判，可恢复为直接 Redis 调用，但需要外部进程守护立即重启 worker。

## Open Questions

- worker 心跳过期阈值最终取 `ttl_seconds`、固定 60 秒，还是单独新增环境变量？
- 是否需要在 API 启动时自动把长时间 queued 且 Redis 队列缺失的任务标记为 stale？
