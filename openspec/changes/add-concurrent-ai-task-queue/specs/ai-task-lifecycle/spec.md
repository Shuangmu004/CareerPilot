## ADDED Requirements

### Requirement: AI tasks are durable backend resources
The system SHALL create a durable task record before executing any long-running AI workflow.

#### Scenario: Create AI task
- **WHEN** the frontend submits a long-running AI workflow request
- **THEN** the backend MUST create an `ai_tasks` record in Postgres with status `queued`, task type, input context, requester/session context when available, idempotency key, timestamps, and sanitized metadata
- **THEN** the backend MUST return `task_id` without waiting for the AI provider to complete

#### Scenario: Task survives frontend disconnect
- **WHEN** the browser closes, refreshes, navigates away, or loses network after receiving `task_id`
- **THEN** the backend task MUST remain queued or running until it succeeds, fails, is cancelled, or times out

### Requirement: AI task statuses are queryable
The system SHALL expose task status APIs that let the frontend recover task state after refresh or reconnection.

#### Scenario: List active tasks
- **WHEN** the frontend requests active tasks
- **THEN** the backend MUST return queued and running tasks with id, type, status, stage, progress, created time, started time, last heartbeat, summary, and related entity identifiers

#### Scenario: Get task detail
- **WHEN** the frontend requests a task by id
- **THEN** the backend MUST return current status, progress, sanitized error if failed, result identifiers if completed, and whether the task can be cancelled or retried

### Requirement: AI task results are persisted in business tables
The system SHALL persist completed AI outputs through the existing business models instead of returning ephemeral results only through the task channel.

#### Scenario: Task succeeds
- **WHEN** an AI task completes successfully
- **THEN** the backend MUST write the validated business artifact to the appropriate Postgres table and update `ai_tasks` with status `succeeded`, `result_type`, `result_id`, finished timestamp, duration, provider, model, and output summary

#### Scenario: Task fails validation
- **WHEN** an AI provider returns invalid or unsafe output
- **THEN** the backend MUST mark the task `failed`, record a sanitized error and `AiCallRecord`, and MUST NOT persist fallback business artifacts in production

### Requirement: Task submission is idempotent for duplicate contexts
The system SHALL avoid creating duplicate AI work for the same active task context.

#### Scenario: Duplicate task is submitted
- **WHEN** the frontend submits the same task type with the same normalized input context, provider, model, and schema version while an equivalent task is queued or running
- **THEN** the backend MUST return the existing active `task_id` with `deduped=true` instead of enqueueing duplicate provider work

#### Scenario: Completed task is resubmitted after inputs changed
- **WHEN** the frontend submits a task after relevant job, resume, version, application, or evidence input timestamps changed
- **THEN** the backend MUST create a new task and MUST NOT reuse stale completed results as current output

### Requirement: Users can cancel queued or running AI tasks
The system SHALL provide cancellation semantics for task records even when provider cancellation is best-effort.

#### Scenario: Cancel queued task
- **WHEN** the frontend cancels a queued task
- **THEN** the backend MUST mark the task `cancelled` and prevent worker execution

#### Scenario: Cancel running task
- **WHEN** the frontend cancels a running task
- **THEN** the backend MUST mark cancellation requested, stop streaming further events, and prevent successful business artifact persistence if the worker observes cancellation before final commit
