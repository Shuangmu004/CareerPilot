import pytest

from backend.app.ai_cache import MemoryAiCache
from backend.app.ai_engine import load_ai_config, provider_for_config
from backend.app.runtime_config import runtime_config_status, runtime_health_status
from backend.app.schemas import AiCallStatus
from backend.app.seed import seed_if_empty
from backend.app.services import CareerPilotService
from backend.app.store import JsonStore


def test_runtime_status_reports_relational_postgres_and_redis_without_secrets(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CAREERPILOT_STORE", "postgres")
    monkeypatch.setenv("DATABASE_URL", "postgresql://myuser:secret-password@example.test:5432/careerpilot")
    monkeypatch.setenv("REDIS_URL", "redis://:redis-secret@example.test:6379/0")
    monkeypatch.setenv("REDIS_REQUIRED", "true")
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "secret-ai-key")
    monkeypatch.setenv("AI_OUTPUT_MODE", "strict")

    status = runtime_config_status()

    assert status["storage"]["mode"] == "postgres-relational"
    assert status["storage"]["postgres_relational"] is True
    assert status["redis"]["runtime"] in {"redis", "memory-fallback", "not-configured"}
    assert status["redis"]["uses"] == ["ai-cache", "ai-locks", "ai-rate-limit"]
    assert status["production_readiness"]["checks"]["redis"]["ok"] in {True, False}
    serialized = str(status)
    assert "secret-password" not in serialized
    assert "redis-secret" not in serialized
    assert "secret-ai-key" not in serialized
    assert "postgresql://" not in serialized


def test_runtime_health_reports_redis_runtime_without_secret_url(monkeypatch):
    monkeypatch.setenv("REDIS_URL", "redis://:redis-secret@127.0.0.1:1/0")

    health = runtime_health_status(timeout_seconds=0.01)

    assert "redis" in health
    assert "runtime" in health["redis"]
    assert "redis-secret" not in str(health)
    assert "redis://" not in str(health)


def test_redis_runtime_memory_adapter_supports_cache_lock_and_rate_limit():
    from backend.app.redis_runtime import MemoryRedisRuntime

    runtime = MemoryRedisRuntime(namespace="careerpilot:test", enabled=True)
    key = runtime.ai_cache_key(
        provider="openai",
        model="gpt-test",
        purpose="match-report",
        schema_version="v1",
        input_hash="abc123",
    )

    assert key.startswith("careerpilot:test:ai-cache:")
    assert runtime.get_json(key) is None
    runtime.set_json(key, {"ok": True}, ttl_seconds=30)
    assert runtime.get_json(key) == {"ok": True}
    assert runtime.acquire_lock("match-report:1", ttl_seconds=10) is True
    assert runtime.acquire_lock("match-report:1", ttl_seconds=10) is False
    runtime.release_lock("match-report:1")
    assert runtime.acquire_lock("match-report:1", ttl_seconds=10) is True
    assert runtime.increment_rate_limit("openai", limit=2, window_seconds=60)["allowed"] is True
    assert runtime.increment_rate_limit("openai", limit=2, window_seconds=60)["allowed"] is True
    assert runtime.increment_rate_limit("openai", limit=2, window_seconds=60)["allowed"] is False
    assert runtime.health()["status"] == "memory-fallback"


def test_redis_runtime_uses_less_aggressive_default_command_timeout():
    from backend.app.redis_runtime import RedisRuntime

    runtime = RedisRuntime("redis://127.0.0.1:6379/0", namespace="careerpilot:test", ttl_seconds=60)

    assert runtime.command_timeout >= 2.0


def test_production_ai_config_rejects_mock_missing_key_and_fallback(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("AI_PROVIDER", "mock")
    monkeypatch.setenv("AI_OUTPUT_MODE", "strict")
    with pytest.raises(ValueError, match="mock"):
        provider_for_config(load_ai_config())

    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("CAREERPILOT_AI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="API key"):
        provider_for_config(load_ai_config())

    monkeypatch.setenv("OPENAI_API_KEY", "secret-ai-key")
    monkeypatch.setenv("AI_OUTPUT_MODE", "fallback")
    with pytest.raises(ValueError, match="strict"):
        provider_for_config(load_ai_config())


def test_ai_cache_hit_records_sanitized_call_without_provider_call(tmp_path, monkeypatch):
    store = JsonStore(tmp_path / "careerpilot.json")
    seed_if_empty(store)
    cache = MemoryAiCache(enabled=True)
    service = CareerPilotService(
        store,
        ai_config={"provider": "mock", "model": "mock-cache-hit", "output_mode": "strict"},
        ai_cache=cache,
    )
    job = service.list_jobs()[0]
    first = service._analyze_job_with_ai(job)

    def fail_provider(config):
        raise AssertionError("provider should not be called on exact cache hit")

    monkeypatch.setattr("backend.app.services.provider_for_config", fail_provider)
    second = service._analyze_job_with_ai(job)
    calls = service.store.load().ai_call_records

    assert first.id != second.id
    assert calls[-1].cache_hit is True
    assert calls[-1].status == AiCallStatus.completed
    assert "secret" not in str(calls[-1])


def test_ai_provider_failure_records_sanitized_error(tmp_path):
    store = JsonStore(tmp_path / "careerpilot.json")
    seed_if_empty(store)
    service = CareerPilotService(
        store,
        ai_config={"provider": "mock-fail", "model": "mock-fail", "output_mode": "strict"},
    )

    with pytest.raises(RuntimeError):
        service._analyze_job_with_ai(service.list_jobs()[0])

    call = service.store.load().ai_call_records[-1]
    assert call.status == AiCallStatus.failed
    assert call.duration_ms >= 0
    assert "Authorization" not in str(call)
    assert "secret" not in str(call)
