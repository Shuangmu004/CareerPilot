## 1. Template Registry And Draft Normalization

- [x] 1.1 Add a `RESUME_TEMPLATES` registry with `sysu-technical` first/recommended and `classic-sidebar` retained as the existing template.
- [x] 1.2 Add helper functions to resolve selected template ID and fallback safely when older resumes lack `template_settings.template_id`.
- [x] 1.3 Add draft normalization helpers for missing `basic.links`, `skills`, `education`, `internships`, `experience`, `projects`, `additional_experience`, section visibility, section order, accent, and density.
- [x] 1.4 Ensure save draft, save version, update version, and export paths use normalized `content` and preserve selected `template_settings.template_id`.

## 2. Template Gallery UI

- [x] 2.1 Add template gallery state to `ResumeStudio`, including initial gallery display when no template is selected and a change-template action from the editor.
- [x] 2.2 Build template gallery cards with mini A4 previews, template names, descriptions, tags, recommended badge, keyboard-accessible selection, and dark immersive styling.
- [x] 2.3 Put the PDF-inspired Chinese technical template first and mark it as recommended.
- [x] 2.4 Keep the existing editor workflow visible immediately after selecting a template without changing tabs or introducing React Router.

## 3. Structured Multi-Section Editor

- [x] 3.1 Replace the single first-experience and first-project textareas with reusable section editor components.
- [x] 3.2 Implement editable internship entries with date, organization, role, description, and bullets.
- [x] 3.3 Implement editable work experience entries with date, company, role, description, and bullets.
- [x] 3.4 Implement editable project entries with date, project name, role, description, tech stack, and bullets.
- [x] 3.5 Implement editable education and additional experience sections.
- [x] 3.6 Add per-section visibility toggles that hide sections from preview without deleting draft content.
- [x] 3.7 Add add, delete, and move up/down controls for repeated entries.
- [x] 3.8 Keep skills editing available and compatible with existing comma-separated skill data.

## 4. Template Preview Rendering

- [x] 4.1 Split `ResumePreview` into a template dispatcher plus `ClassicSidebarResumePreview` and `TechnicalResumePreview` renderers.
- [x] 4.2 Preserve the existing two-column layout under `classic-sidebar`.
- [x] 4.3 Implement the PDF-inspired one-column technical renderer with compact green section headings, top identity block, no right-top school brand block, and support for internship/work/project/education/skills/additional sections.
- [x] 4.4 Ensure full-page preview uses the selected template and maintains readable dark text on white paper.
- [x] 4.5 Ensure missing or empty sections render semantic empty/omitted states without crashing.

## 5. Multi-Page Preview Support

- [x] 5.1 Change overflow status copy from one-page compression guidance to estimated page count and multi-page support.
- [x] 5.2 Ensure preview containers scroll vertically when content exceeds one A4 page.
- [x] 5.3 Ensure the paper/template CSS uses `min-height` and does not clip extra content.
- [x] 5.4 Ensure full-page preview can show multi-page content without horizontal overflow or unreadable light text.

## 6. Styling And UX Polish

- [x] 6.1 Add dense desktop template gallery styling consistent with the existing immersive dark product style.
- [x] 6.2 Add compact section editor styling that avoids piling all controls into one row.
- [x] 6.3 Add stable hover/focus states for template cards and section controls without brown hover colors.
- [x] 6.4 Respect `prefers-reduced-motion` for any template card or preview transitions.

## 7. Static Tests And Build

- [x] 7.1 Add static tests for `RESUME_TEMPLATES`, `sysu-technical`, `classic-sidebar`, and first/recommended template ordering.
- [x] 7.2 Add static tests for template gallery classes, select handlers, and change-template behavior.
- [x] 7.3 Add static tests for `TechnicalResumePreview`, `ClassicSidebarResumePreview`, and selected-template dispatch.
- [x] 7.4 Add static tests for internship/work/project/additional experience section editor controls.
- [x] 7.5 Add static tests for multi-page/page-count copy and preview CSS not clipping extra page content.
- [x] 7.6 Run `backend/.venv/bin/pytest tests/test_frontend_static.py -q`.
- [x] 7.7 Run `cd frontend && npm run build`.
