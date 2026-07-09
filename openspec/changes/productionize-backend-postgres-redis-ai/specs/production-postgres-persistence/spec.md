## ADDED Requirements

### Requirement: Production uses Postgres as the business store
The system SHALL use Postgres as the only business persistence store when running in production.

#### Scenario: Production startup without Postgres
- **WHEN** `APP_ENV=production` and no usable `DATABASE_URL` is configured
- **THEN** the system MUST fail startup or readiness with a clear sanitized error and MUST NOT fall back to JSON file storage

#### Scenario: Local startup without Postgres
- **WHEN** the system runs outside production without `DATABASE_URL`
- **THEN** the system MAY use JSON store as a local development fallback and MUST report that fallback in config status

### Requirement: Business data is stored in explicit Postgres tables
The system SHALL create and use explicit Postgres tables for core CareerPilot business collections instead of using the frontend or JSON file as the source of truth.

#### Scenario: Schema initialization
- **WHEN** the database initialization script runs
- **THEN** it MUST create tables for jobs, analyses, resumes, resume versions, applications, application events, match reports, suggestions, strategy reports, priority scores, interview packs, evidence, exports, and AI call records

#### Scenario: Repeat schema initialization
- **WHEN** the database initialization script runs more than once
- **THEN** it MUST preserve existing data and complete without duplicate table/index failures

### Requirement: Store contract remains compatible with existing APIs
The system SHALL keep the existing backend service and API behavior compatible while changing the persistence implementation.

#### Scenario: Existing API routes after store migration
- **WHEN** the frontend calls existing `/api/*` routes for jobs, resumes, applications, AI outputs, dashboard, evidence, and settings
- **THEN** the backend MUST return the same response models and status semantics as before the storage migration

#### Scenario: Store round trip
- **WHEN** an `ApiState` containing every supported collection is saved to Postgres and loaded back
- **THEN** every collection item MUST preserve its id, required fields, nested payload content, timestamps where applicable, and model-valid structure

### Requirement: JSON import is explicit and idempotent
The system SHALL provide an explicit migration path from existing JSON state into Postgres.

#### Scenario: Import JSON into Postgres
- **WHEN** an operator runs the import script with a JSON file path and a configured database
- **THEN** the script MUST validate the JSON through existing Pydantic models and upsert records into the corresponding Postgres tables

#### Scenario: Repeat JSON import
- **WHEN** the same JSON file is imported multiple times
- **THEN** the system MUST NOT create duplicate business records

### Requirement: Database status is visible without leaking credentials
The system SHALL report Postgres storage state through runtime status endpoints without exposing secrets.

#### Scenario: Config status hides database credentials
- **WHEN** `/api/config/status` or `/api/config/health` is requested
- **THEN** the response MUST include storage mode, database host/database/user readiness, and migration/readiness status, and MUST NOT include passwords or full DSNs
