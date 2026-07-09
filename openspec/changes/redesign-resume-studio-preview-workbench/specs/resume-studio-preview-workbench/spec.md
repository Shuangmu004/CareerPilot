## ADDED Requirements

### Requirement: Preview-first workbench layout
The system SHALL present the selected-template Resume Studio editor as a desktop two-zone workbench with the live resume preview as the primary left zone and editing controls as the right zone.

#### Scenario: Template selected
- **WHEN** a user opens Resume Studio after selecting a resume template
- **THEN** the page shows a left live preview canvas and a right editor console instead of placing all controls above or beside a secondary preview

#### Scenario: Existing navigation remains
- **WHEN** the workbench is rendered
- **THEN** the app-wide left navigation remains unchanged and the workbench layout is contained inside the Resume Studio page

### Requirement: Centered live A4 preview
The system SHALL center the A4 resume page inside the preview canvas and avoid obvious empty dark gutters or one-sided blank space around the resume.

#### Scenario: Desktop preview at 1440px width
- **WHEN** the Resume Studio workbench is viewed at a 1440px desktop viewport
- **THEN** the A4 resume page is horizontally centered in the preview canvas with balanced side spacing

#### Scenario: Preview readability
- **WHEN** the resume is shown in the live preview
- **THEN** the resume text remains readable and is not made illegibly small or light merely to avoid scrolling

### Requirement: No overlapping layout
The system SHALL use normal grid or flex layout for the workbench and MUST NOT rely on negative-margin or z-index overlap tricks to position the preview over other panels.

#### Scenario: Workbench panels render together
- **WHEN** the preview canvas, template summary, section tabs, action buttons, and editor form are visible
- **THEN** no panel covers another panel and all controls remain clickable

#### Scenario: Static regression check
- **WHEN** frontend static tests inspect the Resume Studio workbench implementation
- **THEN** they verify the presence of dedicated workbench classes and guard against preview positioning implemented through negative overlap

### Requirement: Right-side editor console
The system SHALL group non-preview controls in the right editor console, including template summary, section navigation, save/export actions, AI action entry points, and the active section editor.

#### Scenario: Editing education
- **WHEN** the education section is active
- **THEN** the right console shows education controls while the left live preview remains visible and stable

#### Scenario: Switching sections
- **WHEN** the user switches between resume sections
- **THEN** the active editor changes in the right console without replacing or hiding the left live preview

### Requirement: Existing resume behavior preserved
The system SHALL preserve current Resume Studio behavior for template selection, structured editing, save draft, save version, update current version, AI suggestions, full-page preview, and PDF export.

#### Scenario: Saving from redesigned workbench
- **WHEN** the user edits resume content in the right console and saves a draft or version
- **THEN** the existing save behavior persists the current content and template settings

#### Scenario: Opening full preview
- **WHEN** the user opens full-page preview from the redesigned workbench
- **THEN** the full preview renders the same selected template content without lighter unreadable text
