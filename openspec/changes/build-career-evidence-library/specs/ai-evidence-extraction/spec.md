## ADDED Requirements

### Requirement: Extract evidence candidates with AI
The system SHALL extract evidence candidates from existing real career data using the configured AI provider.

#### Scenario: Candidate extraction succeeds
- **WHEN** a user requests evidence extraction and at least one resume, resume version, strategy report, match report, or interview prep pack exists
- **THEN** the backend SHALL call the configured AI provider with a structured summary of available source data
- **THEN** the backend SHALL persist evidence candidates with source type, source id, proposed evidence type, title, content, tags, related skills, confidence, and `ai_call_id`

#### Scenario: Candidate extraction has insufficient data
- **WHEN** a user requests evidence extraction without enough source data
- **THEN** the backend SHALL return an explicit insufficient-data state or error
- **THEN** the backend SHALL NOT create placeholder evidence candidates

#### Scenario: Production candidate extraction fails
- **WHEN** production AI evidence extraction fails because the AI provider fails, times out, or returns invalid structure
- **THEN** the backend SHALL return an explicit failed state or error
- **THEN** the backend SHALL NOT create deterministic placeholder candidates

### Requirement: Confirm or reject evidence candidates
The system SHALL require user confirmation before AI-extracted candidates become confirmed evidence items.

#### Scenario: Accept candidate as evidence item
- **WHEN** a user accepts an evidence candidate
- **THEN** the backend SHALL create a confirmed evidence item from the candidate
- **THEN** the candidate SHALL be marked accepted and reference the created evidence item id

#### Scenario: Edit candidate before accepting
- **WHEN** a user edits candidate title, content, tags, type, or related skills while accepting
- **THEN** the backend SHALL create the evidence item using the edited values
- **THEN** the original candidate SHALL remain traceable to the AI call and source data

#### Scenario: Reject candidate
- **WHEN** a user rejects an evidence candidate
- **THEN** the backend SHALL mark the candidate rejected
- **THEN** rejected candidates SHALL NOT become confirmed evidence items

### Requirement: Candidate list is reviewable
The frontend SHALL present AI-extracted candidates as review items rather than confirmed facts.

#### Scenario: Candidate review list
- **WHEN** evidence candidates exist
- **THEN** the frontend SHALL show each candidate's proposed type, title, confidence, tags, source, and status
- **THEN** the frontend SHALL provide accept, edit-and-accept, and reject actions

#### Scenario: Candidate list has no records
- **WHEN** no candidates exist
- **THEN** the frontend SHALL show a user-triggered action to extract candidates from existing real data
- **THEN** the frontend SHALL NOT show demo candidates

### Requirement: AI extraction is traceable
The system SHALL record AI call context for evidence extraction.

#### Scenario: Extraction AI call is recorded
- **WHEN** AI evidence extraction is attempted
- **THEN** the backend SHALL create an AI call record with purpose `evidence-extraction`, provider, model, status, and sanitized error message when applicable
- **THEN** each generated candidate SHALL reference the corresponding `ai_call_id`
