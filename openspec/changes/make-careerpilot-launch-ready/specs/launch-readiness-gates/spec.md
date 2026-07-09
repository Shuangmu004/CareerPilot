## ADDED Requirements

### Requirement: Production startup is gated by required infrastructure
The system SHALL reject production startup or report a failed production readiness state when required infrastructure is missing or unsafe.

#### Scenario: Production storage is not Postgres
- **WHEN** `APP_ENV` is `production` and business storage is not configured as Postgres
- **THEN** the backend SHALL fail fast or report production readiness as failed
- **THEN** the backend SHALL NOT silently fall back to JSON business storage

#### Scenario: Production AI provider is unsafe
- **WHEN** `APP_ENV` is `production` and the configured AI provider is mock, missing a real key, or not using strict output mode
- **THEN** the backend SHALL report production readiness as failed
- **THEN** AI workflows SHALL NOT return successful placeholder outputs

### Requirement: Runtime health is actionable and secret-safe
The system SHALL expose runtime configuration and health status without leaking secrets.

#### Scenario: Config status is requested
- **WHEN** the frontend requests `/api/config/status`
- **THEN** the backend SHALL return app, storage, database, redis, AI output mode, and production readiness summaries
- **THEN** the response SHALL NOT contain database passwords, full connection strings, AI API keys, OSS secrets, or raw environment secret names

#### Scenario: Config health is requested
- **WHEN** the frontend requests `/api/config/health`
- **THEN** the backend SHALL return dependency status in a format the Settings page can display
- **THEN** dependency failures SHALL include sanitized, user-actionable messages

### Requirement: Packaged frontend is served from the backend
The system SHALL support a single packaged deployment where FastAPI serves the built frontend and same-origin API.

#### Scenario: Frontend build exists
- **WHEN** a browser requests `/` or a non-API route
- **THEN** the backend SHALL return the packaged frontend index
- **THEN** frontend API calls SHALL default to same-origin `/api`

#### Scenario: Frontend build is missing
- **WHEN** a browser requests `/` and the packaged frontend build is missing
- **THEN** the backend SHALL return a clear error explaining that the frontend must be built
- **THEN** the backend SHALL NOT return an empty or misleading page

### Requirement: Export storage is ready before download workflows
The system SHALL verify that PDF export files can be created and downloaded in the configured runtime.

#### Scenario: Export succeeds
- **WHEN** a user exports a resume version
- **THEN** the backend SHALL create a persistent export record
- **THEN** the download endpoint SHALL return an actual file for completed exports

#### Scenario: Export fails
- **WHEN** export rendering or file writing fails
- **THEN** the backend SHALL store a failed export record with a sanitized error message
- **THEN** the frontend SHALL show that failure instead of pretending the export succeeded
