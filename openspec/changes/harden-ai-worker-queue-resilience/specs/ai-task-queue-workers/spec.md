## ADDED Requirements

### Requirement: Worker survives Redis queue runtime failures
The system SHALL keep the AI worker process alive when Redis queue runtime operations fail transiently.

#### Scenario: Queue depth lookup fails
- **WHEN** a worker polls Redis for queue depth and Redis returns a timeout or runtime error
- **THEN** the worker MUST record the sanitized runtime error, skip processing for that poll cycle, and continue running

#### Scenario: Task claim fails
- **WHEN** a worker attempts to claim the next queued task and Redis returns a timeout or runtime error
- **THEN** the worker MUST record the sanitized runtime error, avoid starting an unknown task, and continue running

#### Scenario: Worker loop catches unexpected poll failure
- **WHEN** a worker poll cycle raises an unexpected exception outside an individual task execution
- **THEN** the worker MUST record the sanitized runtime error, wait before the next poll, and not exit the main loop

### Requirement: Runtime status reports fresh worker availability
The system SHALL expose worker availability based on heartbeat freshness rather than heartbeat existence alone.

#### Scenario: Worker heartbeat is recent
- **WHEN** `/api/ai/runtime-status` is requested and the latest worker heartbeat is within the configured freshness window
- **THEN** the response MUST include `worker.online=true`, the `worker_id`, the latest heartbeat timestamp, and heartbeat age diagnostics

#### Scenario: Worker heartbeat is stale
- **WHEN** `/api/ai/runtime-status` is requested and the latest worker heartbeat is older than the configured freshness window
- **THEN** the response MUST include `worker.online=false` while preserving the stale heartbeat timestamp for diagnostics

#### Scenario: Worker heartbeat is missing
- **WHEN** `/api/ai/runtime-status` is requested and no worker heartbeat exists
- **THEN** the response MUST include `worker.online=false` and enough queue/task diagnostics to explain active queued tasks

### Requirement: Queued task display distinguishes worker outage from AI processing
The frontend SHALL distinguish queued tasks waiting for a worker from tasks currently being processed by AI.

#### Scenario: Queued task while worker is offline
- **WHEN** a task has status `queued` and runtime status reports `worker.online=false`
- **THEN** the task tray MUST display `等待 AI worker`

#### Scenario: Queued task while worker is online
- **WHEN** a task has status `queued` and runtime status reports `worker.online=true`
- **THEN** the task tray MUST display `排队中`

#### Scenario: Running task
- **WHEN** a task has status `running`
- **THEN** the task tray MUST display the task stage when present, otherwise `AI 正在处理`

#### Scenario: Queued task must not imply provider execution
- **WHEN** a task has status `queued`
- **THEN** the task tray MUST NOT display `AI 正在思考` as the default state

### Requirement: Stuck queued tasks are diagnosable and recoverable
The system SHALL provide a clear recovery path for queued AI tasks that were created while no worker was available.

#### Scenario: Queued task predates current worker heartbeat
- **WHEN** a task remains `queued` with no `started_at` and no task heartbeat
- **THEN** diagnostics MUST make clear that the task has not started provider execution

#### Scenario: Worker restarts after queued task exists
- **WHEN** a healthy worker starts and the queued task is still present in Redis queue
- **THEN** the worker MUST be able to claim the task and move it to `running`

#### Scenario: Queued task cannot be found in Redis queue
- **WHEN** a task remains `queued` but cannot be consumed after worker recovery
- **THEN** the user or operator MUST be able to cancel or retry the task without corrupting existing business results
