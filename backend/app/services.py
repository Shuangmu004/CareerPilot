from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from typing import Any, Dict, Generator, Iterable, List, Optional

from .ai_cache import AiCache, AiCacheError, build_ai_cache
from .ai_engine import (
    AiEngineError,
    InvalidAiOutputError,
    _load_dotenv,
    _env,
    build_match_prompt,
    load_ai_config,
    parse_ai_match_output,
    provider_for_config,
    summarize_input,
    summarize_output,
)
from .schemas import (
    AiCallRecord,
    AiCallStatus,
    AiEngineConfig,
    AiRunStage,
    AiSuggestion,
    AiTask,
    AiTaskCreateIn,
    AiTaskCreateResponse,
    AiTaskDetail,
    AiTaskRetryResponse,
    AiTaskStatus,
    AiTaskType,
    Application,
    ApplicationEvent,
    ApplicationEventIn,
    ApplicationIn,
    ApplicationEventType,
    ApplicationStatus,
    CareerStrategyReport,
    CleanupGeneratedRecordsSummary,
    DashboardSummary,
    EvidenceCandidate,
    EvidenceCandidateAction,
    EvidenceCandidateStatus,
    EvidenceItem,
    EvidenceItemIn,
    EvidenceStatus,
    EvidenceUsage,
    EvidenceType,
    ExportStatus,
    FitAssessment,
    InterviewPrepPack,
    InterviewPrepPackIn,
    JobStatus,
    JobAnalysis,
    JobWorkflowState,
    JobOpportunity,
    JobOpportunityIn,
    JobPriorityScore,
    GenerationStatus,
    MatchEvidence,
    MatchReport,
    MatchReportSource,
    MatchReportStatus,
    PdfExport,
    Resume,
    ResumeContent,
    ResumeIn,
    ResumeVersion,
    ResumeVersionIn,
    ResumeVersionStatus,
    NextAction,
    RouteMetadata,
    RewritePlanItem,
    RewritePriority,
    SuggestionStatus,
    TargetEntity,
    WorkflowOverview,
)
from .store import BaseStore
from .redis_runtime import build_redis_runtime


SKILL_KEYWORDS = [
    "react",
    "javascript",
    "python",
    "fastapi",
    "数据库",
    "sql",
    "postgresql",
    "sqlite",
    "llm",
    "prompt",
    "playwright",
    "pdf",
    "文档",
    "测试",
    "自动化",
    "前端",
    "后端",
    "全栈",
]


def _split_sentences(text: str) -> List[str]:
    normalized = text.replace("\r", "\n").replace("。", "\n").replace("；", "\n")
    return [part.strip(" -\t") for part in normalized.split("\n") if part.strip()]


def _find_keywords(text: str) -> List[str]:
    lower = text.lower()
    found = []
    for keyword in SKILL_KEYWORDS:
        if keyword.lower() in lower:
            found.append(keyword)
    return sorted(set(found), key=found.index)


def _resume_skill_text(content: ResumeContent) -> str:
    values: List[str] = []
    values.extend(content.skills)
    values.append(content.summary)
    for item in content.experience:
        values.append(item.role)
        values.extend(item.bullets)
    for item in content.projects:
        values.append(item.name)
        values.append(item.role)
        values.extend(item.bullets)
    return "\n".join(values).lower()


class CareerPilotService:
    def __init__(self, store: BaseStore, ai_config: Optional[Dict[str, object]] = None, ai_cache: Optional[AiCache] = None):
        self.store = store
        self.ai_config: AiEngineConfig = load_ai_config(ai_config)
        dotenv = _load_dotenv()
        cache_enabled = str(os.getenv("AI_CACHE_ENABLED") or dotenv.get("AI_CACHE_ENABLED") or "false").lower() in {"1", "true", "yes", "on"}
        cache_ttl = int(os.getenv("AI_CACHE_TTL_SECONDS") or dotenv.get("AI_CACHE_TTL_SECONDS") or "1800")
        self.ai_cache = ai_cache or build_ai_cache(_env("REDIS_URL", dotenv), enabled=cache_enabled, ttl_seconds=cache_ttl)
        app_env = self.ai_config.app_env
        redis_required = app_env == "production"
        task_redis_url = _env("REDIS_URL", dotenv) if app_env == "production" else None
        if str(os.getenv("AI_TASK_USE_REDIS") or dotenv.get("AI_TASK_USE_REDIS") or "false").lower() in {"1", "true", "yes", "on"}:
            task_redis_url = _env("REDIS_URL", dotenv)
        self.task_runtime = build_redis_runtime(
            task_redis_url,
            app_env=app_env,
            namespace=f"careerpilot:{app_env}:tasks",
            required=redis_required,
            ttl_seconds=int(os.getenv("AI_TASK_EVENT_TTL_SECONDS") or dotenv.get("AI_TASK_EVENT_TTL_SECONDS") or "3600"),
        )
        self.streaming_enabled = str(os.getenv("AI_STREAMING_ENABLED") or dotenv.get("AI_STREAMING_ENABLED") or "true").lower() not in {"0", "false", "no", "off"}
        self._last_cache_status = "disabled" if not self.ai_cache.enabled else "ready"

    def _completed_stage(self, cache_hit: bool = False) -> str:
        return AiRunStage.completed.value

    def _cache_value(self, schema_version: str, output: Any) -> Dict[str, Any]:
        return {
            "schema_version": schema_version,
            "provider": self.ai_config.provider,
            "model": self.ai_config.model,
            "output": output,
            "created_at": datetime.utcnow().isoformat(),
        }

    def _cached_output(self, key: str, schema_version: str) -> Optional[Any]:
        cached = self._cache_get(key)
        if cached is None:
            return None
        if cached.get("schema_version") != schema_version:
            self._last_cache_status = "schema-mismatch"
            return None
        if "output" not in cached:
            self._last_cache_status = "invalid-cache-value"
            return None
        return cached["output"]

    def _prompt_hash(self, prompt: str) -> str:
        return hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    def _evidence_usage_count(self, evidence_item_id: str) -> int:
        return sum(1 for usage in self.store.load().evidence_usages if usage.evidence_item_id == evidence_item_id)

    def build_ai_cache_key(
        self,
        workflow_type: str,
        prompt_version: str,
        schema_version: str,
        input_versions: Dict[str, str],
        params: Optional[Dict[str, Any]] = None,
    ) -> str:
        payload = {
            "workflow_type": workflow_type,
            "provider": self.ai_config.provider,
            "model": self.ai_config.model,
            "prompt_version": prompt_version,
            "schema_version": schema_version,
            "input_versions": input_versions,
            "params": params or {},
        }
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        return f"careerpilot:ai:{workflow_type}:{digest}"

    def build_ai_artifact_cache_key(
        self,
        artifact_type: str,
        schema_version: str,
        input_versions: Dict[str, str],
        provider_tier: str = "fast",
        params: Optional[Dict[str, Any]] = None,
    ) -> str:
        route = self.select_ai_model_route(provider_tier)
        payload = {
            "artifact_type": artifact_type,
            "schema_version": schema_version,
            "input_versions": input_versions,
            "provider_tier": route["tier"],
            "provider": route["provider"],
            "model": route["model"],
            "params": params or {},
        }
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        return f"careerpilot:ai-artifact:{artifact_type}:{digest}"

    def get_cached_ai_artifact(self, key: str, schema_version: str) -> Optional[Any]:
        cached = self._cache_get(key)
        if cached is None:
            return None
        if cached.get("schema_version") != schema_version:
            self._last_cache_status = "schema-mismatch"
            return None
        return cached.get("output")

    def set_cached_ai_artifact(self, key: str, schema_version: str, output: Any) -> None:
        self._cache_set(
            key,
            {
                "schema_version": schema_version,
                "provider": self.ai_config.provider,
                "model": self.ai_config.model,
                "output": output,
                "created_at": datetime.utcnow().isoformat(),
            },
        )

    def select_ai_model_route(self, step_type: str) -> Dict[str, Any]:
        normalized = step_type.replace("_", "-").lower()
        deterministic_steps = {"deterministic", "local", "filter", "filtering", "sort", "sorting", "count", "format", "formatting", "select", "selection"}
        fast_steps = {"fast", "summary", "summarize", "tag", "tags", "tagging", "classification", "classify", "rewrite-light"}
        if normalized in deterministic_steps:
            return {"tier": "deterministic", "provider_call": False, "provider": None, "model": None}
        if normalized in fast_steps:
            tier = "fast"
        else:
            tier = "full"
        return {"tier": tier, "provider_call": True, "provider": self.ai_config.provider, "model": self.ai_config.model}

    def prepare_context_fragments(self, fragments: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        if not fragments:
            return {"fragments": {}, "missing": {}, "metadata": {"included": []}}
        resolved: Dict[str, Any] = {}
        missing: Dict[str, Dict[str, Any]] = {}
        started = time.perf_counter()
        with ThreadPoolExecutor(max_workers=max(1, len(fragments))) as executor:
            futures = {
                executor.submit(spec["builder"]): (name, bool(spec.get("required", True)))
                for name, spec in fragments.items()
            }
            for future in as_completed(futures):
                name, required = futures[future]
                try:
                    resolved[name] = future.result()
                except Exception as exc:
                    if required:
                        raise RuntimeError(f"required context fragment failed: {name}") from exc
                    missing[name] = {"required": False, "error": str(exc)}
        return {
            "fragments": resolved,
            "missing": missing,
            "metadata": {
                "included": sorted(resolved),
                "missing": sorted(missing),
                "elapsed_ms": int((time.perf_counter() - started) * 1000),
            },
        }

    def _cache_get(self, key: str) -> Optional[Dict[str, Any]]:
        try:
            value = self.ai_cache.get_json(key)
            self._last_cache_status = "hit" if value is not None else "miss"
            return value
        except AiCacheError as exc:
            self._last_cache_status = f"unavailable:{exc}"
            return None

    def _cache_set(self, key: str, value: Dict[str, Any]) -> None:
        try:
            self.ai_cache.set_json(key, value)
        except AiCacheError as exc:
            self._last_cache_status = f"unavailable:{exc}"

    def _worker_heartbeat_status(self, worker_heartbeat: Dict[str, Any]) -> Dict[str, Any]:
        heartbeat_at = worker_heartbeat.get("heartbeat_at")
        age_seconds: Optional[int] = None
        online = False
        if heartbeat_at:
            try:
                parsed = datetime.fromisoformat(str(heartbeat_at).replace("Z", "+00:00"))
                if parsed.tzinfo is not None:
                    parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
                age_seconds = max(int((datetime.utcnow() - parsed).total_seconds()), 0)
                freshness_seconds = max(30, min(int(getattr(self.task_runtime, "ttl_seconds", 60)), 90))
                online = age_seconds <= freshness_seconds
            except ValueError:
                age_seconds = None
                online = False
        return {
            "entrypoint": "python -m backend.app.task_worker",
            "heartbeat_at": heartbeat_at,
            "worker_id": worker_heartbeat.get("worker_id"),
            "online": online,
            "heartbeat_age_seconds": age_seconds,
        }

    def ai_runtime_status(self) -> Dict[str, Any]:
        state = self.store.load()
        calls = sorted(state.ai_call_records, key=lambda item: item.created_at, reverse=True)
        failed = [item for item in state.ai_call_records if item.status == AiCallStatus.failed]
        cache_health = self.ai_cache.health()
        cache_health["last_status"] = self._last_cache_status
        try:
            task_health = self.task_runtime.health()
        except Exception as exc:
            task_health = {
                "enabled": getattr(self.task_runtime, "enabled", False),
                "status": "degraded",
                "namespace": getattr(self.task_runtime, "namespace", ""),
                "ttl_seconds": getattr(self.task_runtime, "ttl_seconds", 0),
                "last_error": str(exc),
            }
        try:
            worker_heartbeat = self.task_runtime.worker_heartbeat()
        except Exception as exc:
            worker_heartbeat = {}
            task_health["status"] = "degraded"
            task_health["last_error"] = str(exc)
        active_tasks = [task for task in state.ai_tasks if task.status in {AiTaskStatus.queued, AiTaskStatus.running}]
        latest_heartbeat = max((task.heartbeat_at for task in active_tasks if task.heartbeat_at), default=None)
        task_health["active_tasks"] = len(active_tasks)
        task_health["worker"] = self._worker_heartbeat_status(worker_heartbeat)
        task_health["worker"]["latest_task_heartbeat_at"] = latest_heartbeat.isoformat() if latest_heartbeat else None
        return {
            "streaming": {"enabled": self.streaming_enabled, "transport": "sse"},
            "cache": cache_health,
            "tasks": task_health,
            "recent_failures": len(failed),
            "recent_calls": [
                {
                    "id": call.id,
                    "purpose": call.purpose,
                    "provider": call.provider,
                    "model": call.model,
                    "status": call.status.value if hasattr(call.status, "value") else str(call.status),
                    "stage": call.stage,
                    "duration_ms": call.duration_ms,
                    "first_event_ms": call.first_event_ms,
                    "cache_hit": call.cache_hit,
                    "streaming_enabled": call.streaming_enabled,
                    "error_message": call.error_message,
                    "created_at": call.created_at.isoformat(),
                }
                for call in calls[:10]
            ],
        }

    def clear_ai_cache(self) -> Dict[str, Any]:
        try:
            deleted = self.ai_cache.clear_namespace("careerpilot:ai")
            self._last_cache_status = "cleared"
            return {"deleted": deleted, "namespace": "careerpilot:ai"}
        except AiCacheError as exc:
            self._last_cache_status = f"unavailable:{exc}"
            return {"deleted": 0, "namespace": "careerpilot:ai", "error": str(exc)}

    def _task_idempotency_key(self, payload: AiTaskCreateIn) -> str:
        provider = payload.provider or self.ai_config.provider
        model = payload.model or self.ai_config.model
        raw = json.dumps(
            {
                "task_type": payload.task_type.value,
                "input_context": payload.input_context,
                "provider": provider,
                "model": model,
                "schema_version": payload.schema_version,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def create_ai_task(self, payload: AiTaskCreateIn) -> AiTaskCreateResponse:
        started = time.perf_counter()
        state = self.store.load()
        key = self._task_idempotency_key(payload)
        for task in state.ai_tasks:
            if task.idempotency_key == key and task.status in {AiTaskStatus.queued, AiTaskStatus.running}:
                return AiTaskCreateResponse(task_id=task.id, status=task.status, deduped=True)
        acknowledged_ms = int((time.perf_counter() - started) * 1000)
        latency = {
            "stages": {"acknowledged_ms": acknowledged_ms},
            "first_event_ms": acknowledged_ms,
            "started_at": datetime.utcnow().isoformat(),
        }
        task = AiTask(
            task_type=payload.task_type,
            status=AiTaskStatus.queued,
            input_context=payload.input_context,
            idempotency_key=key,
            summary=payload.summary,
            requester_id=payload.requester_id,
            session_id=payload.session_id,
            provider=payload.provider or self.ai_config.provider,
            model=payload.model or self.ai_config.model,
            schema_version=payload.schema_version,
            latency=latency,
        )
        state.ai_tasks.append(task)
        self.store.save(state)
        self.task_runtime.enqueue_task(task.id)
        self._append_task_event(
            task.id,
            "task",
            AiTaskStatus.queued,
            "AI task acknowledged and queued.",
            stage=AiRunStage.acknowledged.value,
            progress=0,
            latency_ms=acknowledged_ms,
            metadata={"latency": latency},
        )
        return AiTaskCreateResponse(task_id=task.id, status=task.status, deduped=False)

    def list_ai_tasks(self) -> List[AiTask]:
        return sorted(self.store.load().ai_tasks, key=lambda item: item.created_at, reverse=True)

    def get_ai_task(self, task_id: str) -> Optional[AiTask]:
        return self.store.get_item("ai_tasks", task_id)

    def get_ai_task_detail(self, task_id: str) -> Optional[AiTaskDetail]:
        task = self.get_ai_task(task_id)
        if not task:
            return None
        return AiTaskDetail(**task.model_dump(), route=self.build_ai_result_route(task))

    def delete_ai_task(self, task_id: str) -> bool:
        task = self.get_ai_task(task_id)
        if not task:
            return False
        if task.status in {AiTaskStatus.queued, AiTaskStatus.running}:
            self.cancel_ai_task(task_id)
        self._ack_task_runtime(task_id)
        return self.store.delete_item("ai_tasks", task_id)

    def update_ai_task(self, task_id: str, **updates: Any) -> Optional[AiTask]:
        def update(task: AiTask) -> AiTask:
            return task.model_copy(update={**updates, "updated_at": datetime.utcnow()})

        return self.store.update_item("ai_tasks", task_id, update)

    def record_ai_task_stage(
        self,
        task_id: str,
        stage: str,
        message: str = "",
        progress: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[AiTask]:
        task = self.get_ai_task(task_id)
        if not task:
            return None
        latency = dict(task.latency or {})
        stages = dict(latency.get("stages") or {})
        started_at = latency.get("started_at")
        started = task.created_at
        if started_at:
            try:
                started = datetime.fromisoformat(str(started_at).replace("Z", "+00:00"))
                if started.tzinfo is not None:
                    started = started.astimezone(timezone.utc).replace(tzinfo=None)
            except ValueError:
                started = task.created_at
        elapsed_ms = max(int((datetime.utcnow() - started).total_seconds() * 1000), 0)
        stages[f"{stage}_ms"] = elapsed_ms
        if stage in {AiRunStage.completed.value, AiTaskStatus.succeeded.value}:
            stages["total_completion_ms"] = elapsed_ms
        latency["stages"] = stages
        latency.setdefault("first_event_ms", elapsed_ms)
        updated = self.update_ai_task(task_id, latency=latency)
        event_metadata = {**(metadata or {}), "latency": latency}
        self._append_task_event(
            task_id,
            "task",
            updated.status if updated else task.status,
            message or stage,
            stage=stage,
            progress=progress,
            latency_ms=elapsed_ms,
            metadata=event_metadata,
        )
        return updated

    def cancel_ai_task(self, task_id: str) -> Optional[AiTask]:
        task = self.get_ai_task(task_id)
        if not task:
            return None
        if task.status in {AiTaskStatus.succeeded, AiTaskStatus.failed, AiTaskStatus.cancelled}:
            return task
        updated = self.update_ai_task(task_id, status=AiTaskStatus.cancelled, finished_at=datetime.utcnow(), error_message="用户已取消")
        self._ack_task_runtime(task_id)
        self._append_task_event(task_id, "task", AiTaskStatus.cancelled, "任务已取消。", stage="cancelled", progress=100)
        return updated

    def _ack_task_runtime(self, task_id: str) -> None:
        try:
            self.task_runtime.ack_task(task_id)
        except Exception as exc:
            if hasattr(self.task_runtime, "last_error"):
                self.task_runtime.last_error = exc.__class__.__name__

    def retry_ai_task(self, task_id: str) -> Optional[AiTaskRetryResponse]:
        task = self.get_ai_task(task_id)
        if not task:
            return None
        payload = AiTaskCreateIn(
            task_type=task.task_type,
            input_context={**task.input_context, "retry_seed": datetime.utcnow().isoformat()},
            summary=task.summary,
            requester_id=task.requester_id,
            session_id=task.session_id,
            provider=task.provider,
            model=task.model,
            schema_version=task.schema_version,
        )
        response = self.create_ai_task(payload)
        new_task = self.update_ai_task(response.task_id, retry_of_task_id=task.id, retry_count=task.retry_count + 1)
        return AiTaskRetryResponse(task_id=response.task_id, status=new_task.status if new_task else response.status)

    def get_ai_task_result(self, task_id: str) -> Optional[Dict[str, Any]]:
        task = self.get_ai_task(task_id)
        if not task or not task.result:
            return None
        result = dict(task.result)
        route = self.build_ai_result_route(task)
        if route:
            result["route"] = route.model_dump()
        return result

    def build_ai_result_route(self, task: AiTask) -> Optional[RouteMetadata]:
        result = task.result or {}
        context = task.input_context or {}
        if task.task_type == AiTaskType.match_report:
            report_id = result.get("report_id") or task.result_ref
            job_id = result.get("job_id") or context.get("job_id")
            params = {key: value for key, value in {"job_id": job_id, "report_id": report_id}.items() if value}
            if report_id:
                return RouteMetadata(tab="jobs", anchor="match-report-result", params=params)
        if task.task_type == AiTaskType.resume_suggestions:
            params = {
                key: value
                for key, value in {
                    "resume_version_id": result.get("resume_version_id") or context.get("resume_version_id"),
                    "target_job_id": result.get("target_job_id") or context.get("target_job_id"),
                    "suggestion_ids": result.get("suggestion_ids"),
                }.items()
                if value
            }
            return RouteMetadata(tab="resume-studio", anchor="resume-suggestions-result", params=params)
        if task.task_type == AiTaskType.career_strategy:
            return RouteMetadata(tab="strategy", anchor="strategy-report-result", params={"report_id": task.result_ref} if task.result_ref else {})
        if task.task_type == AiTaskType.interview_prep:
            return RouteMetadata(tab="strategy", anchor="interview-prep-result", params={"pack_id": task.result_ref} if task.result_ref else {})
        return None

    def _append_task_event(
        self,
        task_id: str,
        event_type: str,
        status: Optional[AiTaskStatus],
        message: str,
        stage: str = "",
        delta: Optional[str] = None,
        progress: Optional[int] = None,
        latency_ms: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        payload: Dict[str, Any] = {
            "task_id": task_id,
            "event_type": event_type,
            "message": message,
            "stage": stage,
            "created_at": datetime.utcnow().isoformat(),
        }
        if status:
            payload["status"] = status.value
        if delta is not None:
            payload["delta"] = delta
        if progress is not None:
            payload["progress"] = progress
        if latency_ms is not None:
            payload["latency_ms"] = latency_ms
        if metadata:
            payload["metadata"] = metadata
        try:
            return self.task_runtime.append_task_event(task_id, payload)
        except Exception as exc:
            if hasattr(self.task_runtime, "last_error"):
                self.task_runtime.last_error = exc.__class__.__name__
            return ""

    def stream_ai_task_events(
        self,
        task_id: str,
        after_id: Optional[str] = None,
        heartbeat_seconds: float = 8,
        max_idle_seconds: float = 45,
    ) -> Generator[str, None, None]:
        cursor = after_id
        idle_started = time.time()

        def snapshot_payload(task: AiTask) -> Dict[str, Any]:
            return {
                "task_id": task.id,
                "event_type": "snapshot",
                "status": task.status.value if hasattr(task.status, "value") else str(task.status),
                "stage": task.status.value if hasattr(task.status, "value") else str(task.status),
                "message": task.error_message or task.summary or "任务状态快照。",
                "progress": 100 if task.status in {AiTaskStatus.succeeded, AiTaskStatus.failed, AiTaskStatus.cancelled, AiTaskStatus.stale} else None,
                "created_at": datetime.utcnow().isoformat(),
            }

        task = self.get_ai_task(task_id)
        if task:
            yield f"event: snapshot\ndata: {json.dumps(snapshot_payload(task), ensure_ascii=False, separators=(',', ':'))}\n\n"
            if task.status in {AiTaskStatus.succeeded, AiTaskStatus.failed, AiTaskStatus.cancelled, AiTaskStatus.stale}:
                return

        while True:
            events = self.task_runtime.read_task_events(task_id, after_id=cursor)
            if not events:
                events = self.task_runtime.wait_task_events(
                    task_id,
                    after_id=cursor,
                    timeout_ms=max(int(heartbeat_seconds * 1000), 1),
                )
            if events:
                idle_started = time.time()
                for event in events:
                    cursor = str(event.get("id") or cursor or "")
                    data = dict(event.get("data") or {})
                    event_type = data.get("event_type") or "task"
                    yield f"id: {cursor}\nevent: {event_type}\ndata: {json.dumps(data, ensure_ascii=False, separators=(',', ':'))}\n\n"
                    status = data.get("status")
                    if status in {AiTaskStatus.succeeded.value, AiTaskStatus.failed.value, AiTaskStatus.cancelled.value, AiTaskStatus.stale.value}:
                        return
                continue

            task = self.get_ai_task(task_id)
            if not task:
                return
            if task.status in {AiTaskStatus.succeeded, AiTaskStatus.failed, AiTaskStatus.cancelled, AiTaskStatus.stale}:
                yield f"event: snapshot\ndata: {json.dumps(snapshot_payload(task), ensure_ascii=False, separators=(',', ':'))}\n\n"
                return
            if time.time() - idle_started >= max_idle_seconds:
                yield ": idle-timeout\n\n"
                return
            yield f": heartbeat {datetime.utcnow().isoformat()}\n\n"

    def _mark_stream_call(self, call_id: Optional[str], first_event_ms: int) -> None:
        if not call_id:
            return
        state = self.store.load()
        state.ai_call_records = [
            call.model_copy(update={"streaming_enabled": True, "first_event_ms": first_event_ms, "stage": "completed"})
            if call.id == call_id
            else call
            for call in state.ai_call_records
        ]
        self.store.save(state)

    def _sse_event(self, run_id: str, event_type: str, stage: str, message: str, started: float, delta: Optional[str] = None) -> str:
        payload = {
            "run_id": run_id,
            "event_type": event_type,
            "stage": stage,
            "message": message,
            "elapsed_ms": self._elapsed_ms(started),
        }
        if delta is not None:
            payload["delta"] = delta
        return f"event: {event_type}\ndata: {json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}\n\n"

    def stream_career_strategy_report(self) -> Generator[str, None, None]:
        run_id = f"strategy-{int(time.time() * 1000)}"
        started = time.monotonic()
        first_event_ms = self._elapsed_ms(started)
        yield self._sse_event(run_id, "started", "queued", "AI 正在思考，已创建策略报告任务。", started)
        yield self._sse_event(run_id, "calling_model", "calling_model", "正在调用模型生成策略报告。", started)
        yield self._sse_event(run_id, "streaming", "streaming", "流式生成中。", started, delta="正在分析简历、岗位、匹配报告和投递记录。")
        try:
            report = self.generate_career_strategy_report()
            self._mark_stream_call(report.ai_call_id, first_event_ms)
            yield self._sse_event(run_id, "validating_output", "validating_output", "正在校验 AI 输出结构。", started)
            yield self._sse_event(run_id, "saving_result", "saving_result", "正在保存正式策略报告。", started)
            yield self._sse_event(run_id, "saved", "completed", "策略报告已保存。", started, delta=report.model_dump_json())
        except RuntimeError as exc:
            yield self._sse_event(run_id, "error", "failed", str(exc), started)

    def stream_interview_prep_pack(self, payload: InterviewPrepPackIn) -> Generator[str, None, None]:
        run_id = f"interview-{int(time.time() * 1000)}"
        started = time.monotonic()
        first_event_ms = self._elapsed_ms(started)
        yield self._sse_event(run_id, "started", "queued", "AI 正在思考，已创建面试准备任务。", started)
        yield self._sse_event(run_id, "calling_model", "calling_model", "正在调用模型生成面试准备包。", started)
        yield self._sse_event(run_id, "streaming", "streaming", "流式生成中。", started, delta="正在围绕岗位和简历版本整理问题。")
        try:
            pack = self.generate_interview_prep_pack(payload)
            self._mark_stream_call(pack.ai_call_id, first_event_ms)
            yield self._sse_event(run_id, "validating_output", "validating_output", "正在校验 AI 输出结构。", started)
            yield self._sse_event(run_id, "saving_result", "saving_result", "正在保存正式面试准备包。", started)
            yield self._sse_event(run_id, "saved", "completed", "面试准备包已保存。", started, delta=pack.model_dump_json())
        except (RuntimeError, ValueError) as exc:
            yield self._sse_event(run_id, "error", "failed", str(exc), started)

    def _with_usage_count(self, item: EvidenceItem) -> EvidenceItem:
        return item.model_copy(update={"usage_count": self._evidence_usage_count(item.id)})

    def create_evidence_item(self, payload: EvidenceItemIn, source_candidate_id: Optional[str] = None) -> EvidenceItem:
        item = EvidenceItem(**payload.model_dump(), source_candidate_id=source_candidate_id)
        return self.store.upsert_item("evidence_items", item)

    def list_evidence_items(
        self,
        evidence_type: Optional[str] = None,
        tag: Optional[str] = None,
        related_skill: Optional[str] = None,
        archived: Optional[bool] = False,
    ) -> List[EvidenceItem]:
        items = self.store.load().evidence_items
        if archived is not None:
            items = [item for item in items if (item.archived_at is not None) is archived]
        if evidence_type:
            items = [item for item in items if item.evidence_type.value == evidence_type]
        if tag:
            needle = tag.lower()
            items = [item for item in items if any(current.lower() == needle for current in item.tags)]
        if related_skill:
            needle = related_skill.lower()
            items = [item for item in items if any(current.lower() == needle for current in item.related_skills)]
        return [self._with_usage_count(item) for item in sorted(items, key=lambda entry: entry.updated_at, reverse=True)]

    def get_evidence_item(self, item_id: str) -> Optional[EvidenceItem]:
        item = self.store.get_item("evidence_items", item_id)
        return self._with_usage_count(item) if item else None

    def update_evidence_item(self, item_id: str, payload: EvidenceItemIn) -> Optional[EvidenceItem]:
        def update(item: EvidenceItem) -> EvidenceItem:
            return item.model_copy(update={**payload.model_dump(), "updated_at": datetime.utcnow()})

        updated = self.store.update_item("evidence_items", item_id, update)
        return self._with_usage_count(updated) if updated else None

    def archive_evidence_item(self, item_id: str) -> Optional[EvidenceItem]:
        def update(item: EvidenceItem) -> EvidenceItem:
            return item.model_copy(
                update={
                    "verification_status": EvidenceStatus.archived,
                    "archived_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow(),
                }
            )

        updated = self.store.update_item("evidence_items", item_id, update)
        return self._with_usage_count(updated) if updated else None

    def list_evidence_usage(self, evidence_item_id: str) -> List[EvidenceUsage]:
        return [
            usage for usage in sorted(self.store.load().evidence_usages, key=lambda item: item.created_at, reverse=True)
            if usage.evidence_item_id == evidence_item_id
        ]

    def list_evidence_candidates(self, status: Optional[str] = None) -> List[EvidenceCandidate]:
        candidates = self.store.load().evidence_candidates
        if status:
            candidates = [candidate for candidate in candidates if candidate.status.value == status]
        return sorted(candidates, key=lambda item: item.created_at, reverse=True)

    def _evidence_source_summary(self) -> List[Dict[str, Any]]:
        state = self.store.load()
        sources: List[Dict[str, Any]] = []
        for resume in state.resumes[:3]:
            sources.append(
                {
                    "source_type": "resume",
                    "source_id": resume.id,
                    "title": resume.title,
                    "summary": resume.content.summary[:800],
                    "skills": resume.content.skills[:20],
                    "projects": [project.model_dump(mode="json") for project in resume.content.projects[:3]],
                    "experience": [item.model_dump(mode="json") for item in resume.content.experience[:3]],
                }
            )
        for version in state.versions[-5:]:
            sources.append(
                {
                    "source_type": "resume-version",
                    "source_id": version.id,
                    "title": version.title,
                    "summary": version.content.summary[:800],
                    "skills": version.content.skills[:20],
                }
            )
        for report in state.match_reports[-8:]:
            sources.append(
                {
                    "source_type": "match-report",
                    "source_id": report.id,
                    "score": report.score,
                    "evidence": [item.model_dump(mode="json") for item in report.evidence[:5]],
                    "rewrite_plan": [item.model_dump(mode="json") for item in report.rewrite_plan[:5]],
                }
            )
        for report in state.strategy_reports[-5:]:
            sources.append(
                {
                    "source_type": "career-strategy-report",
                    "source_id": report.id,
                    "direction_analysis": report.direction_analysis[:800],
                    "next_actions": report.next_actions[:8],
                }
            )
        for pack in state.interview_prep_packs[-5:]:
            sources.append(
                {
                    "source_type": "interview-prep-pack",
                    "source_id": pack.id,
                    "technical_questions": pack.technical_questions[:5],
                    "project_deep_dive_questions": pack.project_deep_dive_questions[:5],
                }
            )
        return sources

    def _parse_evidence_candidates(self, raw: Any, ai_call_id: str) -> List[EvidenceCandidate]:
        raw = self._coerce_ai_json(raw)
        raw_candidates = raw.get("candidates", raw) if isinstance(raw, dict) else raw
        if not isinstance(raw_candidates, list):
            raise InvalidAiOutputError("AI 素材抽取输出必须包含 candidates array")
        candidates: List[EvidenceCandidate] = []
        for item in raw_candidates:
            if not isinstance(item, dict):
                raise InvalidAiOutputError("候选素材必须是 JSON object")
            candidates.append(
                EvidenceCandidate(
                    source_type=str(item["source_type"]),
                    source_id=item.get("source_id"),
                    proposed_type=EvidenceType(item["proposed_type"]),
                    title=str(item["title"]),
                    content=str(item["content"]),
                    tags=list(item.get("tags", [])),
                    related_skills=list(item.get("related_skills", [])),
                    confidence=float(item.get("confidence", 0)),
                    ai_call_id=ai_call_id,
                )
            )
        if not candidates:
            raise InvalidAiOutputError("AI 没有返回可确认的候选素材")
        return candidates

    def extract_evidence_candidates(self) -> List[EvidenceCandidate]:
        sources = self._evidence_source_summary()
        if not sources:
            raise RuntimeError("insufficient-data: 请先创建真实简历、版本、匹配报告、策略报告或面试准备包")
        started = time.monotonic()
        provider = provider_for_config(self.ai_config)
        prompt = json.dumps(
            {
                "sources": sources,
                "output_schema": {
                    "candidates": [
                        {
                            "source_type": "resume|resume-version|match-report|career-strategy-report|interview-prep-pack",
                            "source_id": "",
                            "proposed_type": "project-evidence|skill-evidence|star-story|metric-result|personal-highlight",
                            "title": "",
                            "content": "",
                            "tags": ["tag"],
                            "related_skills": ["skill"],
                            "confidence": 0.8,
                        }
                    ]
                },
                "rules": ["只返回 JSON，不要 Markdown。", "只能从输入 sources 中抽取候选，不得编造经历。"],
            },
            ensure_ascii=False,
        )
        call = AiCallRecord(
            purpose="evidence-extraction",
            provider=provider.provider_name,
            model=self.ai_config.model,
            status=AiCallStatus.completed,
            cache_status=self._last_cache_status,
            stage=AiRunStage.calling_model.value,
            input_summary=f"sources={len(sources)}",
        )
        try:
            raw = provider.extract_evidence_candidates(prompt)
            candidates = self._parse_evidence_candidates(raw, call.id)
            call = call.model_copy(
                update={
                    "duration_ms": self._elapsed_ms(started),
                    "output_summary": f"candidates={len(candidates)}",
                    "stage": AiRunStage.completed.value,
                }
            )
            state = self.store.load()
            state.evidence_candidates.extend(candidates)
            state.ai_call_records.append(call)
            self.store.save(state)
            return candidates
        except (AiEngineError, InvalidAiOutputError, KeyError, TypeError, ValueError) as exc:
            failed_call = call.model_copy(
                update={
                    "status": AiCallStatus.failed,
                    "duration_ms": self._elapsed_ms(started),
                    "stage": AiRunStage.failed.value,
                    "error_message": str(exc),
                }
            )
            state = self.store.load()
            state.ai_call_records.append(failed_call)
            self.store.save(state)
            raise RuntimeError(f"AI 素材抽取失败: {exc}") from None

    def accept_evidence_candidate(self, candidate_id: str, action: EvidenceCandidateAction) -> Optional[EvidenceCandidate]:
        state = self.store.load()
        candidate_index = next((index for index, item in enumerate(state.evidence_candidates) if item.id == candidate_id), None)
        if candidate_index is None:
            return None
        candidate = state.evidence_candidates[candidate_index]
        if candidate.status != EvidenceCandidateStatus.pending:
            return candidate
        item = EvidenceItem(
            evidence_type=action.evidence_type or candidate.proposed_type,
            title=action.title or candidate.title,
            content=action.content or candidate.content,
            tags=action.tags if action.tags is not None else candidate.tags,
            related_skills=action.related_skills if action.related_skills is not None else candidate.related_skills,
            source_type=candidate.source_type,
            source_id=candidate.source_id,
            verification_status=EvidenceStatus.user_confirmed,
            source_candidate_id=candidate.id,
        )
        candidate = candidate.model_copy(
            update={
                "status": EvidenceCandidateStatus.accepted,
                "evidence_item_id": item.id,
                "updated_at": datetime.utcnow(),
            }
        )
        state.evidence_candidates[candidate_index] = candidate
        state.evidence_items.append(item)
        self.store.save(state)
        return candidate

    def reject_evidence_candidate(self, candidate_id: str) -> Optional[EvidenceCandidate]:
        def update(candidate: EvidenceCandidate) -> EvidenceCandidate:
            return candidate.model_copy(update={"status": EvidenceCandidateStatus.rejected, "updated_at": datetime.utcnow()})

        return self.store.update_item("evidence_candidates", candidate_id, update)

    def delete_evidence_candidate(self, candidate_id: str) -> bool:
        return self.store.delete_item("evidence_candidates", candidate_id)

    def _select_evidence_for_context(self, text: str = "", skills: Optional[List[str]] = None, tags: Optional[List[str]] = None) -> List[EvidenceItem]:
        state = self.store.load()
        terms = {item.lower() for item in (skills or []) + (tags or []) if item}
        terms.update(part.lower() for part in _find_keywords(text))
        active = [item for item in state.evidence_items if item.archived_at is None]
        if not active:
            return []
        matched = [
            item for item in active
            if terms
            and (
                any(skill.lower() in terms for skill in item.related_skills)
                or any(tag.lower() in terms for tag in item.tags)
                or any(term and term in item.content.lower() for term in terms)
            )
        ]
        return (matched or active)[:3]

    def _evidence_prompt_payload(self, evidence_items: List[EvidenceItem]) -> List[Dict[str, Any]]:
        return [
            {
                "id": item.id,
                "type": item.evidence_type.value,
                "title": item.title,
                "content": item.content[:500],
                "tags": item.tags,
                "related_skills": item.related_skills,
            }
            for item in evidence_items
        ]

    def _record_evidence_usage(self, evidence_item_ids: List[str], target_type: str, target_id: str, purpose: str) -> None:
        if not evidence_item_ids:
            return
        state = self.store.load()
        state.evidence_usages.extend(
            EvidenceUsage(
                evidence_item_id=item_id,
                target_type=target_type,
                target_id=target_id,
                purpose=purpose,
            )
            for item_id in evidence_item_ids
        )
        self.store.save(state)

    def list_jobs(
        self,
        q: Optional[str] = None,
        status: Optional[str] = None,
        archived: Optional[bool] = None,
        analysis: Optional[str] = None,
    ) -> List[JobOpportunity]:
        jobs = self.store.load().jobs
        if q:
            needle = q.lower()
            jobs = [
                job for job in jobs
                if needle in job.company.lower() or needle in job.role.lower() or needle in job.description.lower()
            ]
        if status:
            jobs = [job for job in jobs if job.status.value == status]
        if archived is not None:
            jobs = [job for job in jobs if (job.status == JobStatus.archived) is archived]
        if analysis == "stale":
            jobs = [job for job in jobs if job.analysis_stale]
        elif analysis == "ready":
            jobs = [job for job in jobs if not job.analysis_stale]
        return jobs

    def create_job(self, payload: JobOpportunityIn) -> JobOpportunity:
        job = JobOpportunity(**payload.model_dump(), analysis_stale=True)
        return self.store.upsert_item("jobs", job)

    def update_job(self, job_id: str, payload: JobOpportunityIn) -> Optional[JobOpportunity]:
        def update(job: JobOpportunity) -> JobOpportunity:
            return job.model_copy(
                update={
                    **payload.model_dump(),
                    "analysis_stale": True,
                    "updated_at": datetime.utcnow(),
                }
            )

        return self.store.update_item("jobs", job_id, update)

    def delete_job(self, job_id: str) -> bool:
        return self.store.delete_item("jobs", job_id)

    def get_job(self, job_id: str) -> Optional[JobOpportunity]:
        return self.store.get_item("jobs", job_id)

    def update_job_status(self, job_id: str, status: JobStatus) -> Optional[JobOpportunity]:
        def update(job: JobOpportunity) -> JobOpportunity:
            return job.model_copy(
                update={
                    "status": status,
                    "archived_at": datetime.utcnow() if status == JobStatus.archived else None,
                    "updated_at": datetime.utcnow(),
                }
            )

        return self.store.update_item("jobs", job_id, update)

    def archive_job(self, job_id: str) -> Optional[JobOpportunity]:
        return self.update_job_status(job_id, JobStatus.archived)

    def restore_job(self, job_id: str) -> Optional[JobOpportunity]:
        return self.update_job_status(job_id, JobStatus.active)

    def bulk_analyze_jobs(self) -> dict:
        analyzed = 0
        for job in self.list_jobs(analysis="stale", archived=False):
            if self.analyze_job(job.id):
                analyzed += 1
        return {"analyzed": analyzed}

    def analyze_job(self, job_id: str) -> Optional[JobAnalysis]:
        job = self.get_job(job_id)
        if not job:
            return None
        if self.ai_config.app_env == "production":
            return self._analyze_job_with_ai(job)
        sentences = _split_sentences(job.description)
        keywords = _find_keywords(job.description)
        required = [item for item in keywords if item in {"react", "javascript", "python", "fastapi", "llm", "数据库"}]
        preferred = [item for item in keywords if item not in required]
        analysis = JobAnalysis(
            job_id=job.id,
            requirements=sentences[:5],
            responsibilities=[item for item in sentences if "负责" in item or "构建" in item or "开发" in item][:5],
            required_skills=required or keywords[:4],
            preferred_skills=preferred[:6],
            seniority_signals=[item for item in sentences if "经验" in item or "熟悉" in item or "能够" in item][:4],
            keywords=keywords,
        )
        state = self.store.load()
        state.analyses = [item for item in state.analyses if item.job_id != job.id]
        state.analyses.append(analysis)
        state.jobs = [
            current.model_copy(update={"analysis_id": analysis.id, "analysis_stale": False})
            if current.id == job.id
            else current
            for current in state.jobs
        ]
        self.store.save(state)
        return analysis

    def _coerce_ai_json(self, raw: Any) -> Any:
        if isinstance(raw, str):
            try:
                return json.loads(raw)
            except json.JSONDecodeError as exc:
                raise InvalidAiOutputError(f"AI 输出不是合法 JSON: {exc}") from exc
        return raw

    def _save_job_analysis(self, job: JobOpportunity, analysis: JobAnalysis, call: Optional[AiCallRecord] = None) -> JobAnalysis:
        state = self.store.load()
        state.analyses = [item for item in state.analyses if item.job_id != job.id]
        state.analyses.append(analysis)
        if call:
            state.ai_call_records.append(call)
        state.jobs = [
            current.model_copy(update={"analysis_id": analysis.id, "analysis_stale": False})
            if current.id == job.id
            else current
            for current in state.jobs
        ]
        self.store.save(state)
        return analysis

    def _analyze_job_with_ai(self, job: JobOpportunity) -> JobAnalysis:
        started = time.monotonic()
        cache_key = self.build_ai_cache_key(
            "job-analysis",
            prompt_version="job-analysis-v1",
            schema_version="job-analysis-v1",
            input_versions={"job": job.updated_at.isoformat()},
            params={"job_id": job.id},
        )
        prompt = json.dumps(
            {
                "description": job.description,
                "output_schema": {
                    "requirements": ["requirement sentence"],
                    "responsibilities": ["responsibility"],
                    "required_skills": ["skill"],
                    "preferred_skills": ["skill"],
                    "seniority_signals": ["signal"],
                    "keywords": ["keyword"],
                },
                "rules": ["只返回 JSON，不要 Markdown。", "不得编造岗位描述中不存在的信息。"],
            },
            ensure_ascii=False,
        )
        try:
            cached = self._cached_output(cache_key, "job-analysis-v1")
            provider_name = self.ai_config.provider
            if cached is None:
                provider = provider_for_config(self.ai_config)
                provider_name = provider.provider_name
                raw = self._coerce_ai_json(provider.generate_job_analysis(prompt))
            else:
                raw = cached
            if not isinstance(raw, dict):
                raise InvalidAiOutputError("AI JD 分析输出必须是 JSON object")
            analysis = JobAnalysis(
                job_id=job.id,
                requirements=list(raw.get("requirements", [])),
                responsibilities=list(raw.get("responsibilities", [])),
                required_skills=list(raw.get("required_skills", [])),
                preferred_skills=list(raw.get("preferred_skills", [])),
                seniority_signals=list(raw.get("seniority_signals", [])),
                keywords=list(raw.get("keywords", [])),
                source="ai",
            )
            if cached is None:
                self._cache_set(cache_key, self._cache_value("job-analysis-v1", raw))
            call = AiCallRecord(
                purpose="job-analysis",
                provider=provider_name,
                model=self.ai_config.model,
                status=AiCallStatus.completed,
                duration_ms=self._elapsed_ms(started),
                cache_hit=cached is not None,
                cache_status="hit" if cached is not None else self._last_cache_status,
                stage=self._completed_stage(cached is not None),
                input_summary=f"job={job.company}/{job.role}; description={len(job.description)} chars",
                output_summary=f"requirements={len(analysis.requirements)}; keywords={len(analysis.keywords)}",
            )
            analysis = analysis.model_copy(update={"ai_call_id": call.id})
            return self._save_job_analysis(job, analysis, call)
        except (AiEngineError, InvalidAiOutputError, ValueError) as exc:
            call = AiCallRecord(
                purpose="job-analysis",
                provider=self.ai_config.provider,
                model=self.ai_config.model,
                status=AiCallStatus.failed,
                duration_ms=self._elapsed_ms(started),
                cache_hit=False,
                cache_status=self._last_cache_status,
                stage="failed",
                error_message=str(exc),
                input_summary=f"job={job.company}/{job.role}; description={len(job.description)} chars",
            )
            state = self.store.load()
            state.ai_call_records.append(call)
            self.store.save(state)
            raise RuntimeError(f"AI JD 分析失败: {exc}") from None

    def latest_analysis_for_job(self, job_id: str) -> Optional[JobAnalysis]:
        analyses = [item for item in self.store.load().analyses if item.job_id == job_id]
        return analyses[-1] if analyses else None

    def assess_fit(self, job_id: str, resume_id: str) -> Optional[FitAssessment]:
        analysis = self.latest_analysis_for_job(job_id)
        resume = self.get_resume(resume_id)
        if not analysis or not resume:
            return None
        resume_text = _resume_skill_text(resume.content)
        required = analysis.required_skills + analysis.preferred_skills
        matched = [skill for skill in required if skill.lower() in resume_text]
        missing = [skill for skill in required if skill not in matched]
        denominator = max(len(required), 1)
        score = int((len(matched) / denominator) * 100)
        relevant_sections = []
        if any(skill.lower() in resume.content.summary.lower() for skill in matched):
            relevant_sections.append("summary")
        if resume.content.projects:
            relevant_sections.append("projects")
        if resume.content.experience:
            relevant_sections.append("experience")
        recommendations = [
            f"补充或强化关键词：{skill}" for skill in missing[:4]
        ] or ["当前简历与岗位关键词匹配良好，可进一步强化量化成果。"]
        return FitAssessment(
            job_id=job_id,
            resume_id=resume_id,
            score=score,
            matched_skills=matched,
            missing_skills=missing,
            relevant_sections=relevant_sections,
            recommendations=recommendations,
        )

    def create_match_report(self, job_id: str, resume_id: str) -> Optional[MatchReport]:
        job = self.get_job(job_id)
        resume = self.get_resume(resume_id)
        if not job or not resume:
            return None
        analysis = self.latest_analysis_for_job(job_id)
        if not analysis or job.analysis_stale:
            analysis = self.analyze_job(job_id)
        if not analysis:
            return None

        input_summary = summarize_input(job, analysis, resume)
        started = time.monotonic()
        provider_name = self.ai_config.provider
        try:
            provider = provider_for_config(self.ai_config)
            provider_name = provider.provider_name
            prompt = build_match_prompt(job, analysis, resume)
            cache_key = self.build_ai_cache_key(
                "match-report",
                prompt_version="match-report-v1",
                schema_version="match-report-v1",
                input_versions={
                    "job": job.updated_at.isoformat(),
                    "analysis": analysis.created_at.isoformat(),
                    "resume": resume.updated_at.isoformat(),
                },
                params={"job_id": job.id, "resume_id": resume.id, "prompt_hash": self._prompt_hash(prompt)},
            )
            cached = self._cached_output(cache_key, "match-report-v1")
            raw_report = cached if cached is not None else provider.generate_match_report(prompt)
            parsed = self.parse_ai_match_output(raw_report)
            if cached is None:
                self._cache_set(cache_key, self._cache_value("match-report-v1", self._coerce_ai_json(raw_report)))
            report = parsed.model_copy(
                update={
                    "job_id": job_id,
                    "resume_id": resume_id,
                    "source": MatchReportSource.ai,
                    "generation_status": GenerationStatus.completed,
                    "provider": provider_name,
                    "model": self.ai_config.model,
                }
            )
            call = AiCallRecord(
                provider=provider_name,
                model=self.ai_config.model,
                status=AiCallStatus.completed,
                duration_ms=self._elapsed_ms(started),
                cache_hit=cached is not None,
                cache_status="hit" if cached is not None else self._last_cache_status,
                stage=self._completed_stage(cached is not None),
                input_summary=input_summary,
                output_summary=summarize_output(report),
                related_report_id=report.id,
            )
            report = report.model_copy(update={"ai_call_id": call.id})
            self._save_match_report_with_call(report, call)
            return report
        except (AiEngineError, InvalidAiOutputError, ValueError) as exc:
            fallback_reason = str(exc)
            if self.ai_config.output_mode == "strict":
                report = self._build_failed_match_report(
                    job_id,
                    resume_id,
                    provider=provider_name,
                    model=self.ai_config.model,
                    fallback_reason=fallback_reason,
                )
                call = AiCallRecord(
                    provider=provider_name,
                    model=self.ai_config.model,
                    status=AiCallStatus.failed,
                    duration_ms=self._elapsed_ms(started),
                    stage=AiRunStage.failed.value,
                    error_message=fallback_reason,
                    input_summary=input_summary,
                    related_report_id=report.id,
                )
                report = report.model_copy(update={"ai_call_id": call.id})
                self._save_match_report_with_call(report, call)
                return report

            if not self.ai_config.fallback_enabled:
                return None
            report = self._build_rules_match_report(
                job_id,
                resume_id,
                analysis,
                resume.content,
                source=MatchReportSource.rules,
                generation_status=GenerationStatus.fallback,
                provider=provider.provider_name,
                model=self.ai_config.model,
                fallback_reason=fallback_reason,
            )
            call = AiCallRecord(
                provider=provider.provider_name,
                model=self.ai_config.model,
                status=AiCallStatus.fallback,
                duration_ms=self._elapsed_ms(started),
                stage=AiRunStage.failed.value,
                error_message=fallback_reason,
                input_summary=input_summary,
                output_summary=summarize_output(report),
                related_report_id=report.id,
            )
            report = report.model_copy(update={"ai_call_id": call.id})
            self._save_match_report_with_call(report, call)
            return report

    def _build_failed_match_report(
        self,
        job_id: str,
        resume_id: str,
        provider: Optional[str],
        model: Optional[str],
        fallback_reason: str,
    ) -> MatchReport:
        return MatchReport(
            job_id=job_id,
            resume_id=resume_id,
            score=0,
            matched_requirements=[],
            missing_requirements=[],
            evidence=[],
            risks=["AI 生成失败，请稍后重试。"],
            rewrite_plan=[],
            source=MatchReportSource.ai,
            generation_status=GenerationStatus.failed,
            provider=provider,
            model=model,
            fallback_reason=fallback_reason,
        )

    def _build_rules_match_report(
        self,
        job_id: str,
        resume_id: str,
        analysis: JobAnalysis,
        content: ResumeContent,
        source: MatchReportSource = MatchReportSource.rules,
        generation_status: GenerationStatus = GenerationStatus.completed,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        fallback_reason: Optional[str] = None,
    ) -> MatchReport:

        resume_text = _resume_skill_text(content)
        requirements = analysis.required_skills + analysis.preferred_skills
        if not requirements:
            requirements = analysis.keywords[:6]
        matched = [item for item in requirements if item.lower() in resume_text]
        missing = [item for item in requirements if item not in matched]
        score = int((len(matched) / max(len(requirements), 1)) * 100)
        evidence = self._build_match_evidence(matched, content)
        risks = [f"简历中缺少或弱化了岗位要求：{item}" for item in missing[:4]]
        if not risks:
            risks = ["关键技能覆盖较好，建议继续补充量化结果和业务影响。"]
        rewrite_plan = self._build_rewrite_plan(analysis, content, missing)
        return MatchReport(
            job_id=job_id,
            resume_id=resume_id,
            score=score,
            matched_requirements=matched,
            missing_requirements=missing,
            evidence=evidence,
            risks=risks,
            rewrite_plan=rewrite_plan,
            source=source,
            generation_status=generation_status,
            provider=provider,
            model=model,
            fallback_reason=fallback_reason,
        )

    def _save_match_report_with_call(self, report: MatchReport, call: Optional[AiCallRecord]) -> None:
        state = self.store.load()
        state.match_reports.append(report)
        if call:
            state.ai_call_records.append(call)
        self.store.save(state)

    def list_match_reports(
        self,
        job_id: Optional[str] = None,
        resume_id: Optional[str] = None,
        source: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[MatchReport]:
        reports = self.store.load().match_reports
        if job_id:
            reports = [report for report in reports if report.job_id == job_id]
        if resume_id:
            reports = [report for report in reports if report.resume_id == resume_id]
        if source:
            reports = [report for report in reports if report.source.value == source]
        if status:
            reports = [report for report in reports if report.status.value == status]
        else:
            reports = [report for report in reports if report.status != MatchReportStatus.deleted]
        return reports

    def get_match_report(self, report_id: str) -> Optional[MatchReport]:
        return self.store.get_item("match_reports", report_id)

    def get_ai_call_record(self, call_id: str) -> Optional[AiCallRecord]:
        return self.store.get_item("ai_call_records", call_id)

    def _strategy_source_payload(self, include_archived: bool = False) -> Dict[str, Any]:
        state = self.store.load()
        jobs = state.jobs if include_archived else [job for job in state.jobs if job.status != JobStatus.archived]
        return {
            "resumes": [
                {
                    "id": resume.id,
                    "title": resume.title,
                    "summary": resume.content.summary,
                    "skills": resume.content.skills[:20],
                    "projects": [project.model_dump(mode="json") for project in resume.content.projects[:3]],
                }
                for resume in state.resumes[:3]
            ],
            "jobs": [
                {
                    "id": job.id,
                    "company": job.company,
                    "role": job.role,
                    "status": job.status.value,
                    "description": job.description[:900],
                    "analysis_id": job.analysis_id,
                }
                for job in jobs[:20]
            ],
            "match_reports": [
                {
                    "id": report.id,
                    "job_id": report.job_id,
                    "resume_id": report.resume_id,
                    "score": report.score,
                    "missing_requirements": report.missing_requirements[:8],
                    "risks": report.risks[:5],
                    "generation_status": report.generation_status.value,
                }
                for report in state.match_reports[-10:]
            ],
            "applications": [
                {
                    "id": application.id,
                    "job_id": application.job_id,
                    "status": application.status.value,
                    "resume_version_id": application.resume_version_id,
                    "follow_up_date": application.follow_up_date.isoformat() if application.follow_up_date else None,
                }
                for application in state.applications[-30:]
            ],
            "application_events": [
                {
                    "application_id": event.application_id,
                    "event_type": event.event_type.value,
                    "title": event.title,
                    "due_date": event.due_date.isoformat() if event.due_date else None,
                }
                for event in state.application_events[-30:]
            ],
        }

    def _ensure_strategy_data(self, payload: Dict[str, Any]) -> None:
        if not payload["resumes"] or not (payload["jobs"] or payload["applications"]):
            raise RuntimeError("insufficient-data: 请先创建真实简历、岗位或投递记录")

    def generate_career_strategy_report(self) -> CareerStrategyReport:
        payload = self._strategy_source_payload()
        self._ensure_strategy_data(payload)
        started = time.monotonic()
        evidence_items = self._select_evidence_for_context(
            text=json.dumps(payload, ensure_ascii=False),
            skills=[skill for resume in payload["resumes"] for skill in resume.get("skills", [])],
        )
        evidence_item_ids = [item.id for item in evidence_items]
        prompt = json.dumps(
            {
                **payload,
                "evidence_items": self._evidence_prompt_payload(evidence_items),
                "output_schema": {
                    "direction_analysis": "",
                    "resume_gaps": ["gap"],
                    "application_strategy": ["strategy"],
                    "risks": ["risk"],
                    "next_actions": ["action"],
                },
                "rules": ["只返回 JSON，不要 Markdown。", "不得编造不存在的投递记录、公司或项目。"],
            },
            ensure_ascii=False,
        )
        try:
            provider = provider_for_config(self.ai_config)
            provider_name = provider.provider_name
            cache_key = self.build_ai_cache_key(
                "career-strategy",
                prompt_version="career-strategy-v1",
                schema_version="career-strategy-v1",
                input_versions={
                    "payload": self._prompt_hash(json.dumps(payload, sort_keys=True, ensure_ascii=False)),
                    "evidence": ",".join(f"{item.id}:{item.updated_at.isoformat()}" for item in evidence_items),
                },
                params={"prompt_hash": self._prompt_hash(prompt)},
            )
            cached = self._cached_output(cache_key, "career-strategy-v1")
            raw = cached if cached is not None else self._coerce_ai_json(provider.generate_career_strategy(prompt))
            if not isinstance(raw, dict):
                raise InvalidAiOutputError("AI 求职策略输出必须是 JSON object")
            if not isinstance(raw.get("direction_analysis"), str):
                raise InvalidAiOutputError("AI 求职策略 direction_analysis 必须是字符串")
            if cached is None:
                self._cache_set(cache_key, self._cache_value("career-strategy-v1", raw))
            report = CareerStrategyReport(
                direction_analysis=str(raw["direction_analysis"]),
                resume_gaps=list(raw.get("resume_gaps", [])),
                application_strategy=list(raw.get("application_strategy", [])),
                risks=list(raw.get("risks", [])),
                next_actions=list(raw.get("next_actions", [])),
                source="ai",
                generation_status=GenerationStatus.completed,
                provider=provider_name,
                model=self.ai_config.model,
                evidence_item_ids=evidence_item_ids,
            )
            call = AiCallRecord(
                purpose="career-strategy",
                provider=provider_name,
                model=self.ai_config.model,
                status=AiCallStatus.completed,
                duration_ms=self._elapsed_ms(started),
                cache_hit=cached is not None,
                cache_status="hit" if cached is not None else self._last_cache_status,
                stage=self._completed_stage(cached is not None),
                input_summary=f"resumes={len(payload['resumes'])}; jobs={len(payload['jobs'])}; applications={len(payload['applications'])}",
                output_summary=f"actions={len(report.next_actions)}; risks={len(report.risks)}",
                related_report_id=report.id,
            )
            report = report.model_copy(update={"ai_call_id": call.id})
            state = self.store.load()
            state.strategy_reports.append(report)
            state.ai_call_records.append(call)
            self.store.save(state)
            self._record_evidence_usage(evidence_item_ids, "career-strategy-report", report.id, "strategy-grounding")
            return report
        except (AiEngineError, InvalidAiOutputError, KeyError, TypeError, ValueError) as exc:
            call = AiCallRecord(
                purpose="career-strategy",
                provider=self.ai_config.provider,
                model=self.ai_config.model,
                status=AiCallStatus.failed,
                duration_ms=self._elapsed_ms(started),
                stage=AiRunStage.failed.value,
                error_message=str(exc),
                input_summary=f"resumes={len(payload['resumes'])}; jobs={len(payload['jobs'])}; applications={len(payload['applications'])}",
            )
            state = self.store.load()
            state.ai_call_records.append(call)
            self.store.save(state)
            raise RuntimeError(f"AI 求职策略生成失败: {exc}") from None

    def list_career_strategy_reports(self) -> List[CareerStrategyReport]:
        return sorted(self.store.load().strategy_reports, key=lambda item: item.created_at, reverse=True)

    def get_career_strategy_report(self, report_id: str) -> Optional[CareerStrategyReport]:
        return self.store.get_item("strategy_reports", report_id)

    def generate_job_priority_scores(self, include_archived: bool = False) -> List[JobPriorityScore]:
        payload = self._strategy_source_payload(include_archived=include_archived)
        self._ensure_strategy_data(payload)
        started = time.monotonic()
        prompt = json.dumps(
            {
                **payload,
                "output_schema": {
                    "scores": [
                        {
                            "job_id": "",
                            "priority_bucket": "优先投递|改简历后投递|暂不建议投递",
                            "score": 0,
                            "reason": "",
                            "blocking_gaps": ["gap"],
                            "recommended_next_action": "",
                        }
                    ]
                },
                "rules": ["只返回 JSON，不要 Markdown。", "只能为输入 jobs 中存在的 job_id 评分。"],
            },
            ensure_ascii=False,
        )
        jobs_by_id = {job["id"]: job for job in payload["jobs"]}
        try:
            provider = provider_for_config(self.ai_config)
            provider_name = provider.provider_name
            raw = self._coerce_ai_json(provider.generate_job_priority_scores(prompt))
            raw_scores = raw.get("scores", raw) if isinstance(raw, dict) else raw
            if not isinstance(raw_scores, list):
                raise InvalidAiOutputError("AI 岗位优先级输出必须包含 scores array")
            scores: List[JobPriorityScore] = []
            for item in raw_scores:
                job = jobs_by_id.get(item["job_id"])
                if not job:
                    continue
                scores.append(
                    JobPriorityScore(
                        job_id=item["job_id"],
                        company=job["company"],
                        role=job["role"],
                        priority_bucket=item["priority_bucket"],
                        score=item["score"],
                        reason=item["reason"],
                        blocking_gaps=list(item.get("blocking_gaps", [])),
                        recommended_next_action=item["recommended_next_action"],
                        source="ai",
                        generation_status=GenerationStatus.completed,
                        provider=provider_name,
                        model=self.ai_config.model,
                    )
                )
            if not scores:
                raise InvalidAiOutputError("AI 岗位优先级没有返回可保存的岗位评分")
            call = AiCallRecord(
                purpose="job-priority",
                provider=provider_name,
                model=self.ai_config.model,
                status=AiCallStatus.completed,
                duration_ms=self._elapsed_ms(started),
                cache_status=self._last_cache_status,
                stage=AiRunStage.completed.value,
                input_summary=f"jobs={len(payload['jobs'])}; resumes={len(payload['resumes'])}",
                output_summary=f"scores={len(scores)}",
            )
            scores = [score.model_copy(update={"ai_call_id": call.id}) for score in scores]
            state = self.store.load()
            state.job_priority_scores.extend(scores)
            state.ai_call_records.append(call)
            self.store.save(state)
            return scores
        except (AiEngineError, InvalidAiOutputError, KeyError, TypeError, ValueError) as exc:
            call = AiCallRecord(
                purpose="job-priority",
                provider=self.ai_config.provider,
                model=self.ai_config.model,
                status=AiCallStatus.failed,
                duration_ms=self._elapsed_ms(started),
                stage=AiRunStage.failed.value,
                error_message=str(exc),
                input_summary=f"jobs={len(payload['jobs'])}; resumes={len(payload['resumes'])}",
            )
            state = self.store.load()
            state.ai_call_records.append(call)
            self.store.save(state)
            raise RuntimeError(f"AI 岗位优先级生成失败: {exc}") from None

    def list_latest_job_priority_scores(self) -> List[JobPriorityScore]:
        latest: Dict[str, JobPriorityScore] = {}
        for score in sorted(self.store.load().job_priority_scores, key=lambda item: item.created_at):
            latest[score.job_id] = score
        return sorted(latest.values(), key=lambda item: item.created_at, reverse=True)

    def generate_interview_prep_pack(self, payload: InterviewPrepPackIn) -> InterviewPrepPack:
        job = self.get_job(payload.job_id)
        version = self.get_resume_version(payload.resume_version_id)
        if not job or not version:
            raise ValueError("岗位或简历版本不存在")
        started = time.monotonic()
        match_reports = [
            report for report in self.list_match_reports(job_id=job.id, resume_id=version.resume_id)
            if report.generation_status != GenerationStatus.failed
        ]
        evidence_items = self._select_evidence_for_context(
            text=f"{job.role}\n{job.description}\n{version.content.summary}",
            skills=version.content.skills,
        )
        evidence_item_ids = [item.id for item in evidence_items]
        prompt = json.dumps(
            {
                "job": job.model_dump(mode="json"),
                "resume_version": version.model_dump(mode="json"),
                "job_analysis": (self.latest_analysis_for_job(job.id).model_dump(mode="json") if self.latest_analysis_for_job(job.id) else None),
                "match_report": match_reports[-1].model_dump(mode="json") if match_reports else None,
                "evidence_items": self._evidence_prompt_payload(evidence_items),
                "output_schema": {
                    "technical_questions": ["question"],
                    "project_deep_dive_questions": ["question"],
                    "behavioral_questions": ["question"],
                    "self_introduction_outline": ["point"],
                    "interviewer_questions": ["question"],
                    "weak_point_defense_notes": ["note"],
                },
                "rules": ["只返回 JSON，不要 Markdown。", "必须基于输入岗位和简历版本，不得生成泛泛建议。"],
            },
            ensure_ascii=False,
        )
        try:
            provider = provider_for_config(self.ai_config)
            provider_name = provider.provider_name
            cache_key = self.build_ai_cache_key(
                "interview-prep",
                prompt_version="interview-prep-v1",
                schema_version="interview-prep-v1",
                input_versions={
                    "job": job.updated_at.isoformat(),
                    "resume_version": version.created_at.isoformat(),
                    "match_report": match_reports[-1].id if match_reports else "none",
                    "evidence": ",".join(f"{item.id}:{item.updated_at.isoformat()}" for item in evidence_items),
                },
                params={"job_id": job.id, "resume_version_id": version.id, "prompt_hash": self._prompt_hash(prompt)},
            )
            cached = self._cached_output(cache_key, "interview-prep-v1")
            raw = cached if cached is not None else self._coerce_ai_json(provider.generate_interview_prep_pack(prompt))
            if not isinstance(raw, dict):
                raise InvalidAiOutputError("AI 面试准备输出必须是 JSON object")
            if cached is None:
                self._cache_set(cache_key, self._cache_value("interview-prep-v1", raw))
            pack = InterviewPrepPack(
                job_id=job.id,
                resume_version_id=version.id,
                technical_questions=list(raw["technical_questions"]),
                project_deep_dive_questions=list(raw.get("project_deep_dive_questions", [])),
                behavioral_questions=list(raw.get("behavioral_questions", [])),
                self_introduction_outline=list(raw.get("self_introduction_outline", [])),
                interviewer_questions=list(raw.get("interviewer_questions", [])),
                weak_point_defense_notes=list(raw.get("weak_point_defense_notes", [])),
                source="ai",
                generation_status=GenerationStatus.completed,
                provider=provider_name,
                model=self.ai_config.model,
                evidence_item_ids=evidence_item_ids,
            )
            call = AiCallRecord(
                purpose="interview-prep",
                provider=provider_name,
                model=self.ai_config.model,
                status=AiCallStatus.completed,
                duration_ms=self._elapsed_ms(started),
                cache_hit=cached is not None,
                cache_status="hit" if cached is not None else self._last_cache_status,
                stage=self._completed_stage(cached is not None),
                input_summary=f"job={job.company}/{job.role}; resume_version={version.id}",
                output_summary=f"technical={len(pack.technical_questions)}; behavioral={len(pack.behavioral_questions)}",
                related_report_id=pack.id,
            )
            pack = pack.model_copy(update={"ai_call_id": call.id})
            state = self.store.load()
            state.interview_prep_packs.append(pack)
            state.ai_call_records.append(call)
            self.store.save(state)
            self._record_evidence_usage(evidence_item_ids, "interview-prep-pack", pack.id, "interview-grounding")
            return pack
        except (AiEngineError, InvalidAiOutputError, KeyError, TypeError, ValueError) as exc:
            call = AiCallRecord(
                purpose="interview-prep",
                provider=self.ai_config.provider,
                model=self.ai_config.model,
                status=AiCallStatus.failed,
                duration_ms=self._elapsed_ms(started),
                stage=AiRunStage.failed.value,
                error_message=str(exc),
                input_summary=f"job={job.company}/{job.role}; resume_version={version.id}",
            )
            state = self.store.load()
            state.ai_call_records.append(call)
            self.store.save(state)
            raise RuntimeError(f"AI 面试准备生成失败: {exc}") from None

    def list_interview_prep_packs(
        self,
        job_id: Optional[str] = None,
        resume_version_id: Optional[str] = None,
    ) -> List[InterviewPrepPack]:
        packs = self.store.load().interview_prep_packs
        if job_id:
            packs = [pack for pack in packs if pack.job_id == job_id]
        if resume_version_id:
            packs = [pack for pack in packs if pack.resume_version_id == resume_version_id]
        return sorted(packs, key=lambda item: item.created_at, reverse=True)

    def get_interview_prep_pack(self, pack_id: str) -> Optional[InterviewPrepPack]:
        return self.store.get_item("interview_prep_packs", pack_id)

    def delete_career_strategy_report(self, report_id: str) -> bool:
        return self.store.delete_item("strategy_reports", report_id)

    def delete_job_priority_score(self, score_id: str) -> bool:
        return self.store.delete_item("job_priority_scores", score_id)

    def delete_interview_prep_pack(self, pack_id: str) -> bool:
        return self.store.delete_item("interview_prep_packs", pack_id)

    def delete_match_report(self, report_id: str) -> bool:
        def update(report: MatchReport) -> MatchReport:
            return report.model_copy(update={"status": MatchReportStatus.deleted})

        return self.store.update_item("match_reports", report_id, update) is not None

    def retry_match_report(self, report_id: str) -> Optional[MatchReport]:
        report = self.get_match_report(report_id)
        if not report:
            return None
        retried = self.create_match_report(report.job_id, report.resume_id)
        if not retried:
            return None
        updated = retried.model_copy(update={"source_report_id": report.id, "retry_count": report.retry_count + 1})
        state = self.store.load()
        state.match_reports = [updated if item.id == updated.id else item for item in state.match_reports]
        self.store.save(state)
        return updated

    def parse_ai_match_output(self, raw: Any) -> MatchReport:
        return parse_ai_match_output(raw)

    def _elapsed_ms(self, started: float) -> int:
        return max(int((time.monotonic() - started) * 1000), 0)

    def create_tailored_version_from_report(self, report_id: str) -> Optional[ResumeVersion]:
        report = self.get_match_report(report_id)
        if not report:
            return None
        if report.generation_status == GenerationStatus.failed:
            return None
        resume = self.get_resume(report.resume_id)
        job = self.get_job(report.job_id)
        if not resume or not job:
            return None
        content = resume.content.model_copy(deep=True)
        for item in report.rewrite_plan:
            content = self._apply_rewrite_item(content, item)
        version = ResumeVersion(
            resume_id=resume.id,
            target_job_id=job.id,
            title=f"{job.role} 匹配定制版",
            content=content,
            template_settings=resume.template_settings,
        )
        state = self.store.load()
        state.versions.append(version)
        state.match_reports = [
            current.model_copy(update={"resume_version_id": version.id})
            if current.id == report.id
            else current
            for current in state.match_reports
        ]
        self.store.save(state)
        return version

    def _build_match_evidence(self, matched: List[str], content: ResumeContent) -> List[MatchEvidence]:
        evidence: List[MatchEvidence] = []
        summary_lower = content.summary.lower()
        for skill in matched[:6]:
            section = "skills" if any(skill.lower() == item.lower() for item in content.skills) else "summary"
            excerpt = skill if section == "skills" else content.summary
            if skill.lower() in summary_lower or section == "skills":
                evidence.append(MatchEvidence(job_requirement=skill, resume_section=section, excerpt=excerpt))
        if not evidence and content.projects:
            evidence.append(
                MatchEvidence(
                    job_requirement="项目经验",
                    resume_section="projects.0",
                    excerpt=content.projects[0].bullets[0] if content.projects[0].bullets else content.projects[0].name,
                )
            )
        return evidence

    def _build_rewrite_plan(self, analysis: JobAnalysis, content: ResumeContent, missing: List[str]) -> List[RewritePlanItem]:
        focus = missing[:3] or analysis.required_skills[:3] or analysis.keywords[:3]
        requirement = "、".join(focus) if focus else "岗位核心要求"
        plan = [
            RewritePlanItem(
                target_section="summary",
                original=content.summary,
                proposed=self._improve_summary(content.summary, focus),
                rationale="摘要需要直接回应岗位关键词，让招聘方快速看到材料匹配度。",
                job_requirement=requirement,
                priority=RewritePriority.high if missing else RewritePriority.medium,
            )
        ]
        if content.projects:
            project = content.projects[0]
            original = project.bullets[0] if project.bullets else project.name
            plan.append(
                RewritePlanItem(
                    target_section="project",
                    original=original,
                    proposed=f"{original.rstrip('。')}，突出 {requirement} 相关技术选型、业务目标和可量化结果。",
                    rationale="项目 bullet 需要把动作、技术和结果连接起来，支撑岗位要求。",
                    job_requirement=requirement,
                    priority=RewritePriority.high,
                )
            )
        if content.experience:
            experience = content.experience[0]
            original = experience.bullets[0] if experience.bullets else experience.role
            plan.append(
                RewritePlanItem(
                    target_section="experience",
                    original=original,
                    proposed=f"{original.rstrip('。')}，并补充与 {requirement} 相关的协作、交付和质量指标。",
                    rationale="经历 bullet 需要补足岗位能力证据，而不仅是职责描述。",
                    job_requirement=requirement,
                    priority=RewritePriority.medium,
                )
            )
        if content.education:
            education = content.education[0]
            original = " / ".join(part for part in [education.school, education.degree, education.major] if part)
            plan.append(
                RewritePlanItem(
                    target_section="education",
                    original=original,
                    proposed=f"{original.rstrip('。')}，补充与 {requirement} 相关的课程、科研或工程实践证据。",
                    rationale="教育经历可用于补充岗位基础能力，但不得编造不存在的课程或成果。",
                    job_requirement=requirement,
                    priority=RewritePriority.low,
                )
            )
        if missing:
            plan.append(
                RewritePlanItem(
                    target_section="skills",
                    original=", ".join(content.skills),
                    proposed=", ".join([*content.skills, *[item for item in missing if item not in content.skills]]),
                    rationale="技能区需要补齐岗位关键词，但应确保用户确实具备相关能力。",
                    job_requirement=requirement,
                    priority=RewritePriority.medium,
                )
            )
        return plan

    def _apply_rewrite_item(self, content: ResumeContent, item: RewritePlanItem) -> ResumeContent:
        if item.target_section == "summary":
            return content.model_copy(update={"summary": item.proposed})
        if item.target_section == "skills":
            skills = [part.strip() for part in item.proposed.split(",") if part.strip()]
            return content.model_copy(update={"skills": skills})
        if item.target_section in {"project", "projects.0.bullets.0"} and content.projects:
            projects = list(content.projects)
            project = projects[0]
            bullets = list(project.bullets)
            if bullets:
                bullets[0] = item.proposed
            else:
                bullets.append(item.proposed)
            projects[0] = project.model_copy(update={"bullets": bullets})
            return content.model_copy(update={"projects": projects})
        if item.target_section in {"experience", "experience.0.bullets.0"} and content.experience:
            experience_items = list(content.experience)
            experience = experience_items[0]
            bullets = list(experience.bullets)
            if bullets:
                bullets[0] = item.proposed
            else:
                bullets.append(item.proposed)
            experience_items[0] = experience.model_copy(update={"bullets": bullets})
            return content.model_copy(update={"experience": experience_items})
        if item.target_section == "education" and content.education:
            education_items = list(content.education)
            education = education_items[0]
            education_items[0] = education.model_copy(update={"major": item.proposed})
            return content.model_copy(update={"education": education_items})
        return content

    def list_resumes(self) -> List[Resume]:
        return self.store.load().resumes

    def get_resume(self, resume_id: str) -> Optional[Resume]:
        return self.store.get_item("resumes", resume_id)

    def create_resume(self, payload: ResumeIn) -> Resume:
        return self.store.upsert_item("resumes", Resume(**payload.model_dump()))

    def update_resume(self, resume_id: str, payload: ResumeIn) -> Optional[Resume]:
        def update(resume: Resume) -> Resume:
            return resume.model_copy(
                update={
                    "title": payload.title,
                    "content": payload.content,
                    "template_settings": payload.template_settings,
                    "updated_at": datetime.utcnow(),
                }
            )

        return self.store.update_item("resumes", resume_id, update)

    def delete_resume(self, resume_id: str) -> bool:
        state = self.store.load()
        if any(version.resume_id == resume_id for version in state.versions):
            return False
        if any(report.resume_id == resume_id for report in state.match_reports):
            return False
        next_resumes = [resume for resume in state.resumes if resume.id != resume_id]
        if len(next_resumes) == len(state.resumes):
            return False
        state.resumes = next_resumes
        self.store.save(state)
        return True

    def create_resume_version(self, payload: ResumeVersionIn) -> ResumeVersion:
        version = ResumeVersion(**payload.model_dump())
        return self.store.upsert_item("versions", version)

    def list_resume_versions(self) -> List[ResumeVersion]:
        return self.store.load().versions

    def get_resume_version(self, version_id: str) -> Optional[ResumeVersion]:
        return self.store.get_item("versions", version_id)

    def update_resume_version(self, version_id: str, payload: ResumeVersionIn) -> Optional[ResumeVersion]:
        def update(version: ResumeVersion) -> ResumeVersion:
            return version.model_copy(
                update={
                    "resume_id": payload.resume_id,
                    "target_job_id": payload.target_job_id,
                    "title": payload.title,
                    "content": payload.content,
                    "template_settings": payload.template_settings,
                }
            )

        return self.store.update_item("versions", version_id, update)

    def copy_resume_version(self, version_id: str) -> Optional[ResumeVersion]:
        version = self.get_resume_version(version_id)
        if not version:
            return None
        copied = ResumeVersion(
            resume_id=version.resume_id,
            target_job_id=version.target_job_id,
            title=f"{version.title} 副本",
            content=version.content,
            template_settings=version.template_settings,
            parent_version_id=version.id,
            source="copy",
        )
        return self.store.upsert_item("versions", copied)

    def rename_resume_version(self, version_id: str, title: str) -> Optional[ResumeVersion]:
        def update(version: ResumeVersion) -> ResumeVersion:
            return version.model_copy(update={"title": title})

        return self.store.update_item("versions", version_id, update)

    def delete_resume_version(self, version_id: str) -> bool:
        state = self.store.load()
        if any(application.resume_version_id == version_id for application in state.applications):
            return False
        next_versions = [version for version in state.versions if version.id != version_id]
        if len(next_versions) == len(state.versions):
            return False
        state.versions = next_versions
        self.store.save(state)
        return True

    def rollback_resume_version(self, version_id: str) -> Optional[ResumeVersion]:
        version = self.get_resume_version(version_id)
        if not version:
            return None
        rollback = ResumeVersion(
            resume_id=version.resume_id,
            target_job_id=version.target_job_id,
            title=f"{version.title} 回滚版本",
            content=version.content,
            template_settings=version.template_settings,
            parent_version_id=version.id,
            source="rollback",
        )
        return self.store.upsert_item("versions", rollback)

    def generate_suggestions(self, resume_version_id: str, target_job_id: Optional[str], prompt_intent: str) -> List[AiSuggestion]:
        version = self.get_resume_version(resume_version_id)
        if not version:
            return []
        return self._generate_ai_suggestions(version, target_job_id, prompt_intent)

    def _generate_ai_suggestions(self, version: ResumeVersion, target_job_id: Optional[str], prompt_intent: str) -> List[AiSuggestion]:
        started = time.monotonic()
        analysis = self.latest_analysis_for_job(target_job_id) if target_job_id else None
        evidence_items = self._select_evidence_for_context(
            text=version.content.summary,
            skills=version.content.skills + (analysis.required_skills[:5] if analysis else []),
        )
        evidence_item_ids = [item.id for item in evidence_items]
        prompt = json.dumps(
            {
                "resume": version.content.model_dump(mode="json"),
                "job_analysis": analysis.model_dump(mode="json") if analysis else None,
                "prompt_intent": prompt_intent,
                "evidence_items": self._evidence_prompt_payload(evidence_items),
                "output_schema": {
                    "suggestions": [
                        {
                            "source_section": "summary|skills|project|experience|education",
                            "original": "必须完全来自 resume 当前内容",
                            "proposed": "只优化表达，不编造新事实",
                            "rationale": "说明该建议如何贴合岗位或提升可读性",
                        }
                    ]
                },
                "rules": ["只返回 JSON，不要 Markdown。", "不得编造简历中不存在的事实。"],
                "minimum_items": 1,
                "maximum_items": 5,
                "empty_output_policy": "即使简历已经较好，也必须返回至少 1 条轻量表达优化建议；不得返回空数组。",
            },
            ensure_ascii=False,
        )
        try:
            provider = provider_for_config(self.ai_config)
            provider_name = provider.provider_name
            raw = self._coerce_ai_json(provider.generate_resume_suggestions(prompt))
            if isinstance(raw, dict):
                raw = raw.get("suggestions", [])
            if not isinstance(raw, list):
                raise InvalidAiOutputError("AI 简历建议输出必须是 JSON array")
            if not raw:
                raise InvalidAiOutputError("AI 简历建议至少返回一条建议")
            suggestions = [
                AiSuggestion(
                    resume_version_id=version.id,
                    target_job_id=target_job_id,
                    source_section=item["source_section"],
                    original=item["original"],
                    proposed=item["proposed"],
                    rationale=item["rationale"],
                    prompt_intent=prompt_intent,
                    evidence_item_ids=evidence_item_ids,
                )
                for item in raw
            ]
            call = AiCallRecord(
                purpose="resume-suggestions",
                provider=provider_name,
                model=self.ai_config.model,
                status=AiCallStatus.completed,
                duration_ms=self._elapsed_ms(started),
                cache_status=self._last_cache_status,
                stage=AiRunStage.completed.value,
                input_summary=f"resume_version={version.id}; target_job={target_job_id or 'none'}",
                output_summary=f"suggestions={len(suggestions)}",
            )
            suggestions = [suggestion.model_copy(update={"ai_call_id": call.id}) for suggestion in suggestions]
            state = self.store.load()
            state.suggestions.extend(suggestions)
            state.ai_call_records.append(call)
            self.store.save(state)
            for suggestion in suggestions:
                self._record_evidence_usage(evidence_item_ids, "ai-suggestion", suggestion.id, "resume-suggestion-grounding")
            return suggestions
        except (AiEngineError, InvalidAiOutputError, KeyError, TypeError, ValueError) as exc:
            call = AiCallRecord(
                purpose="resume-suggestions",
                provider=self.ai_config.provider,
                model=self.ai_config.model,
                status=AiCallStatus.failed,
                duration_ms=self._elapsed_ms(started),
                stage=AiRunStage.failed.value,
                error_message=str(exc),
                input_summary=f"resume_version={version.id}; target_job={target_job_id or 'none'}",
            )
            state = self.store.load()
            state.ai_call_records.append(call)
            self.store.save(state)
            raise RuntimeError(f"AI 简历建议生成失败: {exc}") from None

    def _improve_summary(self, summary: str, missing: Iterable[str]) -> str:
        keywords = "、".join(missing)
        suffix = f"重点突出 {keywords} 等岗位相关能力。" if keywords else "重点突出 AI 应用落地、工程质量和用户体验。"
        return f"{summary.rstrip('。')}。{suffix}"

    def update_suggestion_status(self, suggestion_id: str, status: SuggestionStatus) -> Optional[AiSuggestion]:
        state = self.store.load()
        target = None
        for index, suggestion in enumerate(state.suggestions):
            if suggestion.id == suggestion_id:
                target = suggestion.model_copy(update={"status": status})
                state.suggestions[index] = target
                break
        if not target:
            return None
        if status == SuggestionStatus.accepted:
            state.versions = [
                self._apply_suggestion_to_version(version, target)
                if version.id == target.resume_version_id
                else version
                for version in state.versions
            ]
        self.store.save(state)
        return target

    def _apply_suggestion_to_version(self, version: ResumeVersion, suggestion: AiSuggestion) -> ResumeVersion:
        content = version.content.model_copy(deep=True)
        if suggestion.source_section == "summary":
            content.summary = suggestion.proposed
        elif suggestion.source_section in {"project", "projects.0.bullets.0"} and content.projects:
            project = content.projects[0]
            bullets = list(project.bullets)
            if bullets:
                bullets[0] = suggestion.proposed
            else:
                bullets.append(suggestion.proposed)
            content.projects[0] = project.model_copy(update={"bullets": bullets})
        elif suggestion.source_section in {"experience", "experience.0.bullets.0"} and content.experience:
            experience = content.experience[0]
            bullets = list(experience.bullets)
            if bullets:
                bullets[0] = suggestion.proposed
            else:
                bullets.append(suggestion.proposed)
            content.experience[0] = experience.model_copy(update={"bullets": bullets})
        elif suggestion.source_section == "education" and content.education:
            education = content.education[0]
            content.education[0] = education.model_copy(update={"major": suggestion.proposed})
        return version.model_copy(update={"content": content})

    def list_suggestions(
        self,
        resume_version_id: Optional[str] = None,
        target_job_id: Optional[str] = None,
        status: Optional[str] = None,
        include_untraceable: bool = False,
    ) -> List[AiSuggestion]:
        suggestions = self.store.load().suggestions
        if not include_untraceable:
            suggestions = [suggestion for suggestion in suggestions if suggestion.ai_call_id]
        if resume_version_id:
            suggestions = [suggestion for suggestion in suggestions if suggestion.resume_version_id == resume_version_id]
        if target_job_id:
            suggestions = [suggestion for suggestion in suggestions if suggestion.target_job_id == target_job_id]
        if status:
            suggestions = [suggestion for suggestion in suggestions if suggestion.status.value == status]
        return suggestions

    def delete_suggestion(self, suggestion_id: str) -> bool:
        return self.store.delete_item("suggestions", suggestion_id)

    def create_pdf_export(self, resume_version_id: str, exports_dir: Path) -> PdfExport:
        version = self.get_resume_version(resume_version_id)
        export = PdfExport(resume_version_id=resume_version_id)
        if not version:
            export.status = ExportStatus.failed
            export.error_message = "简历版本不存在"
            return self.store.upsert_item("exports", export)
        exports_dir = exports_dir.resolve()
        exports_dir.mkdir(parents=True, exist_ok=True)
        html_path = exports_dir / f"{export.id}.html"
        pdf_path = exports_dir / f"{export.id}.pdf"
        html_path.write_text(render_resume_html(version), encoding="utf-8")
        try:
            self._render_pdf(html_path, pdf_path)
            export.status = ExportStatus.completed
            export.file_path = str(pdf_path)
        except Exception as exc:
            export.status = ExportStatus.failed
            export.file_path = str(html_path)
            export.error_message = f"PDF 生成失败，已保留 HTML 预览文件：{exc}"
        state = self.store.load()
        state.exports.append(export)
        state.versions = [
            current.model_copy(update={"export_status": export.status})
            if current.id == resume_version_id
            else current
            for current in state.versions
        ]
        self.store.save(state)
        return export

    def _render_pdf(self, html_path: Path, pdf_path: Path) -> None:
        try:
            from playwright.sync_api import sync_playwright
        except Exception as exc:
            self._render_pdf_with_system_chrome(html_path, pdf_path)
            return

        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page()
                page.goto(html_path.as_uri(), wait_until="networkidle")
                page.pdf(
                    path=str(pdf_path),
                    format="A4",
                    print_background=True,
                    margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
                )
                browser.close()
        except Exception:
            self._render_pdf_with_system_chrome(html_path, pdf_path)

    def _render_pdf_with_system_chrome(self, html_path: Path, pdf_path: Path) -> None:
        chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        if not chrome.exists():
            raise RuntimeError("Playwright 浏览器不可用，且未找到系统 Chrome")
        subprocess.run(
            [
                str(chrome),
                "--headless",
                "--disable-gpu",
                "--no-sandbox",
                f"--print-to-pdf={pdf_path}",
                html_path.as_uri(),
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def list_exports(self) -> List[PdfExport]:
        return self.store.load().exports

    def delete_pdf_export(self, export_id: str, exports_dir: Path) -> bool:
        state = self.store.load()
        target = next((item for item in state.exports if item.id == export_id), None)
        if not target:
            return False
        if target.file_path:
            try:
                path = Path(target.file_path).resolve()
                root = exports_dir.resolve()
                if path.is_file() and path.is_relative_to(root):
                    path.unlink(missing_ok=True)
            except Exception:
                pass
        state.exports = [item for item in state.exports if item.id != export_id]
        self.store.save(state)
        return True

    def list_applications(self) -> List[Application]:
        return self.store.load().applications

    def get_application(self, application_id: str) -> Optional[Application]:
        return self.store.get_item("applications", application_id)

    def create_application(self, payload: ApplicationIn) -> Application:
        return self.store.upsert_item("applications", Application(**payload.model_dump()))

    def update_application(self, application_id: str, payload: ApplicationIn) -> Optional[Application]:
        before = self.store.get_item("applications", application_id)

        def update(application: Application) -> Application:
            return application.model_copy(update={**payload.model_dump(), "updated_at": datetime.utcnow()})

        updated = self.store.update_item("applications", application_id, update)
        if updated and before and before.status != updated.status:
            self.create_application_event(
                application_id,
                ApplicationEventIn(
                    event_type="status-change",
                    title=f"状态变更为 {updated.status.value}",
                    detail=f"{before.status.value} -> {updated.status.value}",
                ),
            )
        return updated

    def delete_application(self, application_id: str) -> bool:
        state = self.store.load()
        if not any(application.id == application_id for application in state.applications):
            return False
        state.applications = [application for application in state.applications if application.id != application_id]
        state.application_events = [event for event in state.application_events if event.application_id != application_id]
        self.store.save(state)
        return True

    def list_application_events(self, application_id: str) -> List[ApplicationEvent]:
        return sorted(
            [event for event in self.store.load().application_events if event.application_id == application_id],
            key=lambda event: event.created_at,
        )

    def create_application_event(self, application_id: str, payload: ApplicationEventIn) -> Optional[ApplicationEvent]:
        if not self.store.get_item("applications", application_id):
            return None
        event = ApplicationEvent(application_id=application_id, **payload.model_dump())
        state = self.store.load()
        state.application_events.append(event)
        self.store.save(state)
        return event

    def get_application_event(self, event_id: str) -> Optional[ApplicationEvent]:
        return self.store.get_item("application_events", event_id)

    def update_application_event(self, event_id: str, payload: ApplicationEventIn) -> Optional[ApplicationEvent]:
        def update(event: ApplicationEvent) -> ApplicationEvent:
            return event.model_copy(update=payload.model_dump())

        return self.store.update_item("application_events", event_id, update)

    def delete_application_event(self, event_id: str) -> bool:
        return self.store.delete_item("application_events", event_id)

    def restore_evidence_item(self, item_id: str) -> Optional[EvidenceItem]:
        def update(item: EvidenceItem) -> EvidenceItem:
            return item.model_copy(
                update={
                    "verification_status": EvidenceStatus.user_confirmed,
                    "archived_at": None,
                    "updated_at": datetime.utcnow(),
                }
            )

        return self.store.update_item("evidence_items", item_id, update)

    def delete_evidence_item(self, item_id: str) -> bool:
        state = self.store.load()
        if any(usage.evidence_item_id == item_id for usage in state.evidence_usages):
            return False
        next_items = [item for item in state.evidence_items if item.id != item_id]
        if len(next_items) == len(state.evidence_items):
            return False
        state.evidence_items = next_items
        self.store.save(state)
        return True

    def cleanup_generated_records(self, dry_run: bool = True) -> Dict[str, Any]:
        state = self.store.load()
        untraceable_suggestions = [item for item in state.suggestions if not item.ai_call_id]
        degraded_match_reports = [
            item
            for item in state.match_reports
            if item.source == MatchReportSource.rules or item.generation_status == GenerationStatus.fallback
        ]
        degraded_strategy_reports = [
            item for item in state.strategy_reports if item.generation_status == GenerationStatus.fallback or not item.ai_call_id
        ]
        degraded_job_priority_scores = [
            item for item in state.job_priority_scores if item.generation_status == GenerationStatus.fallback or not item.ai_call_id
        ]
        degraded_interview_prep_packs = [
            item for item in state.interview_prep_packs if item.generation_status == GenerationStatus.fallback or not item.ai_call_id
        ]
        summary = CleanupGeneratedRecordsSummary(
            dry_run=dry_run,
            untraceable_suggestions=len(untraceable_suggestions),
            degraded_match_reports=len(degraded_match_reports),
            degraded_strategy_reports=len(degraded_strategy_reports),
            degraded_job_priority_scores=len(degraded_job_priority_scores),
            degraded_interview_prep_packs=len(degraded_interview_prep_packs),
            total=(
                len(untraceable_suggestions)
                + len(degraded_match_reports)
                + len(degraded_strategy_reports)
                + len(degraded_job_priority_scores)
                + len(degraded_interview_prep_packs)
            ),
        )
        if dry_run:
            return summary.model_dump()
        state.suggestions = [item for item in state.suggestions if item.ai_call_id]
        state.match_reports = [item for item in state.match_reports if item not in degraded_match_reports]
        state.strategy_reports = [item for item in state.strategy_reports if item not in degraded_strategy_reports]
        state.job_priority_scores = [item for item in state.job_priority_scores if item not in degraded_job_priority_scores]
        state.interview_prep_packs = [item for item in state.interview_prep_packs if item not in degraded_interview_prep_packs]
        state.metadata["last_generated_cleanup"] = summary.model_dump()
        self.store.save(state)
        return summary.model_dump()

    def generated_records_audit(self) -> Dict[str, Any]:
        return self.cleanup_generated_records(dry_run=True)

    def _latest_match_report_for_job(self, state: Any, job_id: str) -> Optional[MatchReport]:
        reports = [
            report
            for report in state.match_reports
            if report.job_id == job_id and report.status == MatchReportStatus.active
        ]
        return max(reports, key=lambda item: item.created_at, default=None)

    def _tailored_version_for_job(self, state: Any, job_id: str, report: Optional[MatchReport]) -> Optional[ResumeVersion]:
        if report and report.resume_version_id:
            linked = next(
                (version for version in state.versions if version.id == report.resume_version_id and version.status == ResumeVersionStatus.active),
                None,
            )
            if linked:
                return linked
        versions = [
            version
            for version in state.versions
            if version.target_job_id == job_id and version.status == ResumeVersionStatus.active
        ]
        return max(versions, key=lambda item: item.created_at, default=None)

    def _application_for_job(self, state: Any, job_id: str) -> Optional[Application]:
        applications = [application for application in state.applications if application.job_id == job_id]
        return max(applications, key=lambda item: item.updated_at, default=None)

    def _follow_up_for_application(self, state: Any, application: Optional[Application]) -> Dict[str, Any]:
        if not application:
            return {"status": "missing"}
        events = [
            event
            for event in state.application_events
            if event.application_id == application.id and event.event_type == ApplicationEventType.follow_up
        ]
        next_event = min(
            [event for event in events if event.due_date],
            key=lambda item: item.due_date or date.max,
            default=None,
        )
        if application.follow_up_date:
            return {
                "status": "scheduled",
                "follow_up_date": application.follow_up_date,
                "application_id": application.id,
                "event_id": next_event.id if next_event else None,
                "title": next_event.title if next_event else "跟进提醒",
            }
        if next_event:
            return {
                "status": "scheduled",
                "follow_up_date": next_event.due_date,
                "application_id": application.id,
                "event_id": next_event.id,
                "title": next_event.title,
            }
        return {"status": "missing", "application_id": application.id}

    def _next_action_for_job_parts(
        self,
        job: JobOpportunity,
        analysis_state: Dict[str, Any],
        match_report_state: Dict[str, Any],
        tailored_resume_state: Dict[str, Any],
        application_state: Dict[str, Any],
        follow_up_state: Dict[str, Any],
    ) -> NextAction:
        if analysis_state.get("status") != "ready":
            return NextAction(
                id=f"analyze-job:{job.id}",
                priority=20,
                type="analyze-job",
                title="分析岗位",
                description="先提取岗位关键词、技能与职责，后续才能生成匹配报告。",
                target_entity=TargetEntity(type="job", id=job.id),
                route=RouteMetadata(tab="jobs", anchor="job-analysis", params={"job_id": job.id}),
            )
        if match_report_state.get("status") != "ready":
            return NextAction(
                id=f"generate-match-report:{job.id}",
                priority=30,
                type="generate-match-report",
                title="生成匹配报告",
                description="基于岗位和主简历生成匹配度、风险与改写计划。",
                target_entity=TargetEntity(type="job", id=job.id),
                route=RouteMetadata(tab="jobs", anchor="match-report-action", params={"job_id": job.id}),
            )
        if tailored_resume_state.get("status") != "ready":
            return NextAction(
                id=f"create-tailored-resume:{job.id}",
                priority=40,
                type="create-tailored-resume",
                title="生成定制版简历",
                description="根据匹配报告生成面向该岗位的简历版本。",
                target_entity=TargetEntity(type="match_report", id=match_report_state.get("report_id") or job.id),
                route=RouteMetadata(
                    tab="resume-studio",
                    anchor="tailored-resume-action",
                    params={"job_id": job.id, "report_id": match_report_state.get("report_id")},
                ),
            )
        if application_state.get("status") == "missing":
            return NextAction(
                id=f"create-application:{job.id}",
                priority=50,
                type="create-application",
                title="创建投递记录",
                description="把岗位加入投递管道，便于跟踪状态和提醒。",
                target_entity=TargetEntity(type="job", id=job.id),
                route=RouteMetadata(tab="applications", anchor="application-create", params={"job_id": job.id}),
            )
        application_id = application_state.get("application_id") or job.id
        if application_state.get("status") in {ApplicationStatus.saved.value, ApplicationStatus.ready_to_apply.value}:
            return NextAction(
                id=f"submit-application:{application_id}",
                priority=60,
                type="submit-application",
                title="推进投递",
                description="当前投递仍待处理，建议确认材料并推进状态。",
                target_entity=TargetEntity(type="application", id=application_id),
                route=RouteMetadata(tab="applications", anchor="application-detail", params={"application_id": application_id}),
            )
        if follow_up_state.get("status") == "scheduled":
            return NextAction(
                id=f"follow-up:{application_id}",
                priority=70,
                type="follow-up",
                title="处理跟进提醒",
                description="该投递已有跟进日期，建议按提醒记录后续动作。",
                target_entity=TargetEntity(type="application", id=application_id),
                route=RouteMetadata(tab="applications", anchor="follow-up-result", params={"application_id": application_id}),
            )
        return NextAction(
            id=f"review-job:{job.id}",
            priority=90,
            type="review-job",
            title="复盘岗位进展",
            description="该岗位主流程已建立，建议定期复盘匹配度和投递状态。",
            target_entity=TargetEntity(type="job", id=job.id),
            route=RouteMetadata(tab="jobs", anchor="job-workflow", params={"job_id": job.id}),
        )

    def build_job_workflow(self, job_id: str) -> Optional[JobWorkflowState]:
        state = self.store.load()
        job = next((item for item in state.jobs if item.id == job_id), None)
        if not job:
            return None
        return self._build_job_workflow_from_state(state, job)

    def _build_job_workflow_from_state(self, state: Any, job: JobOpportunity) -> JobWorkflowState:
        report = self._latest_match_report_for_job(state, job.id)
        version = self._tailored_version_for_job(state, job.id, report)
        application = self._application_for_job(state, job.id)
        analysis_state = {
            "status": "ready" if job.analysis_id and not job.analysis_stale else "missing",
            "analysis_id": job.analysis_id,
            "stale": job.analysis_stale,
        }
        match_report_state = {
            "status": "ready" if report else "missing",
            "report_id": report.id if report else None,
            "score": report.score if report else None,
        }
        tailored_resume_state = {
            "status": "ready" if version else "missing",
            "version_id": version.id if version else None,
            "resume_id": version.resume_id if version else None,
        }
        application_state = {
            "status": application.status.value if application else "missing",
            "application_id": application.id if application else None,
            "resume_version_id": application.resume_version_id if application else None,
        }
        follow_up_state = self._follow_up_for_application(state, application)
        next_action = self._next_action_for_job_parts(
            job,
            analysis_state,
            match_report_state,
            tailored_resume_state,
            application_state,
            follow_up_state,
        )
        return JobWorkflowState(
            job_id=job.id,
            company=job.company,
            role=job.role,
            status=job.status,
            analysis_state=analysis_state,
            match_report_state=match_report_state,
            tailored_resume_state=tailored_resume_state,
            application_state=application_state,
            follow_up_state=follow_up_state,
            next_action=next_action,
        )

    def build_jobs_workflow(self) -> List[JobWorkflowState]:
        state = self.store.load()
        return [self._build_job_workflow_from_state(state, job) for job in state.jobs]

    def build_next_actions(
        self,
        scope: str = "dashboard",
        job_id: Optional[str] = None,
        application_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[NextAction]:
        state = self.store.load()
        actions: List[NextAction] = []
        if scope == "dashboard":
            if not state.jobs:
                actions.append(
                    NextAction(
                        id="create-job:first",
                        priority=10,
                        type="create-job",
                        title="添加目标岗位",
                        description="先添加一个目标岗位，系统才能建立匹配、简历和投递工作流。",
                        target_entity=TargetEntity(type="workspace", id="dashboard"),
                        route=RouteMetadata(tab="jobs", anchor="job-create"),
                    )
                )
            actions.extend(
                workflow.next_action
                for workflow in [self._build_job_workflow_from_state(state, job) for job in state.jobs]
                if workflow.next_action
            )
        elif scope == "job":
            if not job_id:
                return []
            workflow = self.build_job_workflow(job_id)
            actions = [workflow.next_action] if workflow and workflow.next_action else []
        elif scope == "application":
            if not application_id:
                return []
            application = next((item for item in state.applications if item.id == application_id), None)
            if application:
                follow_up = self._follow_up_for_application(state, application)
                action_type = "follow-up" if follow_up.get("status") == "scheduled" else "update-application"
                actions.append(
                    NextAction(
                        id=f"{action_type}:{application.id}",
                        priority=35,
                        type=action_type,
                        title="处理跟进提醒" if action_type == "follow-up" else "更新投递状态",
                        description="围绕该投递记录处理跟进日期、备注和当前状态。",
                        target_entity=TargetEntity(type="application", id=application.id),
                        route=RouteMetadata(tab="applications", anchor="application-detail", params={"application_id": application.id}),
                    )
                )
        return sorted(actions, key=lambda item: item.priority)[: max(limit, 0)]

    def build_workflow_overview(self) -> WorkflowOverview:
        state = self.store.load()
        job_workflows = [self._build_job_workflow_from_state(state, job) for job in state.jobs]
        empty_state = None
        if not state.jobs:
            empty_state = {
                "title": "还没有目标岗位",
                "description": "添加目标岗位后，系统会生成分析、匹配报告、定制简历和投递建议。",
            }
        return WorkflowOverview(
            totals={
                "jobs": len(state.jobs),
                "resumes": len(state.resumes),
                "versions": len(state.versions),
                "match_reports": len(state.match_reports),
                "applications": len(state.applications),
                "ai_tasks": len(state.ai_tasks),
            },
            next_actions=self.build_next_actions(scope="dashboard"),
            job_workflows=job_workflows,
            empty_state=empty_state,
        )

    def get_dashboard(self) -> DashboardSummary:
        state = self.store.load()
        applications = state.applications
        counts = Counter(item.status.value for item in applications)
        action_required = [
            item for item in applications if item.status.value in {"saved", "ready-to-apply", "interview"}
        ]
        upcoming = [item for item in applications if item.follow_up_date]
        event_activity = [
            {"type": event.event_type.value, "title": event.title, "created_at": event.created_at.isoformat()}
            for event in state.application_events[-5:]
        ]
        ai_activity = [
            {"type": "ai", "title": f"{call.provider}/{call.model}", "created_at": call.created_at.isoformat()}
            for call in state.ai_call_records[-5:]
        ]
        return DashboardSummary(
            upcoming_followups=upcoming,
            action_required=sorted(action_required, key=lambda item: (item.status != ApplicationStatus.interview, item.follow_up_date or date.max)),
            totals=dict(counts),
            funnel=dict(counts),
            recent_activity=[*event_activity, *ai_activity][-8:],
            assets={
                "jobs": len(state.jobs),
                "resumes": len(state.resumes),
                "versions": len(state.versions),
                "match_reports": len(state.match_reports),
                "pdf_exports": len(state.exports),
            },
            trends={"applications": len(applications), "ai_calls": len(state.ai_call_records)},
        )


def render_resume_html(version: ResumeVersion) -> str:
    content = version.content
    settings = version.template_settings
    contact = " · ".join(
        item for item in [content.basic.email, content.basic.phone, content.basic.location, *content.basic.links] if item
    )
    skills = "".join(f"<span>{skill}</span>" for skill in content.skills)
    projects = "".join(
        f"<section><h3>{project.name} <em>{project.role}</em></h3><ul>{''.join(f'<li>{bullet}</li>' for bullet in project.bullets)}</ul></section>"
        for project in content.projects
    )
    experience = "".join(
        f"<section><h3>{item.role} <em>{item.company}</em></h3><ul>{''.join(f'<li>{bullet}</li>' for bullet in item.bullets)}</ul></section>"
        for item in content.experience
    )
    density = "compact" if settings.density == "compact" else "standard"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <style>
    @page {{ size: A4; margin: 0; }}
    body {{ margin: 0; font-family: Arial, sans-serif; color: #17202a; }}
    .paper {{ width: 210mm; min-height: 297mm; display: grid; grid-template-columns: 65mm 1fr; }}
    aside {{ background: #f1f5f8; padding: 13mm 9mm; border-right: 1px solid #d7dde5; }}
    main {{ padding: 13mm 12mm; }}
    h1 {{ margin: 0; font-size: 25px; }}
    h2 {{ margin: 0 0 4mm; padding-bottom: 2mm; border-bottom: 1px solid #d7dde5; font-size: 12px; text-transform: uppercase; }}
    h3 {{ margin: 0 0 2mm; font-size: 14px; }}
    em {{ color: {settings.accent_color}; font-style: normal; }}
    p, li {{ font-size: 11.5px; line-height: {"1.45" if density == "compact" else "1.62"}; color: #586372; }}
    .role {{ color: {settings.accent_color}; font-weight: 700; }}
    .contact {{ margin: 8mm 0; font-size: 11px; color: #586372; line-height: 1.5; }}
    .skills span {{ display: inline-block; border: 1px solid #cbd5df; border-radius: 4px; padding: 3px 5px; margin: 0 4px 5px 0; font-size: 10px; }}
    section {{ margin-top: {"5mm" if density == "compact" else "7mm"}; break-inside: avoid; }}
  </style>
</head>
<body>
  <article class="paper">
    <aside>
      <h1>{content.basic.name}</h1>
      <p class="role">{content.basic.role}</p>
      <div class="contact">{contact}</div>
      <h2>Skills</h2>
      <div class="skills">{skills}</div>
    </aside>
    <main>
      <h2>Profile</h2>
      <p>{content.summary}</p>
      <h2>Projects</h2>
      {projects}
      <h2>Experience</h2>
      {experience}
    </main>
  </article>
</body>
</html>"""
