## 1. Baseline And Tests

- [x] 1.1 Add backend tests for AI task acknowledgement and first event timing metadata.
- [x] 1.2 Add backend tests for intermediate exact cache hit/miss behavior for JD summary and resume summary artifacts.
- [x] 1.3 Add backend tests for parallel context fragment preparation and required-vs-optional fragment failure handling.
- [x] 1.4 Add backend tests for model routing tier selection using the current provider as default.
- [x] 1.5 Add frontend static tests for page-local AI progress surfaces in Jobs, Resume Studio, Strategy, and Evidence.
- [x] 1.6 Add frontend static tests that the global task tray is not the primary AI progress layout.

## 2. Latency Metrics And Task Events

- [x] 2.1 Add stage timing fields or metadata helpers for acknowledgement, context preparation, cache lookup, provider call, validation, saving, first event, and total completion.
- [x] 2.2 Emit task events for the standardized latency stages.
- [x] 2.3 Include latency stage summaries in task detail/result responses or runtime observability.
- [x] 2.4 Preserve existing SSE resume, retry, cancellation, and terminal close behavior.

## 3. Page-Local AI Response Experience

- [ ] 3.1 Add a shared page-local AI run surface that renders stage, latest message, process text, retry, cancellation, and result actions.
- [x] 3.2 Replace the global task tray as the primary AI progress UI with page-local surfaces.
- [x] 3.3 Connect Jobs page AI actions to local job/report progress surfaces.
- [x] 3.4 Connect Resume Studio AI suggestions to a local resume AI progress surface.
- [x] 3.5 Connect Strategy page AI actions to local strategy/interview/priority progress surfaces.
- [x] 3.6 Connect Evidence extraction to a local evidence AI progress surface.
- [ ] 3.7 Restore active/recent run state when navigating back to a page.

## 4. Intermediate Exact Cache

- [x] 4.1 Add artifact cache key builders for JD summary, resume summary, evidence packet, application history summary, and prompt context snapshot.
- [x] 4.2 Add helper methods to get/set intermediate artifacts through the existing AI cache abstraction.
- [x] 4.3 Invalidate intermediate cache entries when content hash, update timestamp, schema version, provider tier, or relevant parameters change.
- [ ] 4.4 Record intermediate cache hits/misses in runtime metadata without exposing cache keys to the frontend.

## 5. Parallel Context Preparation

- [ ] 5.1 Extract context fragment builders for job, resume, evidence, application history, match report, and strategy state.
- [ ] 5.2 Run independent context fragments concurrently for match reports.
- [ ] 5.3 Run independent context fragments concurrently for resume suggestions.
- [ ] 5.4 Run independent context fragments concurrently for strategy reports and interview prep packs.
- [x] 5.5 Add bounded missing-context behavior for optional fragments and fail-fast behavior for required fragments.

## 6. Model Routing

- [x] 6.1 Add a model routing configuration layer with deterministic, fast, and full reasoning tiers.
- [x] 6.2 Route local deterministic steps without provider calls.
- [x] 6.3 Route summaries, tags, and lightweight classification through the fast tier.
- [x] 6.4 Route final reasoning outputs through the full tier.
- [ ] 6.5 Record selected route/tier in `AiCallRecord` metadata.

## 7. Safe Pre-Generation

- [ ] 7.1 Add pre-generation trigger for job selection/opening to prepare JD summary artifacts.
- [ ] 7.2 Add pre-generation trigger for resume version selection to prepare resume summary artifacts.
- [ ] 7.3 Add pre-generation trigger for strategy workspace entry to prepare active job/application overview artifacts.
- [ ] 7.4 Ensure pre-generation never creates official AI reports, suggestions, scores, or interview packs without explicit user action.
- [ ] 7.5 Add TTL/throttle controls for pre-generation work.

## 8. Staged Long Outputs

- [ ] 8.1 Define staged schemas for resume suggestions first-stage and detailed-stage outputs.
- [ ] 8.2 Define staged schemas for strategy report summary-stage and detail-stage outputs.
- [ ] 8.3 Persist only validated staged outputs as official records or explicit result stages.
- [ ] 8.4 Update page-local surfaces to show first useful saved result while detailed generation continues.

## 9. Context Budgets

- [ ] 9.1 Add context selection limits for evidence snippets, projects, experiences, applications, and historical reports.
- [ ] 9.2 Add context assembly metadata showing which fragments were included.
- [ ] 9.3 Add tests that large user datasets are trimmed to bounded context before provider calls.

## 10. Verification

- [x] 10.1 Run backend service/task tests covering latency pipeline behavior.
- [x] 10.2 Run frontend static tests covering page-local AI response behavior.
- [ ] 10.3 Run full relevant backend test suite.
- [x] 10.4 Run frontend build.
- [ ] 10.5 Manually verify a slow AI workflow shows immediate page-local progress and a first useful result before detailed completion.
