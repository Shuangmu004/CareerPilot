## ADDED Requirements

### Requirement: Dashboard action cockpit
The system SHALL surface prioritized next actions on Dashboard using existing jobs, resumes, match reports, applications, followups, and AI task state.

#### Scenario: User has saved jobs without match reports
- **WHEN** Dashboard is rendered and at least one saved job has no match report
- **THEN** Dashboard shows an action that leads the user to generate or view matching work for that job

#### Scenario: User has applications with follow-up needs
- **WHEN** Dashboard is rendered and an application has an upcoming or overdue follow-up
- **THEN** Dashboard shows a follow-up action linked to the relevant application context

### Requirement: Opportunity readiness on jobs
The system SHALL show each job's workflow readiness state and primary next action.

#### Scenario: Job lacks match report
- **WHEN** a job does not have a match report
- **THEN** its primary action is to generate a match report

#### Scenario: Job has report but no tailored resume
- **WHEN** a job has a match report but no tailored resume version
- **THEN** its primary action is to generate a tailored resume

#### Scenario: Job has resume but no application
- **WHEN** a job has a tailored resume version but no application record
- **THEN** its primary action is to add or view application tracking

### Requirement: Match report decision summary
The system SHALL present match reports with a concise decision summary before detailed report content.

#### Scenario: Match report exists
- **WHEN** a match report is displayed
- **THEN** the first report section includes recommendation, strengths, gaps, resume changes, and next action information when available

### Requirement: Resume versions linked to jobs
The system SHALL make tailored resume versions visibly connected to their target jobs when that relationship exists.

#### Scenario: Resume version has target job
- **WHEN** a resume version is listed or referenced from a job workflow
- **THEN** the UI shows the target job context and provides a way to navigate to the resume version result area

### Requirement: Applications behave as CRM rows
The system SHALL surface application status, linked job/resume context, follow-up health, and next action in application rows.

#### Scenario: Application has follow-up
- **WHEN** an application has a next follow-up
- **THEN** the application row shows the follow-up date and a follow-up action

#### Scenario: Application has linked resume version
- **WHEN** an application can be associated with a resume version
- **THEN** the application row displays the resume context when available

### Requirement: AI task results route to exact outputs
The system SHALL make completed AI task actions result-first and route users to the exact relevant page section.

#### Scenario: Match report task completes
- **WHEN** a match report AI task completes
- **THEN** the task tray offers a "查看结果" action that opens the matching report result area

#### Scenario: Resume suggestion task completes
- **WHEN** a resume suggestion task completes
- **THEN** the task tray offers a "查看结果" action that opens the resume suggestions/result area

### Requirement: Primary actions are not duplicated
The system SHALL avoid presenting more than one competing primary action for the same workflow item.

#### Scenario: Job card rendered
- **WHEN** a job card has multiple possible actions
- **THEN** the UI presents one primary next action and demotes secondary or destructive actions
