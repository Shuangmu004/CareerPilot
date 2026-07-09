## ADDED Requirements

### Requirement: Redis provides AI runtime cache
The system SHALL use Redis for AI exact-cache storage when Redis is configured.

#### Scenario: AI cache hit from Redis
- **WHEN** an AI request has the same provider, model, purpose, schema version, and normalized input hash as a previous successful request
- **THEN** the system MUST return the cached structured result without calling the external AI provider again

#### Scenario: AI cache miss writes Redis
- **WHEN** an AI request completes successfully and Redis is configured
- **THEN** the system MUST write the validated result to Redis with a bounded TTL and a namespaced key

### Requirement: Redis supports request locking and idempotency
The system SHALL use Redis locks to prevent duplicate concurrent AI generation for the same target context.

#### Scenario: Duplicate generation request
- **WHEN** two requests attempt to generate the same AI artifact for the same input context at the same time
- **THEN** only one request SHOULD call the external provider and the other request MUST wait, reuse the completed result, or return a deterministic in-progress response

### Requirement: Redis supports lightweight AI rate limiting
The system SHALL use Redis counters for configurable AI request rate limits when Redis is configured.

#### Scenario: Rate limit exceeded
- **WHEN** a caller exceeds the configured AI request limit for a provider or endpoint window
- **THEN** the system MUST reject or defer the request with a clear non-secret error and MUST NOT call the external AI provider

### Requirement: Redis availability is reported
The system SHALL report Redis configuration and health without treating Redis as business persistence.

#### Scenario: Redis health check
- **WHEN** `/api/config/health` is requested
- **THEN** the response MUST include whether Redis is configured, reachable, and used for AI cache/lock/rate-limit

#### Scenario: Redis unavailable outside production
- **WHEN** Redis is not configured in local development
- **THEN** the system MAY use an in-memory runtime adapter and MUST report that Redis is not active

#### Scenario: Redis unavailable in production when required
- **WHEN** production configuration marks Redis as required but Redis is unreachable
- **THEN** production readiness MUST fail with a sanitized diagnostic
