## Context

Resume Studio already has a template gallery, a PDF-inspired Chinese technical template, structured section editors, live preview, full-page preview, version actions, AI actions, and PDF export. The selected-template editing surface is now the weak point: controls and preview compete for space, the preview can look like it is floating inside an uneven dark area, and previous attempts to move the preview upward risked overlap with neighboring panels.

This change keeps the desktop app shell and backend contract unchanged. It only redesigns the selected-template Resume Studio workbench after a template has been chosen.

## Goals / Non-Goals

**Goals:**

- Make the live A4 preview the primary visual surface on the left side of Resume Studio.
- Keep the resume page visually centered inside its preview canvas with no obvious unused dark gutter on one side.
- Keep A4 content readable; do not solve layout by making the resume text tiny.
- Move template details, section navigation, edit forms, save/export, and AI actions into a right-side control console.
- Ensure the preview canvas and control console do not overlap at 1440px desktop width.
- Preserve current template gallery, template selection, resume state, save/export/version APIs, and hash navigation.
- Keep the design desktop-only.

**Non-Goals:**

- No mobile layout.
- No React Router migration.
- No backend schema or endpoint changes.
- No new resume template renderer beyond reorganizing the workbench around existing renderers.
- No drag-and-drop page builder.
- No AI generation behavior changes.

## Decisions

### 1. Use a two-zone workbench: preview canvas left, control console right

The selected-template editor should render a workbench container with two direct zones:

- `resume-preview-workbench-canvas`: the left primary area containing the preview panel and A4 page.
- `resume-editor-console`: the right control area containing the page title, template summary, section tabs, editor form, and actions.

The left side should be the larger or visually dominant area. The right side should be dense and task-focused.

Rationale: The user evaluates edits by looking at the resume. Making preview the primary zone matches that workflow and removes the need to force the preview above other panels.

Alternative considered: Keep editor left and preview right, then make preview sticky and taller. This caused awkward vertical competition and encouraged negative-margin positioning.

### 2. Center the A4 page inside a neutral canvas

The preview canvas should use normal layout primitives such as grid/flex centering:

- horizontal centering with `justify-items: center` or equivalent
- vertical alignment that keeps the page visually balanced near the top-middle without leaving a black strip on the left
- symmetric canvas padding
- neutral canvas background that reads as a work surface, not a black empty area

The A4 paper should be centered relative to the canvas, not relative to a nested card with uneven header/action spacing. If the preview must scale to fit, scaling must be applied consistently around the centered paper and must not make the resume text lighter or illegible.

Rationale: The specific complaint is not only scroll; it is that the resume does not feel centered and blank space makes the page look broken.

Alternative considered: Increase preview width only. Width alone does not fix visual imbalance if the paper is still aligned to the start of an uneven container.

### 3. Right console owns all non-preview controls

The following controls should live in the right console:

- Resume Studio heading and short context line
- AI suggestion and export actions
- save draft/version/update actions
- current template summary and "更换模板"
- section tabs for personal info, education, internships, work, projects, skills, and template settings
- current section editor

The right console may scroll internally when forms are long. The left preview should remain stable while the user edits.

Rationale: Grouping controls avoids scattering buttons around the preview and keeps the visual hierarchy clear.

Alternative considered: Put global actions in a full-width topbar above both columns. This costs vertical room, pushes the preview down, and reintroduces the empty-space problem.

### 4. Do not use overlap tricks

The implementation must not rely on negative margins, absolute positioning, or z-index to pull the preview over other sections. Sticky behavior is acceptable only when the sticky element remains inside its own grid column and does not cover the right console or app shell.

Rationale: The user explicitly called out that moving one box requires other boxes to be changed so nothing is hidden. A structural layout is safer than visual offset patches.

Alternative considered: Keep the old structure and add `margin-top: -Npx`. That is fragile and hard to maintain across viewport heights.

### 5. Preserve template and editing behavior

This change reorganizes the workbench, not the data model. Existing normalization, template selection, section editing, multi-page preview, version actions, AI actions, and export functions should continue to work. Missing data should still use semantic empty states.

Rationale: The current functional scope is already broad; changing persistence or generation behavior would increase risk without improving the requested layout.

Alternative considered: Rebuild Resume Studio as separate pages. That would require navigation changes and delay the visual cleanup.

## Risks / Trade-offs

- [Risk] The left preview may need moderate scaling on smaller desktop heights. → Mitigation: use a readable minimum scale and provide scrolling inside the canvas only when the content truly exceeds available height.
- [Risk] Right-side controls can become dense. → Mitigation: keep one active section editor visible at a time and move section switching to compact tabs.
- [Risk] Existing CSS for `.paper`, preview cards, or global panels may leak into the new workbench. → Mitigation: introduce workbench-specific classes and regression tests for the expected class names.
- [Risk] Full-page preview and inline preview could diverge. → Mitigation: keep renderer components shared; only change the surrounding workbench chrome.
- [Risk] Static tests cannot prove visual centering fully. → Mitigation: combine class/style tests with a required 1440px screenshot verification during implementation.
