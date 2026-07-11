## ADDED Requirements

### Requirement: AI progress is shown in the triggering page
The system SHALL show AI progress primarily inside the page where the user triggered the AI action.

#### Scenario: Resume Studio starts AI suggestions
- **WHEN** the user starts resume suggestions from Resume Studio
- **THEN** Resume Studio MUST show a local AI progress surface with current stage, latest message, and result action

#### Scenario: Jobs page starts match report
- **WHEN** the user starts a job analysis or match report from Jobs
- **THEN** Jobs MUST show local AI progress tied to that job or report area

#### Scenario: Strategy page starts strategy or interview prep
- **WHEN** the user starts strategy, priority scoring, or interview prep generation
- **THEN** Strategy MUST show local AI progress in the strategy workspace

### Requirement: Global task tray is not the primary AI layout
The system SHALL avoid relying on a floating global task tray as the primary way users understand AI progress.

#### Scenario: AI task is running
- **WHEN** an AI task is running
- **THEN** the primary progress display MUST be page-local
- **THEN** any global indicator MUST be secondary, compact, and non-blocking

#### Scenario: User returns to page
- **WHEN** the user navigates back to a page with an active or recently completed AI task
- **THEN** the page-local surface MUST recover the run state from task data or recent events

### Requirement: Page-local AI surface distinguishes process and official results
The system SHALL distinguish streaming process content from saved official results in page-local AI surfaces.

#### Scenario: Process delta is received
- **WHEN** the page receives a process delta or stage message
- **THEN** the page MUST label it as generation progress rather than official output

#### Scenario: Saved result is available
- **WHEN** a task or staged output is saved successfully
- **THEN** the page MUST expose a clear result action or refresh the official result list

### Requirement: Page-local AI surface supports retry and cancellation
The system SHALL expose retry and cancellation actions where the backend task supports them.

#### Scenario: Task can be cancelled
- **WHEN** a task is running and the backend marks it cancellable
- **THEN** the page-local surface MUST offer a cancel action

#### Scenario: Task failed
- **WHEN** a task fails
- **THEN** the page-local surface MUST show the failure reason and offer retry when retry is supported

### Requirement: First useful feedback is immediate
The system SHALL provide useful page-local feedback immediately after the user triggers AI.

#### Scenario: User clicks generate
- **WHEN** the user clicks an AI generation button
- **THEN** the page MUST show an optimistic acknowledged or preparing state before the provider call finishes

#### Scenario: Provider call is slow
- **WHEN** the provider call takes several seconds
- **THEN** the page MUST continue showing stage progress, skeleton state, or process messages rather than a static disabled button only
