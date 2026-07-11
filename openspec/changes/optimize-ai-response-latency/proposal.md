## Why

CareerPilot already has AI tasks, SSE events, worker processing, exact cache, and runtime observability, but users still experience AI actions as slow because many workflows wait for long provider calls, large structured outputs, and serial context preparation. The product should adopt the standard large-product pattern: immediate page-local feedback, async task continuation, exact caching, parallel context preparation, model routing, pre-generation, output staging, and context trimming.

## What Changes

- Add a latency-oriented AI pipeline that separates fast acknowledgement, context preparation, model call, validation, saving, and result delivery.
- Keep backend AI tasks and SSE as the durable runtime mechanism, but present progress primarily inside the page where the user triggered the action.
- Expand exact-cache usage beyond final AI outputs to reusable intermediate artifacts such as JD analysis, resume summaries, selected evidence packets, and prompt context snapshots.
- Add parallel context preparation for workflows that currently gather job, resume, evidence, application, and report inputs serially.
- Introduce model routing so cheap/fast steps can use smaller or deterministic processors while larger models are reserved for final reasoning and high-value generation.
- Add pre-generation hooks for likely next actions, such as preparing JD summaries when opening a job or resume summaries when selecting a resume version.
- Stage long outputs so the user sees a fast first result, then optional detail generation or background completion.
- Add stricter context budgets and selection rules to avoid sending all available user data when only a few relevant snippets are needed.
- Preserve strict structured validation, traceable `AiCallRecord` metadata, and AI-only production constraints.

## Capabilities

### New Capabilities
- `ai-latency-optimized-pipeline`: Covers fast acknowledgement, async continuation, exact/intermediate cache, parallel preparation, model routing, pre-generation, staged output, and context budget behavior for AI workflows.
- `page-local-ai-response-experience`: Covers page-local AI progress and result surfaces that replace the need for a global task tray as the primary user-facing experience.

### Modified Capabilities

No main specs are currently present under `openspec/specs/`, so this change introduces new delta specs in this change directory. It builds on previous changes for AI tasks, Redis runtime, exact cache, SSE streaming, and frontend streaming experience.

## Impact

- Backend services: `backend/app/services.py`, `backend/app/task_worker.py`, `backend/app/ai_engine.py`, `backend/app/ai_cache.py`, Redis runtime helpers, and AI call metadata.
- Backend API: existing task and result endpoints should remain compatible; optional additions may expose pre-generation status, intermediate cache state, or page-local current-run summaries.
- Frontend: page-local AI generation surfaces in Jobs, Resume Studio, Strategy, Evidence, and Settings/runtime pages; global task tray should no longer be the primary AI progress layout.
- Tests: backend service/task tests for cache keys, staged outputs, model routing, parallel preparation, and context budgets; frontend static tests for page-local progress surfaces and removal or de-emphasis of global task tray UI.
- Runtime operations: AI latency metrics should distinguish first acknowledgement, first useful page event, first token/process delta, validation time, save time, and total completion time.
