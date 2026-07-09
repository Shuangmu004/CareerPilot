## ADDED Requirements

### Requirement: Resume Studio shows a template gallery before editing
The system SHALL present a selectable resume template gallery in Resume Studio before the user enters the structured editor for a resume without an active template selection.

#### Scenario: First entry shows templates
- **WHEN** the user opens Resume Studio for a resume draft that has no selected template in `template_settings.template_id`
- **THEN** the system displays a template gallery with multiple resume template options instead of opening directly into the editor

#### Scenario: Existing selected template enters editor
- **WHEN** the user opens Resume Studio for a resume draft with a valid `template_settings.template_id`
- **THEN** the system opens the normal editing workspace using that selected template

### Requirement: PDF-inspired technical template is first
The system SHALL include the PDF-inspired Chinese technical resume template as the first and recommended template option in the gallery.

#### Scenario: Recommended template appears first
- **WHEN** the template gallery is rendered
- **THEN** the first template option is the PDF-inspired Chinese technical template and is marked as recommended

#### Scenario: Existing classic template remains available
- **WHEN** the template gallery is rendered
- **THEN** the existing two-column/classic resume template remains available as a selectable option

### Requirement: Selecting a template opens the editable resume workspace
The system SHALL store the selected template identity in the draft template settings and then show the existing edit/preview workflow.

#### Scenario: User selects a template
- **WHEN** the user clicks a template option
- **THEN** the system updates `draft.template_settings.template_id` with the selected template ID and shows structured editing, live preview, full preview, save/version actions, AI suggestions, and export actions

#### Scenario: User changes template
- **WHEN** the user clicks a change-template control from the editor
- **THEN** the system returns to the template gallery without deleting the resume content

### Requirement: Resume editor supports multiple structured experience entries
The system SHALL allow users to add, edit, delete, reorder, and toggle visibility for internship, work experience, project experience, education, skills, and additional experience sections.

#### Scenario: Add another project
- **WHEN** the user clicks the add control for project experience
- **THEN** the editor appends a new project entry with editable title, role, date, and bullet fields

#### Scenario: Add another internship or work experience
- **WHEN** the user clicks the add control for internship, work experience, or additional experience
- **THEN** the editor appends a new editable entry in the selected section without overwriting existing entries

#### Scenario: Hide a section from the selected template
- **WHEN** the user turns off a section visibility control
- **THEN** the live preview omits that section while preserving its saved draft content

#### Scenario: Reorder entries
- **WHEN** the user moves an experience entry up or down
- **THEN** the editor and live preview reflect the new order

### Requirement: Template renderer uses selected template
The system SHALL render the resume preview using the renderer associated with the selected template ID.

#### Scenario: Technical template renders one-column style
- **WHEN** the selected template is the PDF-inspired technical template
- **THEN** the preview renders a one-column Chinese technical resume with compact green section headings and no right-top school brand block

#### Scenario: Classic template renders existing layout
- **WHEN** the selected template is the classic sidebar template
- **THEN** the preview renders the existing two-column/sidebar resume layout

#### Scenario: Missing template falls back safely
- **WHEN** a resume has no template ID or an unknown template ID
- **THEN** the system falls back to a supported default template without crashing

### Requirement: Multi-page resume preview is supported
The system SHALL allow resume content to exceed one A4 page and SHALL report an estimated page count instead of requiring users to compress the resume to one page.

#### Scenario: Resume exceeds one page
- **WHEN** the rendered resume content height exceeds one A4 page
- **THEN** the preview remains scrollable and the page status indicates the estimated number of pages

#### Scenario: Full preview shows readable multi-page content
- **WHEN** the user opens full-page preview for a multi-page resume
- **THEN** the preview displays all content with readable text color and without clipping the extra page content

### Requirement: Template selection persists through save and version flows
The system SHALL preserve selected template settings when saving drafts, saving versions, updating versions, and exporting resumes.

#### Scenario: Save draft keeps selected template
- **WHEN** the user saves a resume draft after selecting a template
- **THEN** the saved payload includes the selected template ID in `template_settings`

#### Scenario: Save version keeps selected template
- **WHEN** the user saves or updates a resume version after selecting a template
- **THEN** the version payload includes the selected template ID and current template settings
