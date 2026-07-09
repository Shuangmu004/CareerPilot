## ADDED Requirements

### Requirement: Scoped Refresh After User Actions
The frontend SHALL use scoped refresh functions after ordinary user actions instead of reloading the full workspace dataset.

#### Scenario: Strategy report deletion refreshes only strategy-related data
- **WHEN** the user deletes a strategy report
- **THEN** the frontend MUST refresh strategy report data without calling the full bootstrap `loadAll()` routine

#### Scenario: Evidence candidate action refreshes only evidence-related data
- **WHEN** the user confirms, rejects, or deletes an evidence candidate
- **THEN** the frontend MUST refresh evidence data without calling the full bootstrap `loadAll()` routine

#### Scenario: Task result navigation refreshes target data only
- **WHEN** the user clicks "查看结果" for a completed AI task
- **THEN** the frontend MUST refresh only the data required by that task result target before scrolling to the result section

### Requirement: Bootstrap Loading Is Separated From Runtime Refresh
The frontend SHALL reserve full workspace loading for application startup and explicit recovery paths.

#### Scenario: Initial app load hydrates all required state
- **WHEN** the application first mounts
- **THEN** it MAY load the full set of workspace resources needed to render all primary tabs

#### Scenario: Ordinary tab switch does not fetch all resources
- **WHEN** the user switches between existing tabs
- **THEN** the frontend MUST update the active tab without triggering the full workspace bootstrap loader

### Requirement: GET Requests Avoid Unnecessary Preflight
The frontend request helper SHALL avoid adding JSON `Content-Type` to GET requests that do not carry a body.

#### Scenario: Read request uses simple headers
- **WHEN** the frontend sends a GET request through the shared request helper without a body
- **THEN** the request MUST NOT include `Content-Type: application/json`

#### Scenario: Write request keeps JSON content type
- **WHEN** the frontend sends a POST, PATCH, PUT, or DELETE request with a JSON body
- **THEN** the request MUST include `Content-Type: application/json`

### Requirement: Runtime Health Is Not Part Of Frequent Business Refreshes
The frontend SHALL avoid loading config status and config health during common business CRUD refreshes.

#### Scenario: Settings page loads runtime health
- **WHEN** the user opens Settings or runs a Settings runtime action
- **THEN** the frontend MUST refresh config status and config health

#### Scenario: Business action skips runtime health
- **WHEN** the user creates, updates, deletes, confirms, rejects, or archives business data outside Settings
- **THEN** the frontend MUST NOT refresh config status or config health as part of that action's normal refresh path

### Requirement: AI Task SSE Streams Stay Stable
The backend SHALL expose AI task event streams with long-lived SSE semantics rather than single-read responses.

#### Scenario: Running task has no immediate new event
- **WHEN** a client connects to an AI task event stream and no new event is immediately available
- **THEN** the backend MUST keep the SSE connection open and send heartbeat or later task events instead of returning immediately

#### Scenario: Terminal task can close stream
- **WHEN** an AI task reaches a terminal state and the terminal event has been emitted
- **THEN** the backend MAY close the SSE connection

#### Scenario: Reconnect resumes after last event
- **WHEN** the client reconnects with `Last-Event-ID` or `after`
- **THEN** the backend MUST continue from events after that id when available

### Requirement: AI Task Frontend Reconnects With Backoff
The frontend SHALL avoid polling storms when an AI task event stream errors or closes.

#### Scenario: Stream error while online
- **WHEN** an EventSource error occurs while the browser is online
- **THEN** the frontend MUST reconnect with a controlled delay and MUST NOT immediately call the single-task GET endpoint on every stream error

#### Scenario: Stream error while offline
- **WHEN** an EventSource error occurs while the browser is offline
- **THEN** the frontend MUST mark the task as reconnecting or offline and wait for network recovery before aggressive refresh

#### Scenario: Terminal task stops reconnecting
- **WHEN** an AI task has a terminal status
- **THEN** the frontend MUST close or avoid opening its event stream
