## ADDED Requirements

### Requirement: Full-product immersive visual system
The system SHALL present all primary CareerPilot pages with a cohesive immersive dark desktop visual system while preserving existing workflows and data semantics.

#### Scenario: Primary pages use immersive shell
- **WHEN** the user navigates across Dashboard, Jobs, Resume Studio, Strategy, Evidence, Applications, and Settings
- **THEN** each page is displayed within the same deep immersive shell with consistent dark surfaces, high-contrast text, warm accent colors, and visible focus states

#### Scenario: Existing workflows remain available
- **WHEN** the immersive visual system is applied
- **THEN** existing actions for jobs, resumes, strategy reports, evidence, applications, and settings remain visible and callable without requiring backend API changes

### Requirement: High-motion desktop interactions
The system SHALL provide high-motion desktop interactions that communicate state changes without hiding or distorting core content.

#### Scenario: Dashboard dynamic command center
- **WHEN** the Dashboard loads with existing data
- **THEN** the page shows command-center style dynamic elements such as stage progress, advisor signal rail, actionable task focus, and animated state feedback

#### Scenario: Cross-page interactive feedback
- **WHEN** the user hovers, focuses, selects, filters, or triggers AI-related actions on primary pages
- **THEN** the interface provides clear animated feedback such as panel lift, sweep, glow, progress pulse, selected-state emphasis, or AI loading shimmer

#### Scenario: Motion remains bounded
- **WHEN** animations run on the desktop interface
- **THEN** text remains readable, controls remain clickable, and dynamic effects do not cover form fields, job descriptions, resume content, or AI output text

### Requirement: Resume paper readability exception
The system SHALL keep resume paper and PDF preview surfaces print-like and readable even inside the immersive product shell.

#### Scenario: A4 preview stays print accurate
- **WHEN** the user opens Resume Studio or full-page resume preview
- **THEN** the A4 paper area remains a white or print-like surface with existing paper dimensions, readable resume typography, and PDF-oriented layout constraints

#### Scenario: Surrounding resume workspace is immersive
- **WHEN** the user edits resume content, reviews AI suggestions, or manages versions around the paper preview
- **THEN** the surrounding editor, panels, controls, and assist tabs use the immersive visual system while the paper itself remains print-oriented

### Requirement: Reduced-motion accessibility
The system SHALL support reduced-motion preferences for all high-motion interactions.

#### Scenario: User prefers reduced motion
- **WHEN** the browser reports `prefers-reduced-motion: reduce`
- **THEN** decorative and state animations are reduced to near-instant transitions while preserving visible state changes and content accessibility

#### Scenario: Keyboard focus remains visible
- **WHEN** the user navigates primary controls with a keyboard
- **THEN** focus indicators remain visible against the immersive dark surfaces

### Requirement: Desktop-only scope
The system SHALL optimize this immersive high-motion experience for desktop Web without introducing mobile-specific layout requirements.

#### Scenario: Desktop verification
- **WHEN** the app is viewed around 1280px or 1440px desktop widths
- **THEN** the primary pages render without obvious text overlap, page-level horizontal overflow, or unusable controls

#### Scenario: No mobile-specific acceptance requirement
- **WHEN** this change is implemented
- **THEN** implementation is not required to add mobile-specific navigation, mobile breakpoints, or 375px acceptance screenshots

### Requirement: Deterministic status and advisor copy
The system SHALL avoid presenting fabricated AI output or fake real-time data as part of the immersive experience.

#### Scenario: Advisor and signal copy is shown
- **WHEN** the interface displays advisor notes, signal labels, stage descriptions, or action guidance
- **THEN** that copy is derived from existing frontend state, existing backend records, or explicit AI call records rather than fabricated live AI output

#### Scenario: AI generation state is shown
- **WHEN** an AI operation is running, completed, failed, cached, or using fallback history
- **THEN** the immersive UI preserves the existing provider, model, call ID, failure, fallback, and strict-output semantics
