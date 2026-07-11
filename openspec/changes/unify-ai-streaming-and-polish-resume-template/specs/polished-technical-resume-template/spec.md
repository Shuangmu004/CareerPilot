## ADDED Requirements

### Requirement: Technical template has professional Chinese resume hierarchy
The system SHALL render the `sysu-technical` template with a clear professional hierarchy suitable for a Chinese technical resume.

#### Scenario: Header renders identity and contact clearly
- **WHEN** the technical resume template is rendered
- **THEN** the header displays name, target role, contact details, and visual identity treatment without crowding or overlapping text

#### Scenario: Sections are visually scannable
- **WHEN** the technical resume contains education, internship, work, project, additional experience, or skills sections
- **THEN** each visible section has a distinct compact heading treatment and enough spacing to scan between sections

### Requirement: Technical entries distinguish metadata and content
The system SHALL visually separate entry metadata, descriptions, tech stack, and bullet content in the technical template.

#### Scenario: Experience entry has date organization and role
- **WHEN** an internship, work, project, or additional experience entry includes date, title/organization, and role
- **THEN** the template renders those fields as an aligned entry header rather than a flat paragraph

#### Scenario: Entry has description and tech stack
- **WHEN** an entry includes description and tech stack fields
- **THEN** the template renders them with distinct labels or styling so they are not confused with achievement bullets

#### Scenario: Entry has bullet points
- **WHEN** an entry includes bullet or key-point content
- **THEN** the template renders each bullet in a readable compact form with stable indentation and wrapping

### Requirement: Technical template remains A4 and multi-page friendly
The system SHALL keep the polished technical template compatible with the existing A4 preview, full preview, and export flow.

#### Scenario: Resume exceeds one page
- **WHEN** technical resume content exceeds one A4 page
- **THEN** the preview remains scrollable and readable without clipping extra content

#### Scenario: Full preview opens
- **WHEN** the user opens the full preview for the technical template
- **THEN** the resume uses print-friendly paper colors, readable text, and no dark application background inside the paper

#### Scenario: Template is exported
- **WHEN** the user exports a version using the technical template
- **THEN** the selected template settings and polished markup remain compatible with the existing export path

### Requirement: Technical template polish preserves existing Resume Studio behavior
The system SHALL preserve existing template selection, editing, save, version, and fallback behavior while improving the technical template.

#### Scenario: User changes template
- **WHEN** the user changes away from or back to the technical template
- **THEN** the resume content is preserved and the selected renderer updates according to `template_settings.template_id`

#### Scenario: Older resume has no template ID
- **WHEN** an older resume without a template ID is opened
- **THEN** the resume still falls back to a supported template without crashing

#### Scenario: User edits visible sections
- **WHEN** the user toggles section visibility or edits structured resume entries
- **THEN** the polished technical template reflects the same draft content and visibility settings as the editor
