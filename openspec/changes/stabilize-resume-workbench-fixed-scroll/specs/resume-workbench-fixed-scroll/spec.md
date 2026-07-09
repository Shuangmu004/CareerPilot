## ADDED Requirements

### Requirement: Fixed workbench height
The system SHALL render the selected-template Resume Studio workbench with a stable fixed desktop height that is not determined by either A4 paper content height or right editor content height.

#### Scenario: Long resume preview content
- **WHEN** the selected resume preview content exceeds the visible preview area
- **THEN** the left preview window height remains fixed and the preview stage scrolls internally

#### Scenario: Long editor content
- **WHEN** the active editor form contains long fields or many controls
- **THEN** the right editor column height remains equal to the left preview window and the editor body scrolls internally

### Requirement: Preview window remains stable
The system SHALL keep the left A4 live preview window visually stable when users switch editor sections or edit long text.

#### Scenario: Switching sections
- **WHEN** the user switches from education to projects or another section
- **THEN** the left preview frame remains the same height and does not stretch to match the right form

#### Scenario: Editing long project text
- **WHEN** the user types a long project description or bullet list
- **THEN** the preview frame remains fixed and only the relevant scroll container moves

### Requirement: Right column focused on editing
The system SHALL keep the right column focused on active-section visual editing and remove page-level command clutter from that column.

#### Scenario: Workbench rendered
- **WHEN** the selected-template Resume Studio workbench is visible
- **THEN** the right column contains section navigation and the active section editor, not the page title, explanatory page copy, template summary block, or global action groups

#### Scenario: Global actions available
- **WHEN** the user needs save, export, AI suggestion, template switching, or target job selection actions
- **THEN** those actions are available from a compact toolbar outside the right editor body

### Requirement: Independent scrolling
The system SHALL support independent scrolling for the A4 preview area and the right editor body.

#### Scenario: Scroll preview only
- **WHEN** the user scrolls inside the preview stage
- **THEN** the resume paper scrolls without moving the right editor column

#### Scenario: Scroll editor only
- **WHEN** the user scrolls inside the right editor body
- **THEN** editor fields scroll without changing the preview frame height

### Requirement: Larger long-form fields
The system SHALL provide larger textareas for resume fields intended for long-form writing.

#### Scenario: Project editor
- **WHEN** the project section is active
- **THEN** project description and bullet/key-point fields render as noticeably taller textareas suitable for multi-line writing

#### Scenario: Experience editor
- **WHEN** internship, work, or additional experience sections are active
- **THEN** description and bullet/key-point fields render as taller multi-line writing areas

#### Scenario: Skills editor
- **WHEN** the skills section is active
- **THEN** the skills textarea is tall enough for multi-line editing
