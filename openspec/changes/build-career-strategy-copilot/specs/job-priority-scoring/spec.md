## ADDED Requirements

### Requirement: Generate job priority scores
The system SHALL generate an explainable priority score for target jobs using the current resume, job analysis, match reports, and application status.

#### Scenario: Job priority scoring succeeds
- **WHEN** a user requests job priority scoring and at least one job plus one resume exists
- **THEN** the backend SHALL call the configured AI provider to classify jobs into actionable priority buckets
- **THEN** each saved priority score SHALL include the job id, priority bucket, numeric score, reason, blocking gaps, recommended next action, `source`, `generation_status`, and `ai_call_id`

#### Scenario: Job priority scoring filters archived jobs
- **WHEN** priority scoring is requested
- **THEN** archived jobs SHALL NOT be treated as active priority candidates unless explicitly requested
- **THEN** active jobs SHALL remain eligible for scoring even if they do not yet have a match report

#### Scenario: Production job priority scoring fails
- **WHEN** production priority scoring fails because AI is unavailable or returns invalid structure
- **THEN** the backend SHALL return an explicit failed state or error
- **THEN** the backend SHALL NOT create deterministic placeholder scores as successful production results

### Requirement: Persist and expose latest job priorities
The system SHALL persist generated job priority scores and expose the latest usable score for each job.

#### Scenario: List latest job priority scores
- **WHEN** the frontend requests job priority scores
- **THEN** the backend SHALL return the latest score per job by default
- **THEN** the response SHALL include enough job metadata for the frontend to render company, role, priority, and recommended action

#### Scenario: Re-score jobs
- **WHEN** the user requests a new priority scoring run
- **THEN** the backend SHALL preserve previous score records
- **THEN** the newest score SHALL become the latest score for that job

### Requirement: Frontend shows priority buckets
The frontend SHALL show job priority scores in clear action buckets.

#### Scenario: Priority buckets are visible
- **WHEN** priority scores exist
- **THEN** the frontend SHALL group or label jobs as `优先投递`, `改简历后投递`, or `暂不建议投递`
- **THEN** each job row SHALL show the main reason and next action

#### Scenario: Priority scores are missing
- **WHEN** jobs exist but no priority scores exist
- **THEN** the frontend SHALL show a user-triggered action to generate priority scores
- **THEN** the frontend SHALL NOT invent default priority labels

### Requirement: Priority scoring respects strategy traceability
The system SHALL make priority scores traceable to the source AI run.

#### Scenario: Priority score records include AI metadata
- **WHEN** AI priority scoring creates score records
- **THEN** each score SHALL include `source` and `ai_call_id`
- **THEN** failed scoring attempts SHALL be visible through AI call records or an explicit failed response
