## ADDED Requirements

### Requirement: Empty states guide real user action
The frontend SHALL replace inert empty areas with actionable guidance based on real prerequisites.

#### Scenario: Page has no business records
- **WHEN** a page has no jobs, resumes, versions, strategy reports, evidence items, candidates, applications, or exports
- **THEN** the page SHALL show an empty state explaining what real record to create next
- **THEN** the page SHALL NOT show built-in demo records, sample projects, sample stories, or fake generated content

#### Scenario: Empty state has a next step
- **WHEN** an empty state is shown for a page that supports creation or generation
- **THEN** the empty state SHALL point to a visible action on the current page or a clear page the user should visit

### Requirement: Errors are visible and recoverable
The frontend SHALL show operation failures in a way users can understand and recover from.

#### Scenario: API request fails
- **WHEN** a backend request returns validation error, 404, insufficient data, AI failure, or infrastructure failure
- **THEN** the frontend SHALL display the backend error detail or a clear fallback message
- **THEN** the UI SHALL remain usable without a blank page or uncaught exception

#### Scenario: Failed operation can be retried
- **WHEN** a generated artifact or AI workflow fails in a recoverable way
- **THEN** the UI SHALL keep the relevant source records visible
- **THEN** the user SHALL have a clear retry or corrective action

### Requirement: Loading and disabled states are explicit
The frontend SHALL distinguish in-progress work from unavailable work.

#### Scenario: Operation is in progress
- **WHEN** a long-running or network-backed action is submitted
- **THEN** the UI SHALL prevent accidental duplicate submissions where practical
- **THEN** the user SHALL receive loading or status feedback

#### Scenario: Operation is unavailable
- **WHEN** an action cannot run because required data is missing
- **THEN** the action SHALL be disabled or guarded
- **THEN** the UI SHALL explain the missing prerequisite

### Requirement: Desktop layout remains complete without horizontal page scrolling
The frontend SHALL keep all launch-critical pages usable on desktop viewports without incoherent overlap or page-level horizontal scrolling.

#### Scenario: Desktop page renders at 1440px width
- **WHEN** Dashboard, Jobs, Resume Studio, Strategy, Evidence, Applications, or Settings renders in a 1440px desktop viewport
- **THEN** primary content SHALL fit inside the workspace without requiring horizontal page scrolling
- **THEN** text, buttons, cards, previews, and forms SHALL NOT overlap incoherently
