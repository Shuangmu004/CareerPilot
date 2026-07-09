## 1. Workflow Model

- [x] 1.1 Inspect existing job, resume version, match report, application, follow-up, and AI task state shapes in `frontend/src/main.jsx`.
- [x] 1.2 Add small frontend helpers to derive job workflow state from existing data.
- [x] 1.3 Add helpers for next action labels, target tabs, and result anchors.
- [x] 1.4 Ensure helpers tolerate missing or empty data without throwing.

## 2. Dashboard Action Cockpit

- [x] 2.1 Add a prioritized "今日行动" or equivalent action cockpit on Dashboard.
- [x] 2.2 Surface actions for jobs missing match reports.
- [x] 2.3 Surface actions for high-value jobs missing tailored resume versions.
- [x] 2.4 Surface actions for applications needing follow-up.
- [x] 2.5 Wire each action to the relevant page and anchor using existing navigation.

## 3. Jobs Opportunity Management

- [x] 3.1 Add readiness/status indicators to each job row/card.
- [x] 3.2 Show whether match report, tailored resume, application, and follow-up states exist.
- [x] 3.3 Replace competing primary actions with one derived next action.
- [x] 3.4 Preserve existing create match report, tailored resume, archive, restore, and application navigation behavior.

## 4. Match Report Decision Summary

- [x] 4.1 Add a compact decision summary section to match report display.
- [x] 4.2 Show recommendation/match level when available.
- [x] 4.3 Surface strengths, gaps, resume changes, and next action from existing report data.
- [x] 4.4 Keep detailed report content accessible below the summary.

## 5. Resume And Application Linking

- [x] 5.1 Show target job context for resume versions when available.
- [x] 5.2 Add navigation from job workflow to relevant resume version/result section.
- [x] 5.3 Enhance application rows with linked job, resume context when available, follow-up health, and next action.
- [x] 5.4 Preserve existing application status filtering and actions.

## 6. AI Task Result Navigation

- [x] 6.1 Review current AI task tray result routing.
- [x] 6.2 Ensure completed match report tasks route to the matching report result section.
- [x] 6.3 Ensure completed resume suggestion tasks route to resume suggestions/result section.
- [x] 6.4 Use one primary "查看结果" action instead of duplicate open/result actions.

## 7. Static Tests

- [x] 7.1 Add tests for workflow helper names and next-action copy.
- [x] 7.2 Add tests for Dashboard action cockpit copy/classes.
- [x] 7.3 Add tests for job readiness indicators and derived primary action copy.
- [x] 7.4 Add tests for match report decision summary copy/classes.
- [x] 7.5 Add tests for application CRM fields and AI task result routing copy.

## 8. Verification

- [x] 8.1 Run `backend/.venv/bin/pytest tests/test_frontend_static.py -q`.
- [x] 8.2 Run `cd frontend && npm run build`.
- [x] 8.3 Check a desktop Dashboard and Jobs view manually or with screenshot if local data allows.
- [x] 8.4 Verify no page introduces new backend API requirements.
