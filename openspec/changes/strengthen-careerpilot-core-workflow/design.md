## Context

CareerPilot has accumulated the core building blocks of an AI job-search product: saved jobs, job analysis, match reports, resume versions, template-based resume editing, AI tasks, applications, follow-ups, and strategy pages. The product risk is now fragmentation: each page works in isolation, but users still need clearer guidance about the next best action and how one artifact leads to the next.

This change focuses on connecting existing state and UI surfaces into a coherent product workflow. It should not introduce new backend APIs or AI providers.

## Goals / Non-Goals

**Goals:**

- Make Dashboard tell users what to do next.
- Make Jobs show opportunity readiness and the next action for each job.
- Make match reports easier to scan and act on.
- Make tailored resume versions visibly connected to target jobs.
- Make Applications behave more like a lightweight job-search CRM.
- Make AI task completion routes jump to the relevant result area.
- Reduce duplicate or low-value primary buttons.
- Use existing data from jobs, resumes, versions, match reports, applications, followups, and AI task result metadata.

**Non-Goals:**

- No backend schema change.
- No new AI task type.
- No new router.
- No mobile-specific redesign.
- No billing or account system.
- No full analytics dashboard.

## Decisions

### 1. Define a single core workflow model in the frontend

Add small frontend helper functions that derive workflow state from existing data:

- job has match report?
- job has tailored resume version?
- job has application?
- application has upcoming follow-up?
- job/application has pending AI task?
- what is the next best action?

Rationale: The UI needs a consistent decision model. Keeping it in frontend helpers avoids backend changes while making page behavior coherent.

Alternative considered: Add backend workflow endpoints. That is useful later, but too heavy for this product refinement.

### 2. Dashboard becomes an action cockpit

Dashboard should emphasize a "今日行动" or "下一步建议" area that ranks concrete actions, such as:

- generate match report for a saved job
- create tailored resume for a high-match job
- add application record after export
- follow up on an overdue application

Each action should deep-link to the relevant page and section.

Rationale: Dashboard should answer "what should I do now?", not only show counts.

Alternative considered: Keep dashboard as metrics only. That does not guide users through the product.

### 3. Jobs become opportunity management

Job rows/cards should show a compact readiness trail:

- JD analyzed
- match report exists
- tailored resume exists
- application exists
- follow-up state if applied

The primary button should be derived from the next missing step. For example:

- no match report: "生成匹配报告"
- match report exists but no resume version: "生成定制简历"
- resume exists but no application: "加入投递"
- application exists: "查看投递"

Rationale: This makes jobs operational instead of a passive list.

Alternative considered: Add more buttons to each job card. That increases clutter and decision fatigue.

### 4. Match reports become decision summaries

Match report display should prioritize:

- decision recommendation
- score or match level
- key strengths
- key gaps
- resume changes
- next action

Raw detail can remain lower on the page, but the first visible section should be a decision summary.

Rationale: Users need a fast "is this worth applying to?" answer.

Alternative considered: Show AI output as a long report first. That slows users down.

### 5. Applications become CRM rows

Application rows should surface:

- linked job
- linked resume version when available
- current status
- last/next follow-up date
- follow-up health
- next action

Rationale: Applications are the long-running part of the workflow and should guide follow-up behavior.

Alternative considered: Keep applications as only status records. That misses the retention loop.

### 6. AI task result navigation is result-first

AI task completion should route users to the exact relevant page and anchor:

- match report result section
- resume versions/result section
- strategy report section
- interview prep section

Buttons should use "查看结果" as the main action and avoid duplicate "打开页面" wording.

Rationale: Users care about the result, not the task mechanics.

Alternative considered: Keep task tray generic. That makes users hunt for outputs.

## Risks / Trade-offs

- [Risk] Frontend-derived workflow state may miss edge cases. -> Mitigation: keep helpers small and tolerate missing data with semantic empty states.
- [Risk] More workflow labels could clutter dense pages. -> Mitigation: emphasize one primary next action per entity.
- [Risk] Static tests cannot validate full user journey. -> Mitigation: add static coverage for classes/copy/handlers and perform manual desktop verification.
- [Risk] Existing users may expect old buttons. -> Mitigation: preserve underlying actions but demote duplicates instead of removing behavior.
