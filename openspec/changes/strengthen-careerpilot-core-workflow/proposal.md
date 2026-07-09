## Why

CareerPilot now has many strong pieces: dashboard, jobs, match reports, resume templates, AI tasks, applications, follow-ups, and strategy outputs. The next product gap is not adding isolated features; it is making the core job-seeking workflow obvious, actionable, and connected so users always know the next best step.

## What Changes

- Strengthen the primary user path from dashboard action guidance to job analysis, match report, tailored resume version, application tracking, and follow-up.
- Upgrade Dashboard into an action cockpit that surfaces prioritized next steps instead of only showing passive metrics.
- Upgrade Jobs into opportunity management by showing job readiness, match/report/resume/application state, and the most relevant next action per job.
- Make match report outcomes more structured and action-oriented so users can quickly decide whether to pursue a job and what to change.
- Link tailored resume generation and resume versions more clearly to target jobs and match reports.
- Improve Applications as a lightweight job-search CRM by surfacing resume version, follow-up health, next reminder, and outcome state.
- Make AI task results more result-oriented by routing completed tasks to the exact relevant page/section.
- Reduce button clutter by emphasizing one primary next action per card/section and demoting utility/destructive actions.
- Add product-level tests that verify the dashboard, jobs, resume, AI tasks, and applications surfaces expose the connected workflow.

## Capabilities

### New Capabilities

- `careerpilot-core-workflow`: Covers the end-to-end job-seeking workflow across dashboard guidance, opportunity management, match reports, tailored resumes, applications, follow-ups, and result navigation.

### Modified Capabilities

None.

## Impact

- Frontend: `frontend/src/main.jsx` and `frontend/src/styles.css` for dashboard cards, job cards, match report display, resume version linking, application rows, and AI task result navigation.
- Tests: `tests/test_frontend_static.py` for workflow copy, target actions, result anchors, and removal of cluttered duplicate actions.
- Backend/API: no required endpoint or database changes; use existing jobs, resumes, versions, match reports, applications, followups, and AI task state.
- UX: desktop Web only; no mobile-specific work.
