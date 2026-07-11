## ADDED Requirements

### Requirement: AI workflows expose latency stages
The system SHALL represent AI workflow execution as measurable latency stages from acknowledgement through saved result.

#### Scenario: AI task is accepted
- **WHEN** a user triggers an AI workflow
- **THEN** the backend MUST return or expose a task/run identifier before the provider call completes
- **THEN** the first task event MUST indicate that the workflow was acknowledged or queued

#### Scenario: AI workflow completes
- **WHEN** an AI workflow reaches a terminal state
- **THEN** the system MUST retain timing metadata for acknowledgement, context preparation, cache lookup, provider call, validation, saving, and total duration when those stages occur

### Requirement: Intermediate artifacts use exact cache
The system SHALL cache reusable intermediate AI context artifacts with exact cache keys.

#### Scenario: JD summary already exists
- **WHEN** a workflow needs a JD summary and an exact cache entry matches the job content, schema version, and relevant timestamps
- **THEN** the system MUST reuse the cached JD summary without calling the provider for that summary step

#### Scenario: Resume summary input changes
- **WHEN** the resume version content or schema version changes
- **THEN** the system MUST miss the previous resume summary cache entry and rebuild the summary

#### Scenario: Cache unavailable
- **WHEN** Redis or the configured cache layer is unavailable
- **THEN** the workflow MUST continue without cache and record the cache failure in runtime metadata

### Requirement: Context preparation runs independent fragments in parallel
The system SHALL prepare independent workflow context fragments concurrently before assembling the final model input.

#### Scenario: Match report context is prepared
- **WHEN** the system prepares a match report context
- **THEN** job summary, resume summary, and relevant evidence selection SHOULD be built as independent fragments before final prompt assembly

#### Scenario: One optional fragment fails
- **WHEN** an optional context fragment fails during preparation
- **THEN** the workflow MUST either continue with a bounded missing-context marker or fail before provider call if the fragment is required

### Requirement: Model routing separates deterministic, fast, and full reasoning steps
The system SHALL route AI workflow steps by complexity tier.

#### Scenario: Deterministic step is needed
- **WHEN** a workflow needs filtering, sorting, counting, formatting, or input selection
- **THEN** the system MUST execute that step locally without a provider call

#### Scenario: Summary step is needed
- **WHEN** a workflow needs a short summary, tag extraction, or lightweight classification
- **THEN** the system MUST route that step through the configured fast tier or the default provider if no fast tier is configured

#### Scenario: Final reasoning step is needed
- **WHEN** a workflow needs a final recommendation, strategy, match explanation, or interview preparation output
- **THEN** the system MUST route that step through the configured full reasoning tier

### Requirement: Pre-generation prepares context only
The system SHALL pre-generate reusable context artifacts for likely next actions without creating official AI results.

#### Scenario: User opens job detail
- **WHEN** the user opens or selects a job
- **THEN** the system MAY prepare a cached JD summary or requirement index for later workflows
- **THEN** the system MUST NOT create an official match report unless the user explicitly requests one

#### Scenario: User selects resume version
- **WHEN** the user selects a resume version
- **THEN** the system MAY prepare a cached resume summary or skills/projects index
- **THEN** the system MUST NOT create official resume suggestions unless the user explicitly requests them

### Requirement: Long workflows support staged validated outputs
The system SHALL allow selected long workflows to produce smaller validated first-stage results before optional detailed results.

#### Scenario: Resume suggestions generate first stage
- **WHEN** resume suggestions are generated in staged mode
- **THEN** the first saved result MUST contain a small validated set of high-priority suggestions
- **THEN** detailed rewrite guidance MAY continue in the background as a separate validated stage

#### Scenario: Staged output fails validation
- **WHEN** any staged output fails schema validation
- **THEN** that stage MUST NOT be saved as an official result
- **THEN** the task MUST expose the validation error without promoting process text to official content

### Requirement: Context budgets limit prompt size
The system SHALL apply context budgets before provider calls.

#### Scenario: Workflow has many evidence items
- **WHEN** a workflow can reference many evidence items
- **THEN** the system MUST select a bounded set of relevant evidence snippets instead of sending every evidence item

#### Scenario: Prompt context is assembled
- **WHEN** final prompt context is assembled
- **THEN** the system MUST record enough summary metadata to explain which context fragments were included
