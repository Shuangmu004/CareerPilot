## Context

The backend already stores and serves the core entities required for the CareerPilot workflow: jobs, resumes, resume versions, match reports, applications, application events/follow-ups, AI task records, and runtime/config status. The frontend currently derives workflow readiness and next actions by joining these entities client-side.

This change introduces backend workflow APIs that centralize those joins and decisions. It is intentionally scoped to aggregation and response contracts, not a storage migration.

## Goals / Non-Goals

**Goals:**

- Add backend APIs for workflow overview, job workflow state, and next actions.
- Return stable route/result metadata for AI task results.
- Standardize error response shape across new endpoints and common failures.
- Reuse existing store/service state.
- Preserve existing CRUD APIs.
- Add backend tests for contracts and edge cases.

**Non-Goals:**

- No new AI task types.
- No new frontend redesign requirement.
- No auth or multi-user permission model.
- No billing/usage quota system.
- No mandatory database migration.
- No removal of existing endpoints.

## Decisions

### 1. Add workflow service helpers

Create service-level helpers, for example:

- `build_workflow_overview(state)`
- `build_job_workflow(job_id, state)`
- `build_next_actions(scope, state, entity_id=None)`
- `build_ai_result_route(task_or_result)`

These helpers should operate on loaded store state and return Pydantic response models.

Rationale: Keeping derivation in helpers makes it testable without coupling route handlers to storage details.

Alternative considered: Add SQL-heavy query endpoints immediately. That can come later; existing stores include JSON and Postgres implementations, so service helpers are safer.

### 2. Introduce route contracts without replacing CRUD

Add:

- `GET /api/workflow/overview`
- `GET /api/jobs/workflow`
- `GET /api/jobs/{job_id}/workflow`
- `GET /api/next-actions`

Optional query parameters for `next-actions`:

- `scope=dashboard|job|application`
- `job_id`
- `application_id`
- `limit`

Rationale: These endpoints provide product-level state while leaving entity CRUD intact.

Alternative considered: Add only `/api/bootstrap`. That improves load performance but does not express workflow decisions.

### 3. Use a shared next-action schema

All workflow actions should share a shape:

- `id`
- `priority`
- `type`
- `title`
- `description`
- `target_entity`
- `route`

Routes should include:

- `tab`
- `anchor`
- optional `params`

Rationale: Frontend and AI task tray can consume the same route contract.

### 4. Standardize AI task result route metadata

AI task detail/result responses should include route metadata when result type is known:

- match reports route to Jobs / `match-report-result`
- resume suggestions route to Resume Studio / `resume-suggestions-result`
- resume versions route to Resume Studio / `resume-versions-result`
- strategy reports route to Strategy result anchors
- interview prep packs route to Strategy or relevant prep anchor

Rationale: This makes "查看结果" deterministic after reconnects and across page reloads.

### 5. Use a standard error envelope

New endpoint errors should use:

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "资源不存在",
    "detail": null,
    "retryable": false,
    "field_errors": []
  }
}
```

Rationale: Frontend can display better messages and distinguish retryable AI/infrastructure failures from validation errors.

Existing endpoints can migrate incrementally; this change should at least apply the envelope to new workflow routes and shared validation paths touched by this work.

## Risks / Trade-offs

- [Risk] Workflow helpers duplicate some frontend logic temporarily. -> Mitigation: keep naming aligned so frontend can migrate gradually.
- [Risk] JSON and Postgres stores may have subtle shape differences. -> Mitigation: build helpers against normalized Pydantic/domain objects and add store-agnostic tests.
- [Risk] Standard error envelope could conflict with FastAPI defaults. -> Mitigation: apply to new routes first and avoid breaking existing endpoint tests unless updating them intentionally.
- [Risk] Next-action priority rules may need product tuning. -> Mitigation: keep priority constants simple and covered by tests.
