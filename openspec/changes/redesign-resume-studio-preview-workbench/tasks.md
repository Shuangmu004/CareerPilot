## 1. Inspect Current Resume Studio

- [x] 1.1 Locate the selected-template Resume Studio render path in `frontend/src/main.jsx`.
- [x] 1.2 Identify current preview, template summary, action buttons, section tabs, and editor component boundaries.
- [x] 1.3 Identify CSS selectors in `frontend/src/styles.css` that affect resume preview alignment, paper scaling, editor panels, and full-page preview.

## 2. Restructure Workbench Markup

- [x] 2.1 Introduce a selected-template workbench wrapper with dedicated `resume-preview-workbench-canvas` and `resume-editor-console` regions.
- [x] 2.2 Move the live A4 preview into the left canvas as the primary region.
- [x] 2.3 Move title, template summary, section tabs, AI/export/save actions, and active section editor into the right console.
- [x] 2.4 Preserve all existing action handlers for save draft, save version, update current version, AI suggestions, full preview, PDF export, and template switching.
- [x] 2.5 Ensure switching resume sections updates only the right console editor while leaving the left live preview visible.

## 3. Restyle Preview And Console

- [x] 3.1 Add desktop grid styles that make the preview canvas visually dominant and the editor console task-focused.
- [x] 3.2 Center the A4 paper horizontally inside the preview canvas with balanced side spacing.
- [x] 3.3 Use a neutral preview canvas background and symmetric padding so no obvious black/empty gutter appears beside the resume.
- [x] 3.4 Keep resume text readable in live preview and full-page preview; avoid lightened or illegibly small preview text.
- [x] 3.5 Remove or replace any negative-margin, absolute-overlap, or z-index positioning used to pull the preview over neighboring controls.
- [x] 3.6 Make the right editor console scroll internally when needed without shifting or covering the left preview.
- [x] 3.7 Preserve existing immersive dark styling and custom scrollbar treatment.

## 4. Static Tests

- [x] 4.1 Add tests in `tests/test_frontend_static.py` for the new workbench region class names.
- [x] 4.2 Add tests that verify preview canvas centering classes/styles exist.
- [x] 4.3 Add tests that verify Resume Studio controls are grouped in the editor console.
- [x] 4.4 Add a regression test that the new preview workbench does not use negative-margin overlap for the preview panel.
- [x] 4.5 Keep existing template gallery and resume editor static tests passing.

## 5. Verification

- [x] 5.1 Run `backend/.venv/bin/pytest tests/test_frontend_static.py -q`.
- [x] 5.2 Run `cd frontend && npm run build`.
- [x] 5.3 Start the frontend dev server if needed and capture/check a 1440px desktop view of Resume Studio.
- [x] 5.4 Verify visually that the resume is centered in the left preview canvas, there is no obvious one-sided blank/black area, and no panel overlaps another panel.
