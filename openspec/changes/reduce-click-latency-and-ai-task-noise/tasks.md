## 1. Frontend Request Baseline

- [x] 1.1 Update the shared `request()` helper so GET requests without a body do not send `Content-Type: application/json`.
- [x] 1.2 Preserve JSON `Content-Type` for write requests with JSON bodies and for existing stream POST requests.
- [x] 1.3 Add static tests that verify simple GET requests avoid JSON content type while write requests keep it.

## 2. Scoped Data Refresh

- [x] 2.1 Rename or document the current full loader as startup/bootstrap-only behavior.
- [x] 2.2 Add scoped refresh helpers for jobs, resumes, applications, strategy, evidence, dashboard, runtime health, and AI tasks.
- [x] 2.3 Replace post-action `reload()` calls in Jobs with the narrowest relevant refresh helper.
- [x] 2.4 Replace post-action `reload()` calls in Resume Studio with the narrowest relevant refresh helper.
- [x] 2.5 Replace post-action `reload()` calls in Applications with the narrowest relevant refresh helper.
- [x] 2.6 Replace post-action `reload()` calls in Strategy with the narrowest relevant refresh helper.
- [x] 2.7 Replace post-action `reload()` calls in Evidence with the narrowest relevant refresh helper.
- [x] 2.8 Keep Settings runtime actions refreshing config status and config health, but remove those calls from ordinary business refresh paths.
- [x] 2.9 Update AI task "查看结果" handling so it refreshes only the target page data before scrolling to the target result section.

## 3. Stable AI Task SSE Backend

- [x] 3.1 Extend Redis/runtime event reading to support waiting for new task events after a known event id.
- [x] 3.2 Update `stream_ai_task_events()` to send an initial snapshot and then keep the SSE connection open while the task is non-terminal.
- [x] 3.3 Add heartbeat or comment frames during idle periods so clients do not treat quiet running tasks as disconnected.
- [x] 3.4 Close the stream after terminal task events are emitted, and enforce a bounded maximum idle lifetime for abnormal cases.
- [x] 3.5 Add backend tests for running-task idle streaming, terminal close behavior, and `after`/`Last-Event-ID` resume behavior.

## 4. Low-Noise AI Task Frontend

- [x] 4.1 Update EventSource error handling to use controlled backoff instead of immediate `refreshTask()` on every stream error.
- [x] 4.2 Ensure offline stream errors mark the task as reconnecting/offline without aggressive refresh loops.
- [x] 4.3 Ensure terminal tasks do not open or reopen EventSource connections.
- [x] 4.4 Preserve typewriter output, progress updates, task tray state, and result navigation after the SSE changes.
- [x] 4.5 Add static tests that guard against immediate refresh-on-every-stream-error behavior.

## 5. Verification

- [x] 5.1 Add or update frontend static tests proving common click handlers do not call the startup full loader.
- [x] 5.2 Run `backend/.venv/bin/pytest tests/test_ai_tasks.py tests/test_services.py tests/test_frontend_static.py -q`.
- [x] 5.3 Run `cd frontend && npm run build`.
- [x] 5.4 Restart API and AI worker after backend changes.
- [x] 5.5 Verify `/api/config/health` reports Postgres, Redis, AI, and worker healthy after restart.
