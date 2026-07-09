## ADDED Requirements

### Requirement: Dashboard areas are clickable navigation targets
The system SHALL make primary Dashboard content areas clickable navigation targets while preserving the existing Dashboard information hierarchy.

#### Scenario: Metric card clickthrough
- **WHEN** the user activates a Dashboard metric card for jobs, resumes, applications, or action-required items
- **THEN** the system navigates to the corresponding existing page or focus view with relevant context selected

#### Scenario: Advisor and priority signal clickthrough
- **WHEN** the user activates the priority signal or advisor rail on Dashboard
- **THEN** the system opens the most relevant action or strategy-oriented focus view based on existing frontend state

#### Scenario: Recent job clickthrough
- **WHEN** the user activates a recent job row on Dashboard
- **THEN** the system opens a job-focused view or Jobs page context for that job

#### Scenario: Pipeline status clickthrough
- **WHEN** the user activates a pipeline status count on Dashboard
- **THEN** the system opens an application pipeline view filtered to that status

### Requirement: Dashboard action details are navigable
The system SHALL allow Dashboard next-action items to open a detail view without requiring the user to manually search other pages.

#### Scenario: Action item detail
- **WHEN** the user activates a next-action item
- **THEN** the system opens a detail view showing the associated job, company, application status, follow-up date, and deterministic next-step guidance

#### Scenario: Missing linked data
- **WHEN** a next-action item lacks a linked job, resume, or application record
- **THEN** the system displays a grounded empty or partial-detail state rather than fabricated information

### Requirement: New focus views preserve existing workflows
The system SHALL support lightweight internal focus views for action, job, and pipeline contexts without changing backend API contracts.

#### Scenario: Action focus view
- **WHEN** the user navigates to an action focus view
- **THEN** the view shows the selected action context and provides links back to the relevant existing workflow pages

#### Scenario: Job focus view
- **WHEN** the user navigates to a job focus view
- **THEN** the view shows selected job information, analysis status, related match report if available, and actions to continue in Jobs or Resume Studio

#### Scenario: Pipeline focus view
- **WHEN** the user navigates to a pipeline focus view
- **THEN** the view shows applications matching the selected status and actions to continue in Applications

### Requirement: Clickthrough interactions are accessible and visible
The system SHALL provide clear, accessible interaction states for every Dashboard clickthrough target.

#### Scenario: Keyboard activation
- **WHEN** the user tabs to a Dashboard clickthrough target and presses Enter or Space
- **THEN** the target activates the same navigation behavior as a pointer click

#### Scenario: Visible interaction feedback
- **WHEN** the user hovers, focuses, or activates a Dashboard clickthrough target
- **THEN** the target shows a visible state change consistent with the immersive high-motion design system

### Requirement: Clickthrough state remains deterministic
The system SHALL derive clickthrough destinations from existing frontend state and existing backend records.

#### Scenario: Destination from existing state
- **WHEN** Dashboard clickthrough determines a target page, filter, or focus view
- **THEN** the decision is based on existing jobs, resumes, applications, dashboard action records, match reports, or strategy records

#### Scenario: No fake generated content
- **WHEN** a focus view displays guidance or summary copy
- **THEN** it uses deterministic frontend copy or existing AI records and does not present fabricated AI output
