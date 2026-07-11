## ADDED Requirements

### Requirement: AI actions use a unified visible lifecycle
The system SHALL present AI work with a consistent visible lifecycle across global task tray cards and page-local generation panels.

#### Scenario: Task-backed AI action starts
- **WHEN** a user starts an AI action that creates an AI task
- **THEN** the UI shows the action in the global task tray with a stage, progress indicator, latest message, and available task controls

#### Scenario: Page-local stream starts
- **WHEN** a user starts a page-local streamed AI action
- **THEN** the page shows the same lifecycle language and visual states used by task-backed AI actions

#### Scenario: AI action reaches a terminal state
- **WHEN** an AI action succeeds, fails, or is cancelled
- **THEN** the UI updates the lifecycle display to a terminal state and stops showing active generation affordances

### Requirement: Streaming process text is distinct from saved results
The system SHALL distinguish process text, streamed deltas, and saved business results.

#### Scenario: Delta received before validation
- **WHEN** the UI receives streamed delta content before a saved or succeeded event
- **THEN** the UI labels and displays that content as generation progress, not as an official saved result

#### Scenario: Saved event received
- **WHEN** a streamed workflow emits a saved or succeeded terminal event
- **THEN** the UI refreshes or exposes the corresponding official result area/action instead of relying on process text as the final record

#### Scenario: Validation failure
- **WHEN** a streamed workflow fails validation or emits an error event
- **THEN** the UI shows the error state and does not present streamed process text as a completed result

### Requirement: Short AI tasks still show active progress
The system SHALL provide visible progress for AI actions even when they do not emit rich token streams.

#### Scenario: Task has no token deltas
- **WHEN** an AI task only emits stage or task events without token deltas
- **THEN** the UI still shows stage movement, latest message, and a progress indicator or skeleton state

#### Scenario: Resume suggestion task is queued
- **WHEN** the user starts resume suggestions from Resume Studio
- **THEN** the page and task tray communicate that the resume context is being prepared, queued, processed, validated, and saved as the task advances

### Requirement: Streaming reconnect state is visible and recoverable
The system SHALL keep streaming reconnection behavior visible without forcing an immediate result refresh loop.

#### Scenario: Task event connection drops while task is active
- **WHEN** an active task event stream disconnects
- **THEN** the task card shows a reconnecting or network-recovery state and retries reading events with backoff

#### Scenario: Event stream resumes
- **WHEN** the task event stream reconnects after a previous event ID
- **THEN** the UI resumes from the last known event position without duplicating already displayed progress text

### Requirement: Shared streaming presentation is reusable
The system SHALL use shared frontend presentation primitives for task tray cards and page-local stream panels.

#### Scenario: Task tray renders active task
- **WHEN** an active task card is rendered
- **THEN** it uses the shared AI lifecycle/timeline and streaming text presentation in compact form

#### Scenario: Page stream panel renders active generation
- **WHEN** a strategy report or interview prep stream is active
- **THEN** it uses the shared AI lifecycle/timeline and streaming text presentation in page form
