## Context

CareerPilot has already invested in the hard parts of AI production: durable `ai_tasks`, Redis-backed runtime events, worker processing, exact AI cache, strict structured validation, and `AiCallRecord` observability. The remaining latency problem is mostly pipeline shape and product perception:

- Some workflows wait for large model calls and large JSON outputs before the user sees value.
- Context preparation can be serial and overly broad.
- Cache is strongest for final outputs, but intermediate artifacts are reusable too.
- The UI has had a global task tray concept, but the user now prefers a single page-local experience.

The target design follows common large-product AI patterns: acknowledge immediately, stream progress locally, prepare context in parallel, cache deterministic intermediates, route cheap steps away from large models, precompute likely next inputs, and stage long outputs.

## Goals / Non-Goals

**Goals:**

- Reduce perceived latency by showing page-local progress immediately after the user triggers AI.
- Reduce actual latency by caching intermediate artifacts, parallelizing context preparation, trimming prompt inputs, and routing small tasks to faster processors.
- Preserve durable task execution, SSE resume, cancellation, retry, and result traceability.
- Support staged long outputs: fast summary or top recommendations first, detailed output later.
- Add latency metrics that identify where time is spent.
- Keep strict validation and AI-only production guarantees intact.

**Non-Goals:**

- No WebSocket rewrite.
- No removal of backend `ai_tasks`, worker queue, Redis streams, or `AiCallRecord`.
- No semantic cache for official resume/job outputs in the first version.
- No unvalidated partial result persistence.
- No hidden background provider calls that create official user-facing results without traceability.

## Decisions

### 1. Keep backend tasks, remove global task tray as the primary UX

Backend `ai_tasks` remain the durable execution layer. The frontend should stop treating a global floating task tray as the main AI progress UI. Each page should render its own current AI run surface, using task IDs and SSE under the hood.

Alternative considered: delete `ai_tasks` entirely and make every page call synchronous streaming endpoints. That would lose retry, resume, cancellation, background completion, and worker isolation.

### 2. Standardize a latency pipeline for every AI workflow

Each AI workflow should move through explicit stages:

1. `acknowledged`
2. `preparing_context`
3. `cache_lookup`
4. `model_routing`
5. `calling_model`
6. `streaming_or_generating`
7. `validating_output`
8. `saving_result`
9. `completed`

Frontend can show stages immediately, and backend metrics can measure each stage.

Alternative considered: keep ad hoc messages per workflow. That is cheaper short-term, but it prevents consistent metrics and UI.

### 3. Cache intermediate artifacts with exact keys

The first version should use exact cache only for intermediate artifacts:

- normalized JD summary
- resume version summary
- selected evidence packet
- selected application history summary
- prompt context snapshot
- final validated output, where already supported

Cache keys must include provider/model where relevant, artifact type, schema version, input IDs, update timestamps, and content hash. Semantic similarity cache should remain out of scope for official outputs because resume/job data is high-stakes.

Alternative considered: semantic cache for similar jobs or resumes. It could be faster, but it risks factual contamination.

### 4. Parallelize context preparation before model call

Workflows such as match report, resume suggestions, strategy, interview prep, priority scoring, and evidence extraction should prepare independent context fragments concurrently. A final composer step should assemble the prompt/context only after all fragments resolve or fall back to a bounded missing-context state.

Alternative considered: keep current serial service methods. This is easier to understand, but it makes latency accumulate across independent reads/summaries.

### 5. Route by task complexity

Add a routing layer that classifies a step as:

- deterministic/local: normalization, filtering, selecting evidence, counting, formatting
- fast model: summaries, tagging, short rewrites, classification
- full model: final reasoning, match explanation, strategy, interview prep

The first implementation can use the current provider for all model tiers while preserving the routing interface. Later deployments can map tiers to different models.

Alternative considered: immediately integrate multiple external models. That increases configuration and testing complexity before the routing contract is proven.

### 6. Pre-generate likely context, not official results

Pre-generation should prepare reusable context only:

- when opening a job, prepare JD summary and requirement tags
- when selecting a resume version, prepare resume summary and skills/projects index
- when opening strategy page, prepare active jobs/applications overview

It must not create official reports, suggestions, or interview packs until the user explicitly requests them.

Alternative considered: pre-generate final recommendations. That feels fast but can waste provider calls and create confusing stale results.

### 7. Stage long outputs

Long workflows should deliver a small official first-stage result when possible:

- resume suggestions: top 3 suggestions first, detailed rewrite plan later
- strategy report: short decision summary first, detailed plan later
- interview prep: top questions first, deeper answer guide later

Every persisted stage must pass its own schema validation. Process deltas remain non-official until validated and saved.

Alternative considered: only stream raw text while waiting for one large final JSON. That improves perception but not actual time-to-useful-result.

## Risks / Trade-offs

- [Risk] More cache layers can serve stale context. -> Mitigation: exact keys include update timestamps, schema versions, and content hashes.
- [Risk] Parallel preparation can make errors harder to debug. -> Mitigation: record per-stage timing and per-fragment failure summaries in task events and call metadata.
- [Risk] Model routing adds abstraction before multiple models exist. -> Mitigation: start with a single provider behind tier labels, then swap actual models later.
- [Risk] Pre-generation can waste work. -> Mitigation: only pre-generate small reusable context artifacts with TTL and user/action throttles.
- [Risk] Page-local UI can hide tasks after navigation. -> Mitigation: restore current page run state from active task IDs when returning to the page; keep backend task list available for debugging/settings, not as primary UI.
- [Risk] Staged outputs can confuse users if partial results look final. -> Mitigation: each stage has explicit saved status and official result labels.

## Migration Plan

1. Add latency metrics and tests for acknowledgement, first event, first useful result, and total completion.
2. Shift frontend AI progress from global tray primary display to page-local run surfaces while retaining backend task subscriptions.
3. Add intermediate cache helpers and exact cache keys for JD summaries, resume summaries, evidence packets, and context snapshots.
4. Refactor workflow context preparation into independent fragment builders and run them concurrently.
5. Add model routing interfaces with current provider as default for every tier.
6. Add pre-generation triggers for safe context-only artifacts.
7. Split selected long workflows into staged validated outputs.
8. Verify backend tests, frontend static tests, and targeted manual flows.

Rollback strategy: keep existing task creation, worker execution, and final-output generation paths available. Each new latency layer should be gated or bypassable by configuration so production can fall back to current strict generation behavior.

## Open Questions

- Which model tiers should be configured first once routing exists: current model for all tiers, or a separate fast model for summaries?
- Should staged outputs be new persisted records or fields on existing result records with a `stage`/`detail_status` marker?
- What TTL should intermediate context caches use for local development and production?
