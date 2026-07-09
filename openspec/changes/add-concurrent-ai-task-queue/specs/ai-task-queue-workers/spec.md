## ADDED Requirements

### Requirement: Redis queue dispatches long-running AI tasks
The system SHALL use Redis-backed queue primitives to dispatch AI tasks to worker processes.

#### Scenario: Enqueue task after durable creation
- **WHEN** an AI task record is created in Postgres
- **THEN** the backend MUST enqueue the task id in Redis only after the Postgres transaction succeeds

#### Scenario: Worker claims task
- **WHEN** a worker claims a queued task from Redis
- **THEN** it MUST atomically mark or lock the task as running, update Postgres status to `running`, and emit a running event before calling the AI provider

### Requirement: AI worker concurrency is bounded
The system SHALL limit concurrent AI provider work so the application does not exceed provider or deployment capacity.

#### Scenario: Global concurrency limit
- **WHEN** more AI tasks are queued than the configured global worker concurrency
- **THEN** no more than `AI_WORKER_CONCURRENCY` tasks MUST call AI providers at the same time across active workers

#### Scenario: Provider concurrency limit
- **WHEN** tasks target the same provider/model family
- **THEN** the system MUST enforce provider/model concurrency limits such as `AI_PROVIDER_CONCURRENCY` before calling the provider

#### Scenario: Per-user concurrency limit
- **WHEN** a user or session already has the maximum number of running AI tasks
- **THEN** additional tasks MUST remain queued or be rejected with a clear non-secret limit message

### Requirement: Redis locks prevent duplicate provider calls
The system SHALL use Redis locks for duplicate active AI generation contexts.

#### Scenario: Duplicate active context
- **WHEN** two workers attempt to run the same task context
- **THEN** only one worker MUST call the external AI provider and the other MUST reuse the existing task, return in-progress state, or exit without producing duplicate artifacts

#### Scenario: Lock expiration
- **WHEN** a worker crashes while holding a task lock
- **THEN** the lock MUST expire after a bounded TTL and the task MUST become retryable or fail deterministically after retry limits

### Requirement: AI tasks observe timeout and retry policy
The system SHALL apply configured timeout and retry controls to queued AI tasks.

#### Scenario: Provider timeout
- **WHEN** an AI provider call exceeds `AI_TASK_TIMEOUT_SECONDS`
- **THEN** the worker MUST abort or stop waiting, record a failed attempt, and retry only if retry budget remains

#### Scenario: Retry exhausted
- **WHEN** all retry attempts fail
- **THEN** the worker MUST mark the task `failed`, persist sanitized error metadata, and emit a terminal failed event

### Requirement: Queue health is observable
The system SHALL report queue and worker state through runtime status APIs without leaking secrets.

#### Scenario: Runtime status includes queue metrics
- **WHEN** `/api/config/status` or AI runtime status is requested
- **THEN** the response MUST include configured worker concurrency, queue depth, running task count, failed recent task count, Redis queue state, and whether a worker heartbeat is active

#### Scenario: Worker unavailable
- **WHEN** Redis is configured but no worker heartbeat is recent
- **THEN** readiness MUST report the AI task worker as degraded while keeping the API service healthy enough to show diagnostics
