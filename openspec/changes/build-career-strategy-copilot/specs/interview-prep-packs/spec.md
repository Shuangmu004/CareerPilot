## ADDED Requirements

### Requirement: Generate AI interview prep packs
The system SHALL generate a structured interview preparation pack for a selected job and resume version.

#### Scenario: Interview prep pack succeeds
- **WHEN** a user requests an interview prep pack for an existing job and resume version
- **THEN** the backend SHALL call the configured AI provider using the job description, job analysis, resume version, and relevant match report when available
- **THEN** the backend SHALL persist a prep pack containing technical questions, project deep-dive questions, behavioral questions, self-introduction outline, interviewer questions, weak-point defense notes, `source`, `generation_status`, and `ai_call_id`

#### Scenario: Interview prep pack target is invalid
- **WHEN** the requested job or resume version does not exist
- **THEN** the backend SHALL return 404 or a validation error
- **THEN** the backend SHALL NOT create a prep pack

#### Scenario: Production interview prep generation fails
- **WHEN** production interview prep generation fails because AI is unavailable, times out, or returns invalid structure
- **THEN** the backend SHALL return an explicit failed state or error
- **THEN** the backend SHALL NOT create deterministic placeholder interview content

### Requirement: List and retrieve interview prep packs
The system SHALL allow saved interview prep packs to be listed by job and resume version.

#### Scenario: List prep packs for a job
- **WHEN** the frontend requests prep packs for a job
- **THEN** the backend SHALL return saved prep packs for that job ordered newest first
- **THEN** each item SHALL include the associated resume version id, generation status, and created time

#### Scenario: Retrieve prep pack detail
- **WHEN** the frontend requests a prep pack by id
- **THEN** the backend SHALL return the full structured prep pack
- **THEN** the backend SHALL return 404 when the prep pack id does not exist

### Requirement: Frontend presents interview preparation as reusable material
The frontend SHALL present interview prep packs in a scannable desktop layout.

#### Scenario: Prep pack is visible
- **WHEN** a prep pack exists for the selected job and resume version
- **THEN** the frontend SHALL show technical questions, project deep-dive questions, behavioral questions, self-introduction outline, interviewer questions, and weak-point defense notes in separate sections
- **THEN** the frontend SHALL show the generation status and retry action when generation failed

#### Scenario: No prep pack exists
- **WHEN** a user views a job or strategy page without a prep pack
- **THEN** the frontend SHALL show a user-triggered action to generate interview preparation
- **THEN** the frontend SHALL NOT show demo interview questions

### Requirement: Interview prep packs are tied to real resume context
The system SHALL tie interview preparation to a concrete resume version and job.

#### Scenario: Prep pack references source entities
- **WHEN** a prep pack is created
- **THEN** it SHALL store the `job_id` and `resume_version_id`
- **THEN** generated content SHALL be based on those source entities instead of generic interview advice
