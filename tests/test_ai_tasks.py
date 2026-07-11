import json
import os
import time
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.ai_engine import _env, _load_dotenv
from backend.app.ai_cache import MemoryAiCache
from backend.app.main import app, service
from backend.app.redis_runtime import MemoryRedisRuntime, RedisRuntime, RedisRuntimeError
from backend.app.schemas import AiTask, AiTaskCreateIn, AiTaskEvent, AiTaskStatus, AiTaskType
from backend.app.services import CareerPilotService
from backend.app.store import JsonStore


ROOT = Path(__file__).resolve().parents[1]


def configured_redis_url() -> str:
    dotenv = _load_dotenv(ROOT / ".env")
    return os.getenv("TEST_REDIS_URL") or _env("TEST_REDIS_URL", dotenv) or os.getenv("REDIS_URL") or _env("REDIS_URL", dotenv) or ""


def test_ai_task_models_are_durable_status_records():
    task = AiTask(
        task_type=AiTaskType.job_analysis,
        status=AiTaskStatus.queued,
        input_context={"job_id": "job-1"},
        idempotency_key="job-analysis:job-1:model",
        summary="分析岗位 JD",
    )
    event = AiTaskEvent(task_id=task.id, event_id="1-0", event_type="task", status=AiTaskStatus.queued)

    assert task.status == AiTaskStatus.queued
    assert task.can_cancel is True
    assert event.task_id == task.id
    assert task.input_context["job_id"] == "job-1"


def test_ai_task_api_create_list_detail_cancel_retry_and_result():
    client = TestClient(app)
    response = client.post(
        "/api/ai-tasks",
        json={
            "task_type": "job-analysis",
            "input_context": {"job_id": "job-task-test"},
            "summary": "分析岗位",
        },
    )

    assert response.status_code == 200
    created = response.json()
    assert created["task_id"]
    assert created["status"] == "queued"

    listed = client.get("/api/ai-tasks").json()
    assert any(item["id"] == created["task_id"] for item in listed)

    detail = client.get(f"/api/ai-tasks/{created['task_id']}").json()
    assert detail["id"] == created["task_id"]
    assert detail["can_cancel"] is True

    cancel = client.post(f"/api/ai-tasks/{created['task_id']}/cancel")
    assert cancel.status_code == 200
    assert cancel.json()["status"] == "cancelled"

    retry = client.post(f"/api/ai-tasks/{created['task_id']}/retry")
    assert retry.status_code == 200
    assert retry.json()["task_id"] != created["task_id"]

    result = client.get(f"/api/ai-tasks/{created['task_id']}/result")
    assert result.status_code == 404


def test_ai_task_acknowledgement_event_includes_latency_metadata(tmp_path):
    local_service = CareerPilotService(
        JsonStore(tmp_path / "tasks.json"),
        ai_config={"provider": "mock", "model": "mock-latency-v1", "output_mode": "strict"},
        ai_cache=MemoryAiCache(enabled=True),
    )
    local_service.task_runtime = MemoryRedisRuntime(namespace="careerpilot:test", enabled=True)

    created = local_service.create_ai_task(
        AiTaskCreateIn(
            task_type="job-analysis",
            input_context={"job_id": "job-latency"},
            summary="latency acknowledgement",
        )
    )

    detail = local_service.get_ai_task_detail(created.task_id)
    events = local_service.task_runtime.read_task_events(created.task_id)

    assert detail is not None
    assert detail.latency["stages"]["acknowledged_ms"] >= 0
    assert detail.latency["first_event_ms"] >= 0
    assert events[0]["data"]["stage"] == "acknowledged"
    assert events[0]["data"]["latency_ms"] >= 0


def test_ai_task_create_survives_noncritical_event_runtime_failure(tmp_path):
    local_service = CareerPilotService(
        JsonStore(tmp_path / "tasks-event-failure.json"),
        ai_config={"provider": "mock", "model": "mock-latency-v1", "output_mode": "strict"},
        ai_cache=MemoryAiCache(enabled=True),
    )

    class FailingEventRuntime(MemoryRedisRuntime):
        def append_task_event(self, task_id, data):
            raise RedisRuntimeError("TimeoutError")

    local_service.task_runtime = FailingEventRuntime(namespace="careerpilot:test", enabled=True)

    created = local_service.create_ai_task(
        AiTaskCreateIn(
            task_type="job-analysis",
            input_context={"job_id": "job-event-failure"},
            summary="event runtime failure should not fail create",
        )
    )

    detail = local_service.get_ai_task_detail(created.task_id)
    assert created.status == AiTaskStatus.queued
    assert detail is not None
    assert detail.status == AiTaskStatus.queued


def test_ai_task_latency_stage_events_are_recorded_in_detail(tmp_path):
    local_service = CareerPilotService(
        JsonStore(tmp_path / "task-stages.json"),
        ai_config={"provider": "mock", "model": "mock-latency-v1", "output_mode": "strict"},
        ai_cache=MemoryAiCache(enabled=True),
    )
    local_service.task_runtime = MemoryRedisRuntime(namespace="careerpilot:test", enabled=True)
    created = local_service.create_ai_task(AiTaskCreateIn(task_type="match-report", summary="stage timing"))

    for stage in [
        "preparing_context",
        "cache_lookup",
        "model_routing",
        "calling_model",
        "validating_output",
        "saving_result",
        "completed",
    ]:
        local_service.record_ai_task_stage(created.task_id, stage, message=f"{stage} done")

    detail = local_service.get_ai_task_detail(created.task_id)
    events = local_service.task_runtime.read_task_events(created.task_id)

    assert detail is not None
    for key in [
        "preparing_context_ms",
        "cache_lookup_ms",
        "model_routing_ms",
        "calling_model_ms",
        "validating_output_ms",
        "saving_result_ms",
        "completed_ms",
        "total_completion_ms",
    ]:
        assert detail.latency["stages"][key] >= 0
    assert events[-1]["data"]["stage"] == "completed"
    assert events[-1]["data"]["metadata"]["latency"]["stages"]["total_completion_ms"] >= 0


def test_ai_task_api_dedupes_active_contexts():
    client = TestClient(app)
    payload = {
        "task_type": "resume-suggestions",
        "input_context": {"resume_version_id": "version-1", "target_job_id": "job-1"},
        "provider": "mock",
        "model": "mock-model",
        "schema_version": "v1",
        "summary": "生成建议",
    }

    first = client.post("/api/ai-tasks", json=payload).json()
    second = client.post("/api/ai-tasks", json=payload).json()

    assert second["task_id"] == first["task_id"]
    assert second["deduped"] is True


def test_memory_redis_runtime_queue_stream_and_concurrency_helpers():
    runtime = MemoryRedisRuntime(namespace="careerpilot:test", enabled=True)

    runtime.record_worker_heartbeat("worker-1")
    heartbeat = runtime.worker_heartbeat()
    assert heartbeat["worker_id"] == "worker-1"
    assert heartbeat["heartbeat_at"]

    runtime.enqueue_task("task-1")
    runtime.enqueue_task("task-2")
    assert runtime.queue_depth() == 2
    assert runtime.claim_task("worker-1") == "task-1"
    runtime.ack_task("task-1")
    runtime.requeue_task("task-2")
    assert runtime.queue_depth() >= 1

    first_id = runtime.append_task_event("task-1", {"status": "queued"})
    second_id = runtime.append_task_event("task-1", {"status": "running", "delta": "正在"})
    events = runtime.read_task_events("task-1", after_id=first_id)
    assert [event["id"] for event in events] == [second_id]
    waited = runtime.wait_task_events("task-1", after_id=first_id, timeout_ms=20)
    assert [event["id"] for event in waited] == [second_id]

    assert runtime.acquire_concurrency_slot("global", limit=1, ttl_seconds=30) is True
    assert runtime.acquire_concurrency_slot("global", limit=1, ttl_seconds=30) is False
    runtime.release_concurrency_slot("global")
    assert runtime.acquire_concurrency_slot("global", limit=1, ttl_seconds=30) is True


def test_redis_runtime_queue_stream_and_concurrency_when_configured():
    redis_url = configured_redis_url()
    if not redis_url:
        import pytest

        pytest.skip("REDIS_URL/TEST_REDIS_URL 未配置，跳过真实 Redis 集成测试")
    runtime = RedisRuntime(redis_url, namespace=f"careerpilot:test:{int(time.time() * 1000)}", ttl_seconds=60)
    try:
        runtime.enqueue_task("redis-task-1")
        assert runtime.queue_depth() >= 1
        assert runtime.claim_task("worker") == "redis-task-1"
        first = runtime.append_task_event("redis-task-1", {"status": "queued"})
        second = runtime.append_task_event("redis-task-1", {"status": "running"})
        assert [event["id"] for event in runtime.read_task_events("redis-task-1", after_id=first)] == [second]
        assert runtime.acquire_concurrency_slot("global", limit=1, ttl_seconds=30) is True
        assert runtime.acquire_concurrency_slot("global", limit=1, ttl_seconds=30) is False
        runtime.release_concurrency_slot("global")
        runtime.ack_task("redis-task-1")
    except RedisRuntimeError as exc:
        import pytest

        pytest.fail(f"真实 Redis 集成测试失败：{exc}")


def test_ai_task_sse_replays_events_with_last_event_id():
    client = TestClient(app)
    created = client.post(
        "/api/ai-tasks",
        json={"task_type": "career-strategy", "input_context": {"trigger": "manual"}, "summary": "策略报告"},
    ).json()
    task_id = created["task_id"]
    service.task_runtime.append_task_event(task_id, {"event_type": "token", "delta": "第一段"})
    last_id = service.task_runtime.append_task_event(task_id, {"event_type": "token", "delta": "第二段"})
    service.task_runtime.append_task_event(task_id, {"event_type": "task", "status": "succeeded"})

    response = client.get(f"/api/ai-tasks/{task_id}/events", headers={"Last-Event-ID": last_id})

    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]
    assert "succeeded" in response.text
    assert "第一段" not in response.text


def test_ai_task_sse_keeps_running_stream_alive_with_heartbeat():
    client = TestClient(app)
    created = client.post(
        "/api/ai-tasks",
        json={"task_type": "job-priority", "input_context": {"heartbeat_test": time.time()}, "summary": "岗位优先级"},
    ).json()
    task_id = created["task_id"]

    stream = service.stream_ai_task_events(task_id, heartbeat_seconds=0.01, max_idle_seconds=0.03)
    first = next(stream)
    following = []
    for _ in range(4):
        try:
            following.append(next(stream))
        except StopIteration:
            break

    assert "event: snapshot" in first
    assert any("heartbeat" in chunk or "idle-timeout" in chunk for chunk in following)


def test_ai_task_sse_closes_after_terminal_event():
    client = TestClient(app)
    created = client.post(
        "/api/ai-tasks",
        json={"task_type": "job-priority", "input_context": {"terminal": True}, "summary": "岗位优先级终态"},
    ).json()
    task_id = created["task_id"]
    service.task_runtime.append_task_event(task_id, {"event_type": "task", "status": "succeeded"})

    chunks = list(service.stream_ai_task_events(task_id, heartbeat_seconds=0.01, max_idle_seconds=0.03))

    assert any("event: snapshot" in chunk for chunk in chunks)
    assert any("succeeded" in chunk for chunk in chunks)
    assert not any("idle-timeout" in chunk for chunk in chunks)


def test_worker_claims_task_and_emits_terminal_event():
    from backend.app.task_worker import AiTaskWorker

    client = TestClient(app)
    task = client.post(
        "/api/ai-tasks",
        json={"task_type": "job-analysis", "input_context": {"job_id": "missing"}, "summary": "分析缺失岗位"},
    ).json()
    worker = AiTaskWorker(service)

    worker.run_once()

    detail = client.get(f"/api/ai-tasks/{task['task_id']}").json()
    assert detail["status"] in {"failed", "succeeded", "cancelled"}
    events = service.task_runtime.read_task_events(task["task_id"])
    assert any(event["data"].get("status") in {"failed", "succeeded", "cancelled"} for event in events)


def test_task_worker_module_exposes_cli_entrypoint_and_retries(monkeypatch):
    import backend.app.task_worker as task_worker

    assert hasattr(task_worker, "main")
    assert "AI_TASK_TIMEOUT_SECONDS" in task_worker.RUNTIME_ENV_KEYS
    assert "AI_TASK_RETRY_COUNT" in task_worker.RUNTIME_ENV_KEYS


def test_worker_records_runtime_heartbeat_for_idle_health_checks():
    from backend.app.task_worker import AiTaskWorker

    worker = AiTaskWorker(service, worker_id="test-worker-heartbeat")
    worker.run_once()

    heartbeat = service.task_runtime.worker_heartbeat()
    assert heartbeat["worker_id"] == "test-worker-heartbeat"
    assert service.ai_runtime_status()["tasks"]["worker"]["heartbeat_at"]


def test_worker_heartbeat_failure_does_not_stop_queue_processing(monkeypatch):
    from backend.app.task_worker import AiTaskWorker

    class FailingHeartbeatRuntime(MemoryRedisRuntime):
        def record_worker_heartbeat(self, worker_id: str) -> None:
            raise RuntimeError("heartbeat unavailable")

    original_runtime = service.task_runtime
    service.task_runtime = FailingHeartbeatRuntime(namespace="careerpilot:test", enabled=True)
    try:
        worker = AiTaskWorker(service, worker_id="test-worker-heartbeat-failure")
        assert worker.run_once() == 0
        assert service.task_runtime.last_error == "heartbeat unavailable"
    finally:
        service.task_runtime = original_runtime


def test_worker_queue_depth_failure_does_not_stop_worker_poll():
    from backend.app.task_worker import AiTaskWorker

    class FailingQueueDepthRuntime(MemoryRedisRuntime):
        def queue_depth(self) -> int:
            raise RedisRuntimeError("timeout")

    original_runtime = service.task_runtime
    service.task_runtime = FailingQueueDepthRuntime(namespace="careerpilot:test", enabled=True)
    try:
        worker = AiTaskWorker(service, worker_id="test-worker-queue-depth-failure")
        assert worker.run_once() == 0
        assert service.task_runtime.last_error == "timeout"
    finally:
        service.task_runtime = original_runtime


def test_worker_claim_failure_records_error_without_starting_task():
    from backend.app.task_worker import AiTaskWorker

    class FailingClaimRuntime(MemoryRedisRuntime):
        def claim_task(self, worker_id: str, ttl_seconds: int = 60) -> str:
            raise RedisRuntimeError("claim timeout")

    client = TestClient(app)
    original_runtime = service.task_runtime
    runtime = FailingClaimRuntime(namespace="careerpilot:test", enabled=True)
    service.task_runtime = runtime
    try:
        task = client.post(
            "/api/ai-tasks",
            json={"task_type": "job-analysis", "input_context": {"job_id": "missing"}, "summary": "分析缺失岗位"},
        ).json()
        worker = AiTaskWorker(service, worker_id="test-worker-claim-failure")

        assert worker.run_once() == 0
        assert service.task_runtime.last_error == "claim timeout"
        detail = client.get(f"/api/ai-tasks/{task['task_id']}").json()
        assert detail["status"] == "queued"
        assert detail["started_at"] is None
    finally:
        service.task_runtime = original_runtime


def test_worker_forever_continues_after_poll_cycle_failure(monkeypatch):
    from backend.app.task_worker import AiTaskWorker

    worker = AiTaskWorker(service, worker_id="test-worker-loop-failure")
    calls = {"count": 0}
    sleeps = {"count": 0}

    def failing_then_stop():
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("poll exploded")
        raise KeyboardInterrupt()

    def fake_sleep(seconds: float) -> None:
        sleeps["count"] += 1

    monkeypatch.setattr(worker, "run_once", failing_then_stop)
    monkeypatch.setattr("backend.app.task_worker.time.sleep", fake_sleep)

    try:
        worker.run_forever(poll_seconds=0.01)
    except KeyboardInterrupt:
        pass

    assert calls["count"] == 2
    assert sleeps["count"] >= 1
    assert service.task_runtime.last_error == "poll exploded"


def test_task_stream_falls_back_to_task_snapshot_when_events_expired():
    client = TestClient(app)
    created = client.post(
        "/api/ai-tasks",
        json={"task_type": "job-priority", "input_context": {}, "summary": "岗位优先级"},
    ).json()
    task_id = created["task_id"]
    service.update_ai_task(task_id, status=AiTaskStatus.cancelled)
    service.task_runtime._events[task_id] = []

    response = client.get(f"/api/ai-tasks/{task_id}/events", headers={"Last-Event-ID": "9999999999999-9"})

    assert response.status_code == 200
    assert "snapshot" in response.text
    assert task_id in response.text


def test_two_tasks_can_finish_and_resume_event_reading():
    from backend.app.task_worker import AiTaskWorker

    client = TestClient(app)
    first = client.post(
        "/api/ai-tasks",
        json={"task_type": "job-analysis", "input_context": {"job_id": "missing-a"}, "summary": "并发任务 A"},
    ).json()
    second = client.post(
        "/api/ai-tasks",
        json={"task_type": "job-analysis", "input_context": {"job_id": "missing-b"}, "summary": "并发任务 B"},
    ).json()

    worker = AiTaskWorker(service, concurrency=2)
    worker.run_once()

    first_detail = client.get(f"/api/ai-tasks/{first['task_id']}").json()
    second_detail = client.get(f"/api/ai-tasks/{second['task_id']}").json()
    assert first_detail["status"] in {"failed", "succeeded", "cancelled"}
    assert second_detail["status"] in {"failed", "succeeded", "cancelled"}

    events = service.task_runtime.read_task_events(first["task_id"])
    assert events
    resumed = client.get(
        f"/api/ai-tasks/{first['task_id']}/events",
        headers={"Last-Event-ID": events[0]["id"]},
    )
    assert resumed.status_code == 200
    assert first["task_id"] in resumed.text
