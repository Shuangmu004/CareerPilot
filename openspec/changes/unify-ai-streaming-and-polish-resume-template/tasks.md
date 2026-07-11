## 1. Test Baseline

- [ ] 1.1 Add frontend static tests for shared AI streaming model/helper names and lifecycle stage mapping.
- [ ] 1.2 Add frontend static tests that task tray cards and page-local stream panels use shared AI streaming presentation primitives.
- [ ] 1.3 Add frontend static tests for process text staying separate from saved/terminal results.
- [ ] 1.4 Add frontend static tests for polished `sysu-technical` markup classes and preserved template fallback behavior.
- [ ] 1.5 Add CSS contract tests for AI timeline/text/surface styles and technical resume print-friendly styles.

## 2. Shared AI Streaming Model

- [ ] 2.1 Add a frontend normalization helper that maps AI task records/events into a shared AI run view model.
- [ ] 2.2 Add a frontend normalization helper that maps page-local stream events into the same AI run view model.
- [ ] 2.3 Define a single stage label/progress mapping for preparing, queued, calling model, streaming, validating, saving, succeeded, failed, cancelled, and reconnecting states.
- [ ] 2.4 Preserve existing `EventSource` last-event-id and retry/backoff behavior while routing display state through the shared model.

## 3. Reusable AI Streaming Components

- [ ] 3.1 Add `AiRunTimeline` for compact lifecycle display.
- [ ] 3.2 Add `AiStreamingText` for bounded typewriter/process text display.
- [ ] 3.3 Add `AiStreamingSurface` for page-local generation panels with timeline, skeleton, process text, error, and saved states.
- [ ] 3.4 Update `TaskTray` task cards to consume the shared timeline and streaming text components in compact mode.
- [ ] 3.5 Update page-local strategy report and interview prep streaming panels to use `AiStreamingSurface`.
- [ ] 3.6 Update Resume Studio resume-suggestion UI state to use the same lifecycle language when task-backed AI work starts.

## 4. Streaming UX Polish

- [ ] 4.1 Improve task tray running, reconnecting, failed, succeeded, and cancelled visual states without increasing card height unpredictably.
- [ ] 4.2 Add concise Chinese phase messages for short or non-token AI tasks without inventing final AI output.
- [ ] 4.3 Ensure terminal events stop active typewriter animation and expose the correct result action.
- [ ] 4.4 Ensure page-local streams collapse or clearly mark process transcript after saved result refresh.

## 5. Technical Resume Template Polish

- [ ] 5.1 Refine `TechnicalResumePreview` header markup for name, role, contact, and identity/avatar treatment.
- [ ] 5.2 Refine technical section title markup to support compact rule/title-bar styling.
- [ ] 5.3 Refine technical entry markup to separate date/title/role metadata, description, tech stack, and bullets.
- [ ] 5.4 Improve technical skills rendering for readable compact inline presentation.
- [ ] 5.5 Update CSS for A4-friendly spacing, wrapping, section hierarchy, bullet indentation, and print/full-preview readability.
- [ ] 5.6 Preserve classic sidebar template rendering and template selection behavior.

## 6. Verification

- [ ] 6.1 Run `backend/.venv/bin/pytest tests/test_frontend_static.py -q` or the Windows equivalent for the local venv.
- [ ] 6.2 Run `cd frontend && npm run build`.
- [ ] 6.3 Start the frontend dev server and inspect a desktop AI streaming flow.
- [ ] 6.4 Inspect Resume Studio with the `sysu-technical` template at desktop width and verify no text overlap, clipped paper content, or broken scroll behavior.
- [ ] 6.5 Update this task list checkboxes as tasks are completed during implementation.
