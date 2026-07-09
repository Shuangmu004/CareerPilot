## ADDED Requirements

### Requirement: Production JD analysis uses AI
The system SHALL use a real AI provider for production JD analysis.

#### Scenario: AI JD analysis succeeds
- **WHEN** a production user requests JD analysis and the AI provider returns valid structured output
- **THEN** the backend SHALL persist the AI-derived job analysis
- **THEN** the analysis SHALL be marked as AI-generated or associated with an AI call record

#### Scenario: AI JD analysis fails
- **WHEN** a production user requests JD analysis and the AI provider fails, times out, or returns invalid structure
- **THEN** the backend SHALL return an explicit failure state or error
- **THEN** the backend SHALL NOT generate a local rules-based JD analysis as a production substitute

### Requirement: Production match reports use AI-only strict behavior
The system SHALL keep production match report generation in AI-only strict mode.

#### Scenario: AI match report succeeds
- **WHEN** a production user requests a match report and the AI provider returns valid structured output
- **THEN** the backend SHALL persist a report with `source` set to `ai`
- **THEN** the report SHALL have `generation_status` set to `completed`

#### Scenario: AI match report fails
- **WHEN** a production user requests a match report and the AI provider fails
- **THEN** the backend SHALL persist or return a failed report state
- **THEN** the backend SHALL NOT return a rules-based report as a successful user-facing result

### Requirement: Production resume suggestions use AI
The system SHALL use a real AI provider for production resume suggestions.

#### Scenario: AI suggestions succeed
- **WHEN** a production user requests resume suggestions for a resume version
- **THEN** the backend SHALL generate suggestions from a real AI provider
- **THEN** each suggestion SHALL be traceable to the target resume version and AI call context

#### Scenario: AI suggestions fail
- **WHEN** the AI provider fails while generating resume suggestions in production
- **THEN** the backend SHALL return an explicit failure or empty result with an error message
- **THEN** the backend SHALL NOT create deterministic placeholder suggestions

### Requirement: Test fixtures remain isolated from production
The system SHALL allow deterministic test data and mock AI behavior only in tests or explicitly non-production environments.

#### Scenario: Automated tests construct data
- **WHEN** automated tests need jobs, resumes, analyses, or suggestions
- **THEN** tests SHALL create those records through test helpers or local fixtures
- **THEN** tests SHALL NOT depend on repository-shipped business JSON data

#### Scenario: Production attempts to use test-only mock behavior
- **WHEN** production configuration selects mock AI behavior or deterministic fixture generation
- **THEN** the backend SHALL reject the configuration or mark production readiness as failed

### Requirement: Frontend empty states guide real user input
The frontend SHALL treat empty production data as a normal state and guide users to create real content.

#### Scenario: No jobs exist
- **WHEN** the jobs API returns an empty list
- **THEN** the frontend SHALL show an empty state and the create-job form
- **THEN** the frontend SHALL NOT rely on a built-in demo job

#### Scenario: No resumes exist
- **WHEN** the resumes API returns an empty list
- **THEN** the frontend SHALL show an empty state and a path to create or provide real resume content
- **THEN** the frontend SHALL NOT rely on a built-in demo resume
