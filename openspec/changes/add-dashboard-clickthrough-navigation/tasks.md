## 1. Test Coverage

- [x] 1.1 Add frontend static tests for Dashboard clickthrough handlers, new focus view components, clickthrough CSS classes, and new hash entries.
- [x] 1.2 Run `backend/.venv/bin/pytest tests/test_frontend_static.py -q` and confirm the new tests fail before implementation.

## 2. Navigation State

- [x] 2.1 Extend `TAB_HASH` and `TAB_TO_HASH` with action, job, and pipeline focus hash entries.
- [x] 2.2 Add clickthrough selection state for selected action id, selected job id, and selected application status.
- [x] 2.3 Add navigation helper functions for Dashboard clickthrough targets: action detail, job focus, pipeline focus, Jobs, Resume Studio, Applications, Strategy, and Evidence.

## 3. Dashboard Clickthrough Targets

- [x] 3.1 Make Dashboard metric cards clickable and route each metric to the relevant page or focus view.
- [x] 3.2 Make priority signal and advisor rail clickable and route to the most relevant action or Strategy page.
- [x] 3.3 Make next-action items open an action focus view instead of only selecting inline detail.
- [x] 3.4 Make recent job rows open a job focus view.
- [x] 3.5 Make pipeline status rows open a pipeline focus view filtered by status.
- [x] 3.6 Make follow-up reminders route to the relevant action or Applications context when possible.

## 4. New Focus Views

- [x] 4.1 Implement `ActionFocus` with associated job, company, status, follow-up date, deterministic guidance, and links back to relevant workflow pages.
- [x] 4.2 Implement `JobFocus` with selected job information, analysis status, related match report if available, and actions to continue in Jobs or Resume Studio.
- [x] 4.3 Implement `PipelineFocus` with selected status, matching application rows, status totals, and actions to continue in Applications.
- [x] 4.4 Add grounded empty states for missing linked data in each focus view.

## 5. Interaction Styling

- [x] 5.1 Add immersive `clickthrough-card`, `clickthrough-row`, `clickthrough-target`, and focus-view styles.
- [x] 5.2 Ensure all clickthrough targets have visible hover and keyboard focus states.
- [x] 5.3 Ensure clickthrough targets use buttons or equivalent keyboard-accessible semantics.
- [x] 5.4 Preserve `prefers-reduced-motion` behavior for clickthrough animations.

## 6. Verification

- [x] 6.1 Run `backend/.venv/bin/pytest tests/test_frontend_static.py -q` and confirm all tests pass.
- [x] 6.2 Run `cd frontend && npm run build` and confirm Vite build passes.
- [x] 6.3 Start or reuse local frontend/backend services.
- [x] 6.4 Capture a 1440px Dashboard screenshot and verify clickthrough affordances are visible.
- [x] 6.5 Capture a 1440px focus-view screenshot and verify the new page/view renders without text overlap or obvious horizontal overflow.

## 7. Second-Round Navigation Refactor

- [x] 7.1 Update `design.md` to document expandable secondary navigation and semantic Dashboard clickthrough destinations.
- [x] 7.2 Add failing static tests for secondary navigation classes, new hash entries, new Focus components, and distinct Dashboard handlers.
- [x] 7.3 Implement `NAV_ITEMS` with parent/child navigation, expandable parent state, parent and child active highlighting, and auto-expansion on Dashboard clickthrough.
- [x] 7.4 Add `SignalFocus`, `AdvisorFocus`, and `FollowUpFocus` views backed only by existing dashboard, job, application, and match-report state.
- [x] 7.5 Update Dashboard click mappings so all 11 clickable regions route to the required semantic destinations.
- [x] 7.6 Add immersive secondary navigation and new Focus page styles.
- [x] 7.7 Run `backend/.venv/bin/pytest tests/test_frontend_static.py -q` and confirm all tests pass.
- [x] 7.8 Run `cd frontend && npm run build` and confirm Vite build passes.
- [x] 7.9 Capture 1440px screenshots for Dashboard and at least two new Focus pages, verifying no text overlap or horizontal overflow.
