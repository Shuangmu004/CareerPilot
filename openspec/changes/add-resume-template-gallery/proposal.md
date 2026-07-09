## Why

The resume studio currently behaves like a single fixed template editor: users cannot choose from multiple resume layouts, cannot add the new PDF-inspired one-column template, and can only edit a small subset of resume sections. This blocks the next step of turning Resume Studio into a real template-driven resume builder.

## What Changes

- Add a resume template gallery as the first step of Resume Studio, showing multiple selectable templates before editing.
- Add the new PDF-inspired Chinese technical resume template as the first/recommended template option.
- Keep the existing editing workflow after a template is selected: structured editing, live A4 preview, full-page preview, version saving, AI suggestions, and PDF export.
- Extend structured editing so users can add, edit, delete, reorder, and choose visibility for work experience, internship experience, project experience, skills, education, and basic information.
- Support multiple experience groups instead of only editing `experience.0.bullets.0` and `projects.0.bullets.0`.
- Allow resumes to exceed one page when users add enough content; show page count and overflow guidance without forcing compression back to one page.
- Persist selected template identity and template settings in existing resume/template version data without adding new backend APIs.
- Add tests that verify template gallery entry, first-position PDF-inspired template, multi-section editing controls, selected-template preview rendering, and multi-page support.

## Capabilities

### New Capabilities

- `resume-template-gallery`: Covers template selection, template-specific rendering, structured multi-section resume editing, and multi-page preview behavior.

### Modified Capabilities

None.

## Impact

- Frontend: `frontend/src/main.jsx` and `frontend/src/styles.css` for Resume Studio UI, template registry, editor controls, preview rendering, and full-page preview behavior.
- Tests: `tests/test_frontend_static.py` for template gallery, template registry, section controls, preview classes, and multi-page/overflow copy.
- Data model usage: continue using existing `resume.content` and `template_settings`; add compatible frontend-only keys such as `template_settings.template_id` and section visibility/order data when absent.
- Backend/API: no new endpoints required.
- UX: desktop Web only; no mobile-specific layout work in this change.
