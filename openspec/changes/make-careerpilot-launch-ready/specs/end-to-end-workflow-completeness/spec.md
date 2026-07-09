## ADDED Requirements

### Requirement: Every primary page action has a real backend workflow
The system SHALL connect every primary visible page action to real backend behavior or a clear disabled state.

#### Scenario: User clicks a primary action
- **WHEN** a user clicks a visible primary action on Dashboard, Jobs, Resume Studio, Strategy, Evidence, Applications, or Settings
- **THEN** the action SHALL call a real backend endpoint, update persisted state, open a real generated artifact, or show a clear explanation of missing prerequisites
- **THEN** the action SHALL NOT be a no-op, empty handler, fake success, or unreachable placeholder

#### Scenario: Action requires missing prerequisites
- **WHEN** an action requires a job, resume, resume version, evidence item, application, AI config, or export file that does not exist
- **THEN** the frontend SHALL disable the action or return a clear error
- **THEN** the UI SHALL tell the user which real record to create first

### Requirement: Job to resume matching workflow is complete
The system SHALL support a complete workflow from saving a job to creating a tailored resume version.

#### Scenario: Create and analyze job
- **WHEN** a user creates a job with a valid JD
- **THEN** the backend SHALL persist the job
- **THEN** the user SHALL be able to analyze the JD and see analysis state on the Jobs page

#### Scenario: Generate match report and tailored version
- **WHEN** a user has a job and resume
- **THEN** the user SHALL be able to generate a match report
- **THEN** the user SHALL be able to create a tailored resume version from a successful report

### Requirement: Resume studio workflow is complete
The system SHALL support editing, versioning, AI suggestions, preview, export, and download without dead ends.

#### Scenario: Edit and save resume
- **WHEN** a user edits structured resume fields
- **THEN** saving SHALL persist the updated resume through the backend
- **THEN** the A4 preview SHALL reflect the saved content after reload

#### Scenario: Generate and apply suggestions
- **WHEN** a user generates AI resume suggestions for a version
- **THEN** the backend SHALL persist suggestions or return a clear AI/data error
- **THEN** accepting a suggestion SHALL update the related resume version

#### Scenario: Export and download resume
- **WHEN** a user exports a resume version
- **THEN** the frontend SHALL show the export record
- **THEN** the user SHALL be able to download the generated file when export status is completed

### Requirement: Strategy, evidence, and application workflows are complete
The system SHALL support strategy generation, evidence management, and application tracking as persistent workflows.

#### Scenario: Generate strategy artifacts
- **WHEN** enough real job, resume, version, or application data exists
- **THEN** the user SHALL be able to generate strategy reports, job priority scores, and interview prep packs
- **THEN** generated artifacts SHALL be persisted and visible after reload

#### Scenario: Manage evidence library
- **WHEN** the user creates, extracts, accepts, edits, rejects, archives, or queries usage for evidence
- **THEN** the action SHALL update persisted evidence collections
- **THEN** confirmed evidence SHALL be available for grounded AI outputs

#### Scenario: Track applications and events
- **WHEN** the user creates or updates an application and its follow-up events
- **THEN** the backend SHALL persist the records
- **THEN** Dashboard and Applications SHALL reflect the updated status after reload
