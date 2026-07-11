## Context

CareerPilot already has two streaming paths:

- Global AI tasks use `/api/ai-tasks/{task_id}/events` with `EventSource`, task stages, token events, reconnection handling, and a floating task tray.
- Strategy reports and interview prep packs use page-local streaming endpoints via `fetch` stream parsing and a `stream-panel`.

The backend also exposes enough AI runtime metadata for status display. The main gap is product coherence: different pages communicate generation progress differently, and short/non-token tasks can still feel like a static loading button. Resume Studio has a template registry and a `sysu-technical` renderer, but the template needs stronger resume-specific visual hierarchy and cleaner print output.

## Goals / Non-Goals

**Goals:**

- Give every AI action a consistent visible lifecycle: preparing context, queued/calling model, streaming, validating, saving, succeeded, failed, cancelled, and reconnecting when relevant.
- Use one frontend presentation model for both global task cards and page-local AI generation panels.
- Preserve the distinction between process text and saved business results.
- Improve perceived streaming quality even for short tasks by showing staged progress and useful Chinese phase messages.
- Polish the existing `sysu-technical` template into a professional Chinese technical resume layout.
- Keep current save/version/export/template-selection behavior intact.

**Non-Goals:**

- No new AI workflow types.
- No WebSocket migration.
- No full backend event protocol rewrite unless implementation discovers a required state cannot be inferred from current events.
- No backend database migration.
- No new resume template marketplace or drag-and-drop resume builder.
- No change to strict AI output validation.

## Decisions

### 1. Create a shared frontend streaming view model

Introduce a small normalization layer that maps both task SSE events and page-local stream events into a shared UI shape:

- `id`
- `source`: `task` or `page-stream`
- `stage`
- `status`
- `progress`
- `message`
- `delta`
- `elapsed_ms`
- `reconnecting`
- `terminal`
- `resultAction`

The view model should be UI-facing, not a new persistence model. Existing backend payloads remain the source of truth.

Alternative considered: make every backend endpoint emit the exact same event schema first. That is cleaner long-term, but it increases implementation scope and risk. The current backend already has enough state for a frontend normalization layer.

### 2. Build reusable AI presentation components

Create reusable components around the shared model:

- `AiRunTimeline`: compact phase timeline/status strip.
- `AiStreamingText`: typewriter/process text with bounded height and terminal cleanup behavior.
- `AiStreamingSurface`: page-local panel that combines timeline, skeleton, process text, and saved/error states.
- `TaskTray` cards consume the same timeline/text subcomponents in compact mode.

These components should be visually restrained and work-focused. They should not introduce decorative cards or large marketing-style panels.

Alternative considered: continue styling `TaskTray` and `stream-panel` independently. That is faster but preserves the current inconsistency.

### 3. Keep process deltas separate from official results

Process deltas stay labeled as generation progress. A page-local stream only promotes content to official result UI after receiving the saved/terminal success event and refreshing the corresponding list or task result target.

Alternative considered: render streamed JSON or partial output as if it were already final. That would violate the existing strict validation contract and confuse users when validation fails.

### 4. Make short tasks visibly active without fake content

For tasks that do not emit rich token streams, the UI should still show:

- current phase
- progress bar/timeline movement
- latest backend message
- skeleton rows or compact analysis placeholders
- elapsed time when available

The UI must not invent AI output or show fake result text. It can show operational messages such as "正在校验结构化结果" or "正在保存结果".

Alternative considered: force every AI task to stream token-like content. That would complicate backend workers and is unnecessary for structured tasks.

### 5. Polish `sysu-technical` through renderer structure and CSS

Improve the existing technical template without changing the resume data model:

- Stronger identity header with name, target role, contact row, and optional initials/photo placeholder.
- Section titles as compact green rules or title bars with clear spacing.
- Experience entries split into a three-column meta row where appropriate: date, organization/project, role.
- Descriptions, tech stack, and bullets use distinct visual treatment.
- Skills render as a readable inline/compact block, not a visually flat paragraph.
- Print/full preview styles avoid dark UI colors, clipping, and excessive shadows.

Alternative considered: add a brand-new template ID. The user asked to beautify the existing template; keeping `sysu-technical` avoids duplicating renderer logic and preserves selected-template behavior.

### 6. Verify with static and visual checks

Static tests should cover reusable component presence, shared model mapping, class contracts, and preserved endpoint usage. Build verification should remain required. Because this change is visual, implementation should also capture a desktop Resume Studio screenshot after starting the dev server and inspect the selected template view.

Alternative considered: static tests only. That misses visual regressions in resume layout, scroll regions, and text overlap.

## Risks / Trade-offs

- [Risk] The shared streaming model could become a large abstraction. -> Mitigation: keep it as mapping helpers plus small display components; do not move business workflow logic into it.
- [Risk] Page-local stream endpoints and task SSE events have slightly different semantics. -> Mitigation: normalize only fields the UI needs and keep source-specific handlers for result refresh.
- [Risk] More visible progress states can create noise. -> Mitigation: use compact timeline density, show detailed text only in the active page panel or expanded tray card, and keep terminal cards concise.
- [Risk] Technical resume visual changes may affect PDF export. -> Mitigation: keep markup A4-friendly, preserve `.paper` conventions, and verify full preview/export-related static contracts.
- [Risk] Chinese text may wrap poorly in dense resume rows. -> Mitigation: use CSS wrapping, stable grid tracks, and avoid negative letter spacing or viewport-scaled text.

## Migration Plan

1. Add tests for the shared streaming view model and reusable UI class/component contracts.
2. Refactor task tray display to use shared streaming timeline/text components while preserving existing `EventSource` behavior.
3. Refactor page-local strategy/interview stream panels to use `AiStreamingSurface`.
4. Connect resume suggestions and other task-backed AI actions to the same staged presentation where they surface in Resume Studio.
5. Polish `TechnicalResumePreview` markup and CSS.
6. Run frontend static tests and frontend build.
7. Start the dev server and visually verify the AI stream surfaces and Resume Studio technical template at desktop width.

Rollback strategy: keep backend endpoints unchanged and preserve existing event handlers while refactoring display components. If the new shared surface causes issues, individual pages can temporarily fall back to the previous `stream-panel` or task card display without data migration.

## Open Questions

- Should the collapsed task tray show only running count, or also a subtle live stage label for the most recent running task?
- Should page-local stream panels persist the last process transcript after success, or collapse it once the saved result appears?
