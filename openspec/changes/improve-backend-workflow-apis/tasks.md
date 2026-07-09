## 1. Inspect Backend Structure

- [x] 1.1 Locate current FastAPI app, routers, service layer, schemas, stores, and tests.
- [x] 1.2 Identify existing models for jobs, resumes, resume versions, match reports, applications, follow-ups/events, and AI task records.
- [x] 1.3 Identify current error handling and HTTPException usage.
- [x] 1.4 Identify current AI task result/detail response shape.

## 2. Add Workflow Schemas

- [x] 2.1 Add shared route metadata schema with `tab`, `anchor`, and optional `params`.
- [x] 2.2 Add target entity schema with `type` and `id`.
- [x] 2.3 Add shared next-action schema.
- [x] 2.4 Add job workflow response schemas.
- [x] 2.5 Add workflow overview response schema.
- [x] 2.6 Add standard error envelope schema.

## 3. Add Workflow Service Helpers

- [x] 3.1 Implement helper to locate match report state for a job.
- [x] 3.2 Implement helper to locate tailored resume version state for a job.
- [x] 3.3 Implement helper to locate application and follow-up state for a job.
- [x] 3.4 Implement `build_job_workflow`.
- [x] 3.5 Implement `build_next_actions`.
- [x] 3.6 Implement `build_workflow_overview`.
- [x] 3.7 Ensure helpers tolerate empty stores and missing optional fields.

## 4. Add Workflow Routes

- [x] 4.1 Add `GET /api/workflow/overview`.
- [x] 4.2 Add `GET /api/jobs/workflow`.
- [x] 4.3 Add `GET /api/jobs/{job_id}/workflow`.
- [x] 4.4 Add `GET /api/next-actions`.
- [x] 4.5 Validate `scope`, `job_id`, `application_id`, and `limit` parameters.
- [x] 4.6 Keep existing CRUD routes unchanged.

## 5. Standardize AI Result Routes

- [x] 5.1 Add route metadata builder for AI task result types.
- [x] 5.2 Include route metadata in AI task detail/result responses when available.
- [x] 5.3 Ensure match report results route to Jobs `match-report-result`.
- [x] 5.4 Ensure resume suggestion results route to Resume Studio `resume-suggestions-result`.
- [x] 5.5 Preserve current task event streaming behavior.

## 6. Add Error Envelope Handling

- [x] 6.1 Add helper to create standard error payloads.
- [x] 6.2 Return standard `NOT_FOUND` envelope for missing workflow entities.
- [x] 6.3 Return standard validation envelope for invalid next-action scope/params.
- [x] 6.4 Avoid breaking existing endpoint response contracts beyond the new workflow routes.

## 7. Backend Tests

- [x] 7.1 Add tests for workflow overview with empty data.
- [x] 7.2 Add tests for workflow overview with jobs/reports/versions/applications.
- [x] 7.3 Add tests for all-jobs and single-job workflow responses.
- [x] 7.4 Add tests for next-actions dashboard/job/application scopes.
- [x] 7.5 Add tests for missing job and invalid scope error envelopes.
- [x] 7.6 Add tests for AI task result route metadata.

## 8. Verification

- [x] 8.1 Run backend service tests.
- [x] 8.2 Run relevant store contract tests if workflow helpers touch shared models.
- [x] 8.3 Run frontend static tests if any frontend API assumptions are updated.
- [x] 8.4 Confirm OpenAPI exposes new workflow endpoints with response models.
