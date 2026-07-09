## ADDED Requirements

### Requirement: AI runtime uses configured real provider APIs
The system SHALL call a configured real AI provider API for production AI workflows.

#### Scenario: Production with mock provider
- **WHEN** `APP_ENV=production` and the configured AI provider is `mock`, `mock-fail`, or `mock-invalid`
- **THEN** production readiness MUST fail and AI workflows MUST NOT produce mock business outputs

#### Scenario: Production with missing AI key
- **WHEN** production AI workflows are enabled but no provider API key is configured
- **THEN** readiness MUST fail or the AI request MUST fail before generating business records

### Requirement: AI API calls are validated before persistence
The system SHALL validate every AI provider response against the expected structured output schema before persisting or returning generated business artifacts.

#### Scenario: Valid AI output
- **WHEN** the provider returns valid structured output for a match report, job analysis, resume suggestion, strategy report, priority score, interview pack, or evidence extraction
- **THEN** the system MUST persist the validated artifact and return the corresponding response model

#### Scenario: Invalid AI output
- **WHEN** the provider returns invalid JSON, missing required fields, unsupported target sections, or fabricated evidence references
- **THEN** the system MUST reject the output, record a failed AI call, and MUST NOT persist a fallback business artifact in production

### Requirement: AI calls are observable and sanitized
The system SHALL record AI call metadata for every attempted provider call and cache hit.

#### Scenario: AI call record created
- **WHEN** an AI workflow completes, fails, or returns from cache
- **THEN** the system MUST write an AI call record containing purpose, provider, model, status, cache hit state, latency, sanitized error if any, and output summary if available

#### Scenario: AI call record hides secrets
- **WHEN** AI call records or runtime status are returned through API responses
- **THEN** they MUST NOT expose API keys, Authorization headers, full request payload secrets, or provider credentials

### Requirement: AI runtime uses retry and timeout controls
The system SHALL apply configured timeout and retry behavior to external AI provider calls.

#### Scenario: Provider timeout
- **WHEN** an AI provider does not respond within the configured timeout
- **THEN** the system MUST abort the request, record a failed AI call, and return a deterministic error to the caller

#### Scenario: Retryable provider failure
- **WHEN** the provider returns a retryable network or rate-limit failure
- **THEN** the system MUST retry no more than the configured retry count and MUST record the final status

### Requirement: AI cache integrates with provider calls
The system SHALL check Redis-backed exact cache before making external provider calls when cache is enabled.

#### Scenario: Cache hit bypasses provider
- **WHEN** a matching AI cache entry exists and is valid for the current schema version
- **THEN** the system MUST return the cached validated result and record the AI call as cache hit

#### Scenario: Cache disabled
- **WHEN** AI cache is disabled or Redis is not active
- **THEN** the system MUST continue to call the configured provider directly and still validate and record the result
