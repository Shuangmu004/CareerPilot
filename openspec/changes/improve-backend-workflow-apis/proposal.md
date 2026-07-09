## Why

CareerPilot's frontend currently derives workflow state by combining jobs, resumes, versions, match reports, applications, follow-ups, and AI task state on the client. This makes product logic duplicated and fragile; the backend should provide stable workflow APIs that return next actions, entity readiness, and result routes directly.

## What Changes

- Add backend workflow aggregation APIs for Dashboard and core product flows.
- Add job workflow APIs that summarize analysis, match report, tailored resume, application, follow-up, and next-action state.
- Add next-action APIs that return prioritized actions for dashboard, job, and application contexts.
- Standardize AI task result routing so task results include target page, anchor, and result identifiers.
- Add a consistent API error response shape for validation, not found, conflicts, AI failures, and infrastructure failures.
- Keep existing CRUD endpoints working for compatibility.
- Do not introduce new database tables in this first phase unless current storage helpers require minor compatible fields for route metadata.
- Add backend tests for workflow aggregation, next-action derivation, AI result routes, and error response shape.

## Capabilities

### New Capabilities

- `backend-workflow-apis`: Covers workflow overview, job workflow state, next actions, AI task result routing metadata, and standard error responses.

### Modified Capabilities

None.

## Impact

- Backend: FastAPI routes, service layer helpers, schemas/models, error handling, and tests.
- Frontend: optional follow-up integration can consume these APIs later; this change should not require immediate frontend migration.
- Storage: use existing Postgres/JSON store state for jobs, resumes, versions, match reports, applications, follow-ups, and AI tasks.
- API compatibility: existing endpoints remain available.
