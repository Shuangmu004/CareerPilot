## ADDED Requirements

### Requirement: Automated tests cover launch-critical contracts
The project SHALL include automated tests for launch-critical backend, frontend, and packaged deployment behavior.

#### Scenario: Backend contract tests run
- **WHEN** the backend test suite runs
- **THEN** it SHALL verify core API workflows, production gates, AI-only failure behavior, PDF export behavior, and persistence contracts
- **THEN** tests SHALL fail if placeholder success or secret leakage is reintroduced

#### Scenario: Frontend static tests run
- **WHEN** frontend static tests run
- **THEN** they SHALL verify required pages, same-origin API defaults, absence of demo copy, absence of dead-link patterns, and desktop layout constraints

### Requirement: Packaged smoke verification covers every page
The project SHALL verify the packaged FastAPI + frontend deployment shape before considering the app launch-ready.

#### Scenario: Packaged server smoke runs
- **WHEN** the frontend is built and FastAPI serves the packaged app
- **THEN** smoke verification SHALL open each hash route for Dashboard, Jobs, Resume Studio, Strategy, Evidence, Applications, and Settings
- **THEN** each page SHALL render its expected page title without `Internal Server Error`, blank root, or uncaught client error text

#### Scenario: Same-origin API smoke runs
- **WHEN** the packaged frontend loads
- **THEN** requests to `/api` endpoints SHALL succeed or return expected business errors
- **THEN** the frontend SHALL NOT call hard-coded public server IPs or stale development ports

### Requirement: Visual smoke checks catch desktop layout regressions
The project SHALL include repeatable visual smoke checks for launch-critical desktop pages.

#### Scenario: Screenshot verification runs
- **WHEN** visual smoke verification captures key desktop pages at 1440px width
- **THEN** screenshots SHALL show complete page content without page-level horizontal scrolling
- **THEN** screenshots SHALL NOT show overlapping primary controls or empty broken panels

### Requirement: Launch documentation is executable
The project SHALL document commands and checks needed to deploy and verify the app.

#### Scenario: Developer reads deployment docs
- **WHEN** a developer follows README deployment instructions
- **THEN** they SHALL know how to configure environment variables, build frontend assets, initialize Postgres storage, run the packaged server, and execute acceptance tests
- **THEN** the docs SHALL warn that secrets belong in `.env` or deployment secret storage, not in Markdown or source code

#### Scenario: Production troubleshooting is needed
- **WHEN** production health or page loading fails
- **THEN** the docs SHALL describe how to inspect config status, health status, AI output mode, Postgres store mode, frontend build assets, and export directory permissions
