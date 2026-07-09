## ADDED Requirements

### Requirement: Generate AI career strategy reports
The system SHALL generate a structured AI career strategy report from the user's current jobs, resumes, match reports, applications, and application events.

#### Scenario: Strategy report succeeds with sufficient data
- **WHEN** a user requests a career strategy report and at least one resume plus one job or application exists
- **THEN** the backend SHALL call the configured AI provider with a structured summary of the user's career data
- **THEN** the backend SHALL persist a strategy report containing direction analysis, resume gaps, application strategy, risks, next actions, `source`, `generation_status`, and `ai_call_id`

#### Scenario: Strategy report has insufficient data
- **WHEN** a user requests a career strategy report without enough resume, job, or application data
- **THEN** the backend SHALL return an explicit insufficient-data state or error
- **THEN** the backend SHALL NOT create a placeholder strategy report

#### Scenario: Production AI strategy generation fails
- **WHEN** production strategy report generation fails because the AI provider fails, times out, or returns invalid structure
- **THEN** the backend SHALL return an explicit failed state or error
- **THEN** the backend SHALL NOT create a rules-based strategy report as a successful production result

### Requirement: Persist and list strategy reports
The system SHALL allow saved strategy reports to be listed and retrieved without re-running AI generation.

#### Scenario: List strategy reports
- **WHEN** the frontend requests saved strategy reports
- **THEN** the backend SHALL return reports ordered with the newest report first
- **THEN** the response SHALL include generation status and created time for each report

#### Scenario: Retrieve strategy report detail
- **WHEN** the frontend requests a saved strategy report by id
- **THEN** the backend SHALL return the full strategy report
- **THEN** the backend SHALL return 404 when the report id does not exist

### Requirement: Strategy dashboard shows actionable AI guidance
The frontend SHALL expose a desktop strategy dashboard that turns saved strategy data into visible next actions.

#### Scenario: Strategy dashboard has data
- **WHEN** strategy reports or strategy-ready source data exists
- **THEN** the frontend SHALL show career direction analysis, key risks, recommended next actions, and latest report status
- **THEN** the frontend SHALL provide a user-triggered action to generate or refresh the strategy report

#### Scenario: Strategy dashboard has no data
- **WHEN** no resume, job, or application data exists
- **THEN** the frontend SHALL show an empty state that asks the user to create real resume and job data first
- **THEN** the frontend SHALL NOT show built-in demo strategy content

### Requirement: Strategy reports are traceable to AI calls
The system SHALL record AI call context for generated strategy reports.

#### Scenario: Strategy report AI call is recorded
- **WHEN** AI generation is attempted for a strategy report
- **THEN** the backend SHALL create an AI call record with provider, model, status, and sanitized error message when applicable
- **THEN** the saved strategy report SHALL reference the corresponding `ai_call_id` when a report record is created
