## ADDED Requirements

### Requirement: Workflow overview API
The backend SHALL expose `GET /api/workflow/overview` that returns aggregated product workflow state using existing persisted data.

#### Scenario: Overview includes next actions
- **WHEN** the client requests `/api/workflow/overview`
- **THEN** the response includes prioritized next actions derived from jobs, resumes, versions, match reports, applications, follow-ups, and AI tasks

#### Scenario: Overview tolerates empty data
- **WHEN** there are no jobs, resumes, or applications
- **THEN** the response is successful and includes semantic empty workflow guidance rather than an error

### Requirement: Job workflow APIs
The backend SHALL expose job workflow state APIs for all jobs and a single job.

#### Scenario: List job workflow state
- **WHEN** the client requests `/api/jobs/workflow`
- **THEN** each item includes job identity, analysis state, match report state, tailored resume state, application state, follow-up state, and next action

#### Scenario: Single job workflow state
- **WHEN** the client requests `/api/jobs/{job_id}/workflow` for an existing job
- **THEN** the response includes that job's workflow state and next action

#### Scenario: Missing job workflow state
- **WHEN** the client requests `/api/jobs/{job_id}/workflow` for an unknown job
- **THEN** the backend returns a standard `NOT_FOUND` error envelope

### Requirement: Next actions API
The backend SHALL expose `GET /api/next-actions` for dashboard, job, and application scopes.

#### Scenario: Dashboard next actions
- **WHEN** the client requests `/api/next-actions?scope=dashboard`
- **THEN** the response includes prioritized actions across jobs, resumes, applications, follow-ups, and AI tasks

#### Scenario: Job next actions
- **WHEN** the client requests `/api/next-actions?scope=job&job_id=<id>`
- **THEN** the response includes actions relevant to that job

#### Scenario: Application next actions
- **WHEN** the client requests `/api/next-actions?scope=application&application_id=<id>`
- **THEN** the response includes follow-up or status actions relevant to that application

### Requirement: Shared next action schema
Workflow and next-action responses SHALL use a shared next-action schema.

#### Scenario: Next action shape
- **WHEN** any workflow endpoint returns a next action
- **THEN** the action includes `id`, `priority`, `type`, `title`, `description`, `target_entity`, and `route`

### Requirement: AI task result routes
AI task detail or result responses SHALL include deterministic result route metadata when the task has a known result.

#### Scenario: Match report result route
- **WHEN** a completed match report task result is requested
- **THEN** the response includes a route to the Jobs tab and `match-report-result` anchor with the report id in params

#### Scenario: Resume suggestion result route
- **WHEN** a completed resume suggestion task result is requested
- **THEN** the response includes a route to the Resume Studio tab and `resume-suggestions-result` anchor

### Requirement: Standard error envelope
New workflow APIs SHALL return errors using a consistent error envelope.

#### Scenario: Validation error
- **WHEN** the client passes an invalid scope or invalid parameters
- **THEN** the response includes an `error` object with `code`, `message`, `detail`, `retryable`, and `field_errors`

#### Scenario: Not found error
- **WHEN** a requested workflow entity does not exist
- **THEN** the response includes an `error.code` of `NOT_FOUND`
