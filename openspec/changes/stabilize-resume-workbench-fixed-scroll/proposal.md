## Why

The redesigned Resume Studio preview-first workbench still has a layout stability problem: the left A4 preview can change height based on paper content, while the right panel can either end too early or stretch the preview unintentionally. The editor also still exposes too many global actions inside the right column, which distracts from the actual visual editing task.

## What Changes

- Fix the selected-template Resume Studio workbench height so the left preview window remains stable instead of being stretched by the right editor or by resume paper content.
- Make the left preview and right editor column share the same fixed workbench height, with each side scrolling internally when content exceeds that height.
- Move global actions out of the right editor column into a compact top toolbar.
- Keep the right column focused on visual structured editing only: section tabs, active section form, and edit-specific controls.
- Move template identity, template switching, target job selection, save/export, AI suggestion, and destructive/utility actions out of the main right editor body.
- Demote destructive/utility actions such as cleanup and delete into a less prominent "more" action area instead of keeping them as primary visible controls.
- Increase textarea heights for project descriptions, experience descriptions, bullet points, skills, and other long-form fields so users can write comfortably.
- Preserve existing handlers, backend APIs, template selection, save/version/export behavior, AI task creation, full preview, and desktop-only scope.
- Add static tests for fixed workbench height classes, internal scrolling, toolbar relocation, right-editor focus, and larger long-text inputs.

## Capabilities

### New Capabilities

- `resume-workbench-fixed-scroll`: Covers fixed-height Resume Studio workbench behavior, internal preview/editor scrolling, toolbar relocation, and long-form editor ergonomics.

### Modified Capabilities

None.

## Impact

- Frontend: `frontend/src/main.jsx` to reorganize Resume Studio toolbar/control placement and simplify the right editor column.
- Styling: `frontend/src/styles.css` to define fixed workbench height, independent column scroll containers, right-editor-only layout, and larger textareas.
- Tests: `tests/test_frontend_static.py` to verify the layout contract and prevent regressions to content-driven column stretching.
- Backend/API: no changes.
