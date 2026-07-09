## ADDED Requirements

### Requirement: Manage career evidence items
The system SHALL allow users to create, list, update, archive, and retrieve confirmed career evidence items.

#### Scenario: Create evidence item
- **WHEN** a user creates an evidence item with title, type, content, tags, and optional related skills
- **THEN** the backend SHALL persist the evidence item
- **THEN** the item SHALL include id, evidence type, verification status, source metadata, usage count, created time, and updated time

#### Scenario: List evidence items
- **WHEN** the frontend requests evidence items
- **THEN** the backend SHALL return non-archived items by default
- **THEN** the response SHALL support filtering by evidence type, tag, related skill, and archived state

#### Scenario: Update evidence item
- **WHEN** a user updates title, content, tags, related skills, or verification status
- **THEN** the backend SHALL persist the updated values
- **THEN** the backend SHALL update the item's updated time

#### Scenario: Archive evidence item
- **WHEN** a user archives an evidence item
- **THEN** the backend SHALL mark the item archived instead of deleting it
- **THEN** archived items SHALL NOT appear in default evidence item lists

### Requirement: Evidence item types are structured
The system SHALL classify evidence items using structured career-specific types.

#### Scenario: Supported evidence types
- **WHEN** an evidence item is created
- **THEN** its type SHALL be one of `project-evidence`, `skill-evidence`, `star-story`, `metric-result`, or `personal-highlight`
- **THEN** invalid evidence types SHALL be rejected with a validation error

#### Scenario: STAR story evidence
- **WHEN** an evidence item type is `star-story`
- **THEN** the item MAY include situation, task, action, and result fields
- **THEN** the frontend SHALL display the STAR fields separately when present

### Requirement: Evidence page manages real content
The frontend SHALL provide a desktop Evidence page for managing confirmed evidence items.

#### Scenario: Evidence page has records
- **WHEN** evidence items exist
- **THEN** the frontend SHALL show item type, title, tags, related skills, verification status, usage count, and source metadata
- **THEN** the frontend SHALL provide actions to edit and archive an item

#### Scenario: Evidence page is empty
- **WHEN** no evidence items exist
- **THEN** the frontend SHALL show an empty state that asks the user to create or extract real evidence
- **THEN** the frontend SHALL NOT show built-in sample projects, sample stories, or demo evidence

### Requirement: Evidence usage is visible
The system SHALL expose where confirmed evidence items have been used.

#### Scenario: Evidence usage query
- **WHEN** the frontend requests usage for an evidence item
- **THEN** the backend SHALL return usage records with target type, target id, purpose, and created time
- **THEN** the response SHALL return an empty list when the item has not been used
