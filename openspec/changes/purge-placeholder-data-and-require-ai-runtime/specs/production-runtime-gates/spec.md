## ADDED Requirements

### Requirement: Production requires Postgres storage
The system SHALL require Postgres as the business store in production.

#### Scenario: Production has valid Postgres configuration
- **WHEN** `APP_ENV` is `production`, `CAREERPILOT_STORE` is `postgres`, and `DATABASE_URL` is configured
- **THEN** the backend SHALL use Postgres for business records

#### Scenario: Production Postgres configuration is missing
- **WHEN** `APP_ENV` is `production` and Postgres configuration is missing or invalid
- **THEN** the backend SHALL report a production configuration failure
- **THEN** the backend SHALL NOT silently fall back to JSON storage

### Requirement: Production does not seed placeholder data
The system SHALL NOT automatically create placeholder jobs, resumes, applications, match reports, exports, or suggestions in production.

#### Scenario: Production database is empty
- **WHEN** production starts with an empty Postgres database
- **THEN** the backend SHALL return empty collections for jobs, resumes, applications, suggestions, exports, and match reports
- **THEN** the backend SHALL NOT create sample records such as demo candidates or demo companies

#### Scenario: Local or test environment needs fixture data
- **WHEN** tests or local development explicitly request fixture data
- **THEN** the system MAY create test records through test/local-only helpers
- **THEN** those helpers SHALL NOT run automatically in production

### Requirement: Production disallows mock AI providers
The system SHALL reject mock AI providers in production.

#### Scenario: Production uses mock provider
- **WHEN** `APP_ENV` is `production` and AI provider is `mock`, `mock-fail`, or `mock-invalid`
- **THEN** the backend SHALL report a production configuration failure
- **THEN** the backend SHALL NOT generate business output from that provider

#### Scenario: Production uses real provider
- **WHEN** `APP_ENV` is `production` and AI provider is DashScope or another configured OpenAI-compatible provider with an API key
- **THEN** the backend SHALL allow AI workflows to run

### Requirement: Repository artifacts contain no placeholder business data
The repository SHALL NOT ship sample business records or sample generated exports as production artifacts.

#### Scenario: Repository data file is inspected
- **WHEN** the repository is prepared for production
- **THEN** `backend/data/careerpilot.json` SHALL contain an empty API state or be absent from production packaging

#### Scenario: Repository exports directory is inspected
- **WHEN** the repository is prepared for production
- **THEN** `backend/exports` SHALL NOT contain generated sample resume exports

### Requirement: Configuration status exposes production readiness
The backend configuration status SHALL expose production readiness checks without exposing secrets.

#### Scenario: Settings page requests production readiness
- **WHEN** the frontend requests configuration status
- **THEN** the response SHALL include whether Postgres, AI provider, AI key, and AI output mode satisfy production requirements
- **THEN** the response SHALL NOT include API keys, passwords, or full credential URLs
