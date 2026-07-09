## Context

Resume Studio is currently a single-template editor. `ResumePreview` renders one two-column A4 layout, and the editor exposes only a limited subset of `resume.content`: basic name/role, summary, the first experience bullet list, the first project bullet list, skills, accent color, and density. The existing preview can detect overflow but treats exceeding one page as something to compress rather than as a supported output state.

The requested change turns Resume Studio into a template-driven desktop Web builder. Users should first see a template gallery, select a template, and then continue into the familiar edit/preview/export workflow. The PDF-inspired Chinese technical resume template from the recent visual exploration becomes the first template option. Users also need real section editing for internship, work, project, education, skills, and additional experience entries, including enough content to span more than one A4 page.

## Goals / Non-Goals

**Goals:**

- Add a desktop-first template gallery at the start of Resume Studio.
- Put the PDF-inspired Chinese technical template first and mark it as recommended.
- Preserve the current Resume Studio flow after selection: structured editor, live preview, full preview, save draft, save/update versions, AI suggestions, and export.
- Introduce a frontend template registry so preview rendering is chosen by `template_settings.template_id`.
- Support multiple editable entries for internship, work, projects, education, and optional additional experience.
- Let users toggle which experience groups are visible in the selected template.
- Allow previews and full-page previews to render beyond one page and report page count.
- Keep data compatible with existing resumes by applying defaults when older records lack template IDs or section metadata.
- Keep the implementation scoped to existing React/hash tab architecture.

**Non-Goals:**

- No React Router migration.
- No new backend endpoints or database migration.
- No mobile-specific redesign.
- No full drag-and-drop resume page builder.
- No AI rewriting behavior changes.
- No server-side PDF rendering rewrite unless the existing export path already consumes the updated preview markup.

## Decisions

### 1. Use a frontend template registry

Create a local registry, for example `RESUME_TEMPLATES`, with stable IDs, labels, descriptions, tags, preview thumbnails/classes, default settings, and renderer keys.

Initial templates:

- `sysu-technical`: PDF-inspired Chinese technical one-column template, first and recommended.
- `classic-sidebar`: the existing two-column template, retained for backwards compatibility.
- Optional simple variants can be listed visually if they reuse existing renderer/settings, but the first implementation should not pretend unsupported templates are functional.

Rationale: A registry avoids scattering template-specific conditionals across the editor, gallery, preview, and tests. It also lets older resumes resolve to `classic-sidebar` when no `template_id` exists.

Alternative considered: Store templates from the backend. That is premature because the current need is UI and renderer selection, not multi-user template administration.

### 2. Template gallery appears before editing, but editing remains one page

Resume Studio should show a template gallery when no template is selected for the current draft or when the user clicks "更换模板". Selecting a template updates `draft.template_settings.template_id` and enters the existing studio workspace.

The gallery should use dense desktop cards:

- large mini A4 preview
- template name and description
- tags such as "推荐", "中文技术岗", "一列", "可多页"
- select action

Rationale: This satisfies "一开始的页面是可以有多个模板让用户选择" while avoiding a separate route or router. It keeps the user's current Resume Studio mental model intact.

Alternative considered: Add a new hash tab for template selection. This would complicate navigation and duplicate Resume Studio state.

### 3. Normalize resume content in the frontend before editing/rendering

Add helper functions to normalize older resume content:

- `normalizeResumeDraft(resume)`
- `ensureResumeSections(content)`
- defaults for `internships`, `experience`, `projects`, `education`, `additional_experience`, `skills`, `basic.links`
- defaults for `template_settings.template_id`, density, accent, visible sections, and section order

Rationale: Existing backend data may not contain internships or section metadata. Normalization keeps the renderer safe without requiring a migration.

Alternative considered: Require backend migration. That is unnecessary for frontend-only layout/editing changes and increases deployment risk.

### 4. Replace single-field bullet editors with section editors

The editor should move from "第一段工作经历 bullet" and "第一个项目 bullet" to repeated section controls:

- section header with visible toggle, add button, and optional count
- each entry supports title/company or project name/role/date fields
- bullet textarea per entry
- delete entry when multiple entries exist
- move up/down controls for ordering within a section
- an "添加其他经历" path for additional experience entries

Internship and work should be distinct data sections. The PDF-inspired template renders internship before projects, and can render work experience if visible and present.

Rationale: The user explicitly wants work/internship/project experiences to be selectable and expandable. This is the minimum builder abstraction that remains compatible with structured resume data.

Alternative considered: A generic JSON editor. It would be faster to implement but not usable for the target audience.

### 5. Render templates through dedicated preview components

Split preview rendering into:

- `ResumePreview`: chooses renderer from template ID.
- `ClassicSidebarResumePreview`: current two-column template.
- `TechnicalResumePreview`: PDF-inspired one-column template.

The PDF-inspired template should not include the removed right-top school brand block. It should include the top identity area, optional photo placeholder/support if available later, green section headers, and compact Chinese technical formatting.

Rationale: Dedicated components keep CSS and markup understandable. The two templates have fundamentally different layout structure, so a single component with many branches would be brittle.

Alternative considered: One renderer with template classes only. That works for minor skinning, but not for sidebar vs. one-column PDF-inspired layouts.

### 6. Treat multi-page output as supported

Change overflow logic from "建议压缩" only to page count reporting:

- one-page content: "当前约 1 页"
- multi-page content: "当前约 N 页，可继续编辑或导出多页 PDF"

Preview containers should allow vertical scrolling, and `.paper`/template pages should render with `min-height` rather than clipping content. Full preview should show all generated page height, not lighten or hide text.

Rationale: User explicitly wants adding enough experiences to let the page exceed one page.

Alternative considered: Force content to one page through dynamic font scaling. That makes long resumes unreadable and conflicts with the request.

### 7. Keep backend contract unchanged

Persist selected template and section metadata inside existing `template_settings` and `content` payloads. Existing save draft/version/export calls continue to send `content` and `template_settings`.

Rationale: Backend already stores structured JSON for resume content and template settings. No API addition is required.

Alternative considered: Add a `/resume-templates` backend API. That is useful later if templates become admin-managed assets, but unnecessary now.

## Risks / Trade-offs

- [Risk] The Resume Studio file is already large and adding template/editor logic could make it harder to maintain. → Mitigation: add focused helper functions and small components near the existing resume code rather than mixing all logic into `ResumeStudio`.
- [Risk] Older resumes may have missing arrays or unexpected shapes. → Mitigation: normalize draft content before rendering and before save.
- [Risk] PDF-inspired template may require image/photo support that current resume content does not store. → Mitigation: render a clean placeholder or initials area now; do not block template selection on photo upload.
- [Risk] Multi-page export may depend on existing PDF export implementation. → Mitigation: ensure the HTML preview markup itself supports multi-page height and add tests for frontend classes/copy; backend export changes remain out of scope unless build verification reveals it already depends on these classes.
- [Risk] More editor controls could feel crowded. → Mitigation: use collapsible section editors and compact desktop controls instead of placing every field in one flat form.
- [Risk] Template cards could look like decorative marketing cards inside a work tool. → Mitigation: use dense preview-first cards with restrained text and clear select actions, matching the existing immersive dark workspace.
