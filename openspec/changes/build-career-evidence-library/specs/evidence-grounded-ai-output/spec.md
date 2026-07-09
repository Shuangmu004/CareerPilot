## ADDED Requirements

### Requirement: Select relevant evidence for AI workflows
The system SHALL retrieve confirmed evidence items relevant to AI resume suggestions, strategy reports, and interview prep packs.

#### Scenario: Evidence is available for context
- **WHEN** an AI workflow runs and confirmed evidence items match target skills, tags, job role, or resume context
- **THEN** the backend SHALL include a concise evidence summary in the AI prompt payload
- **THEN** archived evidence items SHALL NOT be included

#### Scenario: No relevant evidence exists
- **WHEN** an AI workflow runs without relevant confirmed evidence
- **THEN** the backend SHALL continue using existing real resume, job, and application context
- **THEN** the backend SHALL NOT invent evidence item ids

### Requirement: AI outputs reference evidence items
The system SHALL allow AI-generated resume suggestions, strategy reports, and interview prep packs to reference confirmed evidence items.

#### Scenario: Resume suggestion references evidence
- **WHEN** AI resume suggestions use one or more evidence items
- **THEN** each saved suggestion SHALL include referenced evidence item ids or the backend SHALL create evidence usage records for the suggestion
- **THEN** the suggestion SHALL remain valid when no evidence is referenced

#### Scenario: Strategy report references evidence
- **WHEN** an AI strategy report uses one or more evidence items
- **THEN** the saved strategy report SHALL be traceable to those evidence items through usage records
- **THEN** the frontend SHALL be able to show which evidence supported the report

#### Scenario: Interview prep references evidence
- **WHEN** an interview prep pack uses one or more evidence items
- **THEN** the saved prep pack SHALL be traceable to those evidence items through usage records
- **THEN** generated questions and defense notes SHALL be grounded in confirmed evidence instead of generic claims

### Requirement: Evidence usage statistics update
The system SHALL update usage statistics when AI outputs reference confirmed evidence.

#### Scenario: Usage record is created
- **WHEN** an AI output references an evidence item
- **THEN** the backend SHALL create an evidence usage record with evidence item id, target type, target id, and purpose
- **THEN** the referenced evidence item's usage count SHALL reflect the number of usage records

#### Scenario: Output is regenerated
- **WHEN** an AI output is regenerated and references a different set of evidence items
- **THEN** the backend SHALL preserve historical usage records
- **THEN** new usage records SHALL point to the newly generated output id

### Requirement: Production evidence-grounded workflows remain AI-only
The system SHALL keep evidence-grounded AI workflows strict in production.

#### Scenario: Production evidence selection fails
- **WHEN** production AI evidence selection or grounded output generation fails
- **THEN** the backend SHALL return an explicit failed state or error
- **THEN** the backend SHALL NOT create successful placeholder outputs or fake evidence references
