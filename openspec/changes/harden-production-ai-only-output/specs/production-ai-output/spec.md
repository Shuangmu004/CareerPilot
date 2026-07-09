## ADDED Requirements

### Requirement: Production uses strict AI output
The system SHALL use strict AI output mode in production unless explicitly configured otherwise.

#### Scenario: Production defaults to strict mode
- **WHEN** `APP_ENV` is `production` and no explicit AI output mode is configured
- **THEN** the backend SHALL treat AI match generation as strict mode

#### Scenario: Explicit output mode overrides environment default
- **WHEN** `AI_OUTPUT_MODE` is configured as `fallback`
- **THEN** the backend SHALL use fallback mode even if `APP_ENV` is `production`

### Requirement: Strict mode does not expose rules output as successful AI result
In strict mode, the system MUST NOT expose rules-based output as a usable successful match report when AI generation fails.

#### Scenario: AI provider fails in strict mode
- **WHEN** a user requests a match report and the AI provider fails in strict mode
- **THEN** the backend SHALL create or return a match report with `generation_status` set to `failed`
- **THEN** the report SHALL include a sanitized failure reason and an `ai_call_id`
- **THEN** the report SHALL NOT use rules output as its score, evidence, or rewrite plan

#### Scenario: AI output is invalid in strict mode
- **WHEN** the AI provider returns malformed JSON or schema-invalid output in strict mode
- **THEN** the backend SHALL mark the report as `failed`
- **THEN** the backend SHALL record the validation failure in the AI call record without exposing secrets

### Requirement: Fallback mode remains available for development and diagnostics
The system SHALL keep rules fallback behavior available outside strict mode.

#### Scenario: AI provider fails in fallback mode
- **WHEN** a user requests a match report and the AI provider fails in fallback mode
- **THEN** the backend SHALL generate a rules-based match report
- **THEN** the report SHALL have `source` set to `rules`
- **THEN** the report SHALL have `generation_status` set to `fallback`
- **THEN** the report SHALL include `fallback_reason` and `ai_call_id`

#### Scenario: Missing AI key in local development
- **WHEN** AI API key is missing and fallback mode is active
- **THEN** the backend SHALL still provide a rules-based report for local development

### Requirement: Failed AI reports are visible but not actionable as successful reports
The frontend SHALL show failed AI reports as failed states and SHALL NOT allow successful-result actions on them.

#### Scenario: User views failed match report
- **WHEN** a match report has `generation_status` set to `failed`
- **THEN** the frontend SHALL display a failure label and retry action
- **THEN** the frontend SHALL NOT display the report as an AI-generated success
- **THEN** the frontend SHALL NOT enable creating a tailored resume version from that failed report

#### Scenario: User views successful AI match report
- **WHEN** a match report has `generation_status` set to `completed` and `source` set to `ai`
- **THEN** the frontend SHALL display AI-generated result content
- **THEN** the frontend SHALL allow creating a tailored resume version

### Requirement: Configuration status exposes AI output policy without secrets
The backend configuration status SHALL expose the active AI output policy without exposing API keys or raw credentials.

#### Scenario: Settings page loads AI output policy
- **WHEN** the frontend requests configuration status
- **THEN** the response SHALL include the active AI output mode
- **THEN** the response SHALL NOT include API keys, database passwords, or full credential URLs

#### Scenario: Production misconfiguration is visible
- **WHEN** the backend is running in production with fallback mode enabled
- **THEN** the settings page SHALL make the active fallback policy visible to the user
