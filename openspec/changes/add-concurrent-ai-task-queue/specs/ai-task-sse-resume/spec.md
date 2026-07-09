## ADDED Requirements

### Requirement: Task events stream over SSE
The system SHALL stream task progress, stage changes, token deltas, completion, failure, and cancellation events over Server-Sent Events.

#### Scenario: Subscribe to task events
- **WHEN** the frontend opens `GET /api/ai-tasks/{task_id}/events`
- **THEN** the backend MUST stream ordered events with event ids, task status, stage, message, progress, elapsed time, and optional delta text

#### Scenario: Multiple tasks stream independently
- **WHEN** multiple AI tasks are running
- **THEN** each task MUST have independently addressable event streams and the frontend MUST be able to display all active tasks without one task overwriting another task's status

### Requirement: SSE supports reconnect and missed event replay
The system SHALL let clients resume event delivery after temporary network loss or page refresh.

#### Scenario: Client reconnects with Last-Event-ID
- **WHEN** the frontend reconnects to a task event stream with `Last-Event-ID`
- **THEN** the backend MUST replay events after that id from Redis Stream or durable event storage before continuing live events

#### Scenario: Event buffer expired
- **WHEN** Redis Stream history for a task has expired
- **THEN** the backend MUST return the latest task snapshot from Postgres and continue live events if the task is still active

### Requirement: Frontend persists running task references locally
The frontend SHALL preserve active task references across refreshes and offline periods.

#### Scenario: Browser refresh during running task
- **WHEN** the browser refreshes while tasks are queued or running
- **THEN** the frontend MUST recover task ids from local storage or the backend active-task API and restore task display without submitting duplicate work

#### Scenario: Browser goes offline
- **WHEN** the browser loses network while one or more tasks are running
- **THEN** the frontend MUST show reconnecting state, avoid marking tasks failed solely because the SSE connection dropped, and resume status after network returns

### Requirement: Frontend exposes a global task tray
The system SHALL show concurrent AI task progress in a global task tray in addition to page-local states.

#### Scenario: Several tasks are active
- **WHEN** the user starts several AI tasks from different pages
- **THEN** the task tray MUST show each task type, related entity summary, status, progress, and available actions such as view result, retry, or cancel

#### Scenario: Task completes on another page
- **WHEN** a task completes while the user is viewing a different page
- **THEN** the task tray MUST update completion state and the relevant page data MUST refresh or show a clear refresh action

### Requirement: Legacy synchronous AI entry points remain safe during migration
The system SHALL avoid breaking existing AI buttons while migrating to task-based execution.

#### Scenario: Task-based endpoint available
- **WHEN** a workflow has been migrated to task execution
- **THEN** the frontend MUST use the task endpoint and task tray instead of holding the UI on a long synchronous request

#### Scenario: Workflow not yet migrated
- **WHEN** a workflow still uses a synchronous endpoint
- **THEN** the frontend MUST label it as a synchronous run and MUST NOT present it as durable or reconnectable
