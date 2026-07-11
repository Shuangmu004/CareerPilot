## Why

CareerPilot already has SSE-backed AI task streams, page-level streaming endpoints, and a resume template registry, but the user experience still feels fragmented: some AI work appears as a tray task, some appears as page-local text, and some still feels like a generic loading state. Resume Studio also has a technical template renderer, but the current output is functional rather than polished enough to feel like a finished Chinese technical resume.

This change unifies the visible AI streaming experience across global tasks and page-local generation, while improving the existing `sysu-technical` resume template's typography, hierarchy, and PDF-readiness.

## What Changes

- Introduce a shared frontend streaming presentation model for AI work, covering stage timeline, progress, token/typewriter output, reconnecting state, terminal states, and result actions.
- Reuse that presentation model in both the global AI task tray and page-local streaming panels for strategy reports, interview prep packs, and resume-related AI work.
- Make non-token or short AI tasks still feel active through staged progress, readable phase messages, and skeleton/preview states instead of plain button loading.
- Preserve existing backend SSE contracts where possible; add only minimal metadata mapping if a frontend state cannot be derived from existing events.
- Improve the `sysu-technical` resume template visual design with stronger header composition, section hierarchy, compact entry structure, cleaner bullet treatment, and print/PDF-friendly spacing.
- Keep the existing template registry, multi-page preview, fixed Resume Studio workbench, save/version/export flows, and classic sidebar template behavior intact.

## Capabilities

### New Capabilities
- `unified-ai-streaming-experience`: Covers the user-visible AI streaming surface shared by global task tray cards and page-local generation panels.
- `polished-technical-resume-template`: Covers the visual and layout quality requirements for the existing `sysu-technical` resume template.

### Modified Capabilities

No existing main specs are present under `openspec/specs/`, so this change introduces new delta specs in the change directory. It builds on prior completed changes for AI streaming and resume template gallery behavior without changing their formal main specs.

## Impact

- Frontend React: `frontend/src/main.jsx` task tray, stream request handling, page-local AI generation panels, `ResumePreview`, and `TechnicalResumePreview`.
- Frontend CSS: `frontend/src/styles.css` styles for task cards, typewriter/stream panels, AI status/timeline states, and technical resume print layout.
- Tests: `tests/test_frontend_static.py` for component reuse, stream state copy/classes, template markup/classes, and CSS contracts. Existing backend SSE tests should continue passing.
- Backend: expected to remain mostly unchanged; only minimal event metadata normalization should be considered if current frontend cannot infer a required stage or terminal state.
