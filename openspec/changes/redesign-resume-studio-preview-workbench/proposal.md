## Why

Resume Studio has accumulated template selection, structured editing, live preview, AI actions, and version controls in one crowded surface. The current layout makes the A4 preview feel secondary, leaves visible blank/dark space around the resume, and forces users to scroll or hunt through controls when they mainly need to inspect the resume while editing.

## What Changes

- Redesign Resume Studio as a desktop workbench with the live A4 resume preview as the primary left-side canvas.
- Move editing controls, template metadata, section tabs, save/export actions, and AI actions into a right-side control console.
- Center the resume page inside the preview canvas and remove obvious empty side gutters or black-looking unused areas.
- Keep the A4 preview live, readable, and aligned with the resume page instead of shrinking text to solve layout problems.
- Keep the existing template gallery and selected template behavior from `add-resume-template-gallery`, but make the selected-template workbench cleaner after entry.
- Ensure no panel overlaps another panel; layout must use normal grid/flex structure rather than negative-margin floating that can cover controls.
- Preserve desktop Web scope, existing React state architecture, hash navigation, save/export/version actions, and existing backend APIs.
- Add static tests for the new workbench structure, preview canvas classes, centered preview behavior, and editor control grouping.

## Capabilities

### New Capabilities

- `resume-studio-preview-workbench`: Covers the selected-template Resume Studio workbench layout, live preview canvas behavior, right-side editing console, and desktop visual acceptance criteria.

### Modified Capabilities

None.

## Impact

- Frontend: `frontend/src/main.jsx` for Resume Studio layout composition, preview/editor ordering, and control grouping.
- Styling: `frontend/src/styles.css` for the two-column desktop workbench, centered preview canvas, no-overlap panel behavior, readable A4 preview, and scrollbar treatment.
- Tests: `tests/test_frontend_static.py` for workbench classes, control grouping, centered preview requirements, and regression checks that preview is not implemented via negative overlap.
- OpenSpec: New change artifacts under `openspec/changes/redesign-resume-studio-preview-workbench/`.
- Backend/API: no new endpoints, no database migration, no router migration.
