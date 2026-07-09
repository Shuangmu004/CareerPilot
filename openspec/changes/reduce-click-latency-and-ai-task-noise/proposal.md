## Why

Users perceive normal clicks as delayed because many actions trigger a full workspace reload, which fans out into a large set of API calls, config health checks, AI runtime checks, and CORS preflight requests. AI task streaming also reconnects frequently because the SSE endpoint returns after one read, adding background request noise while tasks are running.

This change reduces click latency by making UI refreshes scoped, making GET requests simple in development, and keeping AI task progress streaming stable without polling storms.

## What Changes

- Replace broad post-action `loadAll()` refreshes with scoped refresh helpers for jobs, resumes, strategy, evidence, applications, dashboard, settings, and AI tasks.
- Keep full bootstrap loading for initial app startup only.
- Remove JSON `Content-Type` from GET requests so simple reads do not trigger unnecessary CORS preflight in cross-port development.
- Decouple config health/runtime checks from frequent workspace refreshes; load them only on startup, settings actions, or a low-frequency settings refresh path.
- Change AI task SSE behavior from single-read responses to stable event streams with heartbeat/idle waiting semantics.
- Reduce frontend SSE reconnect noise by avoiding eager `refreshTask()` on every stream close and by using controlled backoff.
- Preserve task tray progress, typewriter effect, result navigation, and disconnect recovery.
- Add tests that prevent future reintroduction of full reloads for common click actions and verify SSE/request behavior contracts.

## Capabilities

### New Capabilities
- `interactive-performance`: Covers responsive click handling, scoped data refresh, lightweight GET requests, and low-noise AI task progress streaming.

### Modified Capabilities

None.

## Impact

- Frontend: `frontend/src/main.jsx`, possibly `frontend/src/styles.css` only if loading states need minor polish.
- Backend: `backend/app/services.py`, `backend/app/main.py`, and Redis runtime helpers if long-poll SSE support requires reusable blocking reads.
- Tests: `tests/test_frontend_static.py`, `tests/test_ai_tasks.py`, and targeted backend service/API tests for SSE event streaming behavior.
- Runtime behavior: fewer requests after ordinary clicks; fewer CORS OPTIONS requests in development; AI task progress remains visible without repeated stream churn.
