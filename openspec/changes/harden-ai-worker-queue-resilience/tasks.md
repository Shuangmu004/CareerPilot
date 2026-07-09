## 1. Failure Reproduction And Tests

- [x] 1.1 Add a worker unit test where `queue_depth()` raises a Redis/runtime timeout and `run_once()` returns without throwing.
- [x] 1.2 Add a worker unit test where `claim_task()` raises a Redis/runtime timeout and the worker records `last_error` without starting a task.
- [x] 1.3 Add a worker loop test proving one unexpected poll-cycle exception does not exit `run_forever()`.
- [x] 1.4 Add service/runtime status tests for recent, stale, and missing worker heartbeat.
- [x] 1.5 Add frontend static tests proving queued offline tasks display `等待 AI worker` and queued tasks do not default to `AI 正在思考`.

## 2. Worker Queue Resilience

- [x] 2.1 Add safe queue helper methods in `AiTaskWorker` for `queue_depth()` and `claim_task()`.
- [x] 2.2 Update `run_once()` to use safe helpers and skip the poll cycle when Redis queue access fails.
- [x] 2.3 Update `run_forever()` to catch unexpected per-cycle exceptions, record sanitized errors, and continue polling.
- [x] 2.4 Ensure task-level exceptions remain terminal task failures while queue-level exceptions remain worker/runtime diagnostics.
- [x] 2.5 Review ack/requeue/release paths so cleanup failures are recorded without masking the task terminal state.

## 3. Runtime Status And Frontend Display

- [x] 3.1 Add backend worker heartbeat freshness calculation to `ai_runtime_status()`.
- [x] 3.2 Include `worker.online`, `worker.heartbeat_age_seconds`, and stale heartbeat diagnostics in runtime status responses.
- [x] 3.3 Update frontend task tray to pass `worker.online` instead of `Boolean(worker.heartbeat_at)`.
- [x] 3.4 Update task stage formatting so queued offline tasks show `等待 AI worker`, queued online tasks show `排队中`, and running tasks show `AI 正在处理` or a real stage.
- [x] 3.5 Remove remaining misleading queued-task default text that implies provider execution.

## 4. Recovery Verification

- [x] 4.1 Restart the AI worker with the existing production command.
- [x] 4.2 Verify `/api/ai/runtime-status` reports `worker.online=true` after restart.
- [x] 4.3 Check whether task `2e01c03c0a8b49428fc389a4481f2d23` moves from `queued` to `running` or a terminal state.
- [x] 4.4 If the task remains queued after worker recovery, cancel or retry it through existing APIs and verify the replacement task can run.
- [x] 4.5 Confirm the task tray reflects the correct state during worker offline, queued, running, and completed states.

## 5. Verification

- [x] 5.1 Run `backend/.venv/bin/pytest tests/test_ai_tasks.py tests/test_services.py tests/test_frontend_static.py -q`.
- [x] 5.2 Run `cd frontend && npm run build`.
- [x] 5.3 Re-check `/api/ai-tasks` and `/api/ai/runtime-status` after worker restart and record the outcome.
