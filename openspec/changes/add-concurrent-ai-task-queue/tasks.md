## 1. Test Baseline And Contracts

- [x] 1.1 Add failing schema/store tests for `AiTask`, task statuses, and Postgres relational task table round-trip.
- [x] 1.2 Add failing API tests for creating, listing, detailing, cancelling, retrying, and reading results for AI tasks.
- [x] 1.3 Add failing Redis queue/stream/lock/rate-limit tests with a fake adapter and optional `TEST_REDIS_URL` integration path.
- [x] 1.4 Add failing worker tests for task claim, bounded concurrency, timeout, retry exhaustion, cancellation, and sanitized errors.
- [x] 1.5 Add failing SSE tests for ordered events, `Last-Event-ID` replay, stream expiration fallback, and terminal events.
- [x] 1.6 Add failing frontend static tests for task tray, persisted task ids, multiple active task cards, and no single `aiRun` overwrite for migrated workflows.

## 2. Task Data Model And Store

- [x] 2.1 Add `AiTaskStatus`, `AiTaskType`, `AiTaskEvent`, `AiTask`, and task request/response schemas.
- [x] 2.2 Add `careerpilot_ai_tasks` and, if needed, `careerpilot_ai_task_events` to `PostgresRelationalStore` DDL.
- [x] 2.3 Add indexes for task status, task type, idempotency key, requester/session id, provider, model, created_at, started_at, finished_at, and heartbeat_at.
- [x] 2.4 Extend store contract tests to validate task model load/save/upsert/delete behavior.
- [x] 2.5 Update init/import scripts and documentation so task tables initialize idempotently without importing transient task data from old JSON files.

## 3. Task Service APIs

- [x] 3.1 Implement task creation service that validates workflow input, writes Postgres task record, computes idempotency key, and enqueues only after durable creation succeeds.
- [x] 3.2 Implement `POST /api/ai-tasks` for generic task submission and typed wrappers if needed for existing workflows.
- [x] 3.3 Implement `GET /api/ai-tasks`, `GET /api/ai-tasks/{task_id}`, and `GET /api/ai-tasks/{task_id}/result`.
- [x] 3.4 Implement cancel and retry endpoints with clear status transitions and sanitized failure responses.
- [x] 3.5 Implement duplicate active context detection so repeated submissions return existing `task_id` with `deduped=true`.
- [x] 3.6 Update `/api/config/status`, `/api/config/health`, and `/api/ai/runtime-status` to include task queue and worker diagnostics.

## 4. Redis Queue, Streams, Locks, And Limits

- [x] 4.1 Extend Redis runtime adapter with queue push/claim/ack/requeue operations.
- [x] 4.2 Extend Redis runtime adapter with stream append/read-after-id/trim/expire operations for task events.
- [x] 4.3 Add Redis lock helpers for task context dedupe and worker claim safety.
- [x] 4.4 Add rate-limit and concurrency counters for global, provider/model, and requester/session constraints.
- [x] 4.5 Add optional Lua scripts only for atomic Redis operations such as claim/lock/rate-limit; do not call external APIs or Postgres from Lua.
- [x] 4.6 Ensure local development has an in-memory task runtime fallback only outside production.

## 5. Worker Execution Runtime

- [x] 5.1 Add worker entrypoint script for polling/claiming queued tasks from Redis.
- [x] 5.2 Implement bounded concurrency using `ThreadPoolExecutor` for current synchronous provider code or async semaphores if provider calls are converted to async.
- [x] 5.3 Implement task heartbeat, running status updates, progress events, and cancellation checks.
- [x] 5.4 Implement timeout and retry handling with deterministic final failure after retry budget is exhausted.
- [x] 5.5 Ensure final commit validates AI output, writes business artifact, writes `AiCallRecord`, updates task terminal status, and emits terminal event.
- [x] 5.6 Ensure cancellation before final commit prevents successful business artifact persistence.
- [x] 5.7 Add worker health/heartbeat status and queue metrics.

## 6. Migrate AI Workflows To Tasks

- [x] 6.1 Migrate JD analysis to task execution first as the pilot workflow.
- [x] 6.2 Migrate match report generation to task execution with dedupe by job/resume/model/schema/input versions.
- [x] 6.3 Migrate resume suggestions to task execution with version and target job context.
- [x] 6.4 Migrate career strategy report generation to task execution while preserving SSE token/progress output.
- [x] 6.5 Migrate job priority score generation to task execution.
- [x] 6.6 Migrate interview prep pack generation to task execution while preserving stream display.
- [x] 6.7 Migrate evidence candidate extraction to task execution.
- [x] 6.8 Keep legacy synchronous endpoints available during migration and label non-migrated workflows as non-durable.

## 7. SSE Resume And Event Delivery

- [x] 7.1 Implement `GET /api/ai-tasks/{task_id}/events` SSE endpoint.
- [x] 7.2 Emit ordered event ids for queued, running, stage, progress, token delta, succeeded, failed, cancelled, and retry events.
- [x] 7.3 Support `Last-Event-ID` replay from Redis Stream.
- [x] 7.4 Fall back to Postgres task snapshot when stream events have expired.
- [x] 7.5 Ensure SSE disconnect does not cancel task execution.
- [x] 7.6 Add tests for reconnect after simulated network loss and browser refresh.

## 8. Frontend Task Tray And Recovery

- [x] 8.1 Add a global task tray component showing multiple active tasks with status, stage, progress, related entity summary, and actions.
- [x] 8.2 Persist active task ids in localStorage or IndexedDB and reconcile them with backend active-task API on startup.
- [x] 8.3 Subscribe to per-task SSE streams and resume using the last seen event id.
- [x] 8.4 Show reconnecting state when offline and avoid marking tasks failed solely because SSE disconnects.
- [x] 8.5 Update migrated AI buttons to submit tasks and attach page-local status to task tray entries instead of overwriting a single `aiRun`.
- [x] 8.6 Refresh relevant page data or show a refresh action when a task completes on another page.
- [x] 8.7 Add cancel, retry, and view-result actions in the task tray.

## 9. Documentation And Operations

- [x] 9.1 Document worker startup command and production process layout in README.
- [x] 9.2 Document environment variables for `AI_WORKER_CONCURRENCY`, `AI_PROVIDER_CONCURRENCY`, `AI_USER_CONCURRENCY`, `AI_QUEUE_MAX_PENDING`, `AI_TASK_TIMEOUT_SECONDS`, `AI_TASK_RETRY_COUNT`, and event TTL.
- [x] 9.3 Document Redis queue/stream/lock responsibilities and why Postgres remains the source of truth.
- [x] 9.4 Document troubleshooting for queued tasks, missing worker heartbeat, provider rate limit, and SSE reconnect behavior.

## 10. Verification

- [x] 10.1 Run task-specific backend tests for schemas, APIs, store, Redis runtime, worker, and SSE.
- [x] 10.2 Run full backend tests with JSON local fallback enabled.
- [x] 10.3 If `TEST_DATABASE_URL` is configured, run Postgres task table integration tests.
- [x] 10.4 If `TEST_REDIS_URL` is configured, run Redis queue/stream/lock/rate-limit integration tests.
- [x] 10.5 Run frontend static tests and `cd frontend && npm run build`.
- [x] 10.6 Manually verify two or more AI tasks can run concurrently, survive page refresh, and recover after network interruption.
