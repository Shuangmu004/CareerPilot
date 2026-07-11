from pathlib import Path
from datetime import datetime, timedelta
import time
from typing import Dict, Optional

import pytest

from backend.app.ai_cache import MemoryAiCache
from backend.app.ai_engine import load_ai_config, provider_for_config
from backend.app.redis_runtime import MemoryRedisRuntime
from backend.app.schemas import (
    AiTaskCreateIn,
    AiSuggestion,
    CareerStrategyReport,
    EvidenceCandidateAction,
    EvidenceItemIn,
    EvidenceUsage,
    InterviewPrepPackIn,
    JobOpportunityIn,
    JobPriorityScore,
    ResumeVersionIn,
)
from backend.app.seed import seed_if_empty
from backend.app.services import CareerPilotService
from backend.app.store import JsonStore


def build_service(tmp_path: Path, ai_config: Optional[Dict[str, object]] = None) -> CareerPilotService:
    store = JsonStore(tmp_path / "careerpilot.json")
    seed_if_empty(store)
    return CareerPilotService(store, ai_config=ai_config or {"provider": "mock", "output_mode": "fallback"})


def test_ai_runtime_records_cache_hit_and_survives_cache_failure(tmp_path):
    cache = MemoryAiCache(enabled=True)
    service = CareerPilotService(
        JsonStore(tmp_path / "careerpilot.json"),
        ai_config={"provider": "mock", "model": "mock-runtime-v1", "output_mode": "strict"},
        ai_cache=cache,
    )
    seed_if_empty(service.store)
    job = service.list_jobs()[0]

    first = service._analyze_job_with_ai(job)
    second = service._analyze_job_with_ai(job)

    assert first.id != second.id
    calls = service.store.load().ai_call_records[-2:]
    assert calls[0].cache_hit is False
    assert calls[0].stage == "completed"
    assert calls[0].duration_ms >= 0
    assert calls[1].cache_hit is True
    assert calls[1].stage == "completed"
    status = service.ai_runtime_status()
    assert status["cache"]["enabled"] is True
    assert status["cache"]["hits"] >= 1
    assert status["recent_calls"][0]["cache_hit"] is True

    failing_cache = MemoryAiCache(enabled=True, fail=True)
    service_with_failing_cache = CareerPilotService(
        JsonStore(tmp_path / "cache-failure.json"),
        ai_config={"provider": "mock", "model": "mock-runtime-v1", "output_mode": "strict"},
        ai_cache=failing_cache,
    )
    seed_if_empty(service_with_failing_cache.store)
    assert service_with_failing_cache._analyze_job_with_ai(service_with_failing_cache.list_jobs()[0])
    assert service_with_failing_cache.ai_runtime_status()["cache"]["last_error"]


def test_ai_runtime_status_reports_worker_online_when_heartbeat_is_recent(tmp_path):
    runtime = MemoryRedisRuntime(namespace="careerpilot:test", enabled=True)
    service = CareerPilotService(
        JsonStore(tmp_path / "worker-online.json"),
        ai_config={"provider": "mock", "model": "mock-runtime-v1", "output_mode": "strict"},
    )
    service.task_runtime = runtime
    seed_if_empty(service.store)

    runtime.record_worker_heartbeat("worker-recent")

    worker = service.ai_runtime_status()["tasks"]["worker"]
    assert worker["worker_id"] == "worker-recent"
    assert worker["online"] is True
    assert worker["heartbeat_age_seconds"] >= 0


def test_ai_runtime_status_reports_worker_offline_when_heartbeat_is_stale(tmp_path):
    runtime = MemoryRedisRuntime(namespace="careerpilot:test", enabled=True)
    service = CareerPilotService(
        JsonStore(tmp_path / "worker-stale.json"),
        ai_config={"provider": "mock", "model": "mock-runtime-v1", "output_mode": "strict"},
    )
    service.task_runtime = runtime
    seed_if_empty(service.store)
    stale = (datetime.utcnow() - timedelta(minutes=10)).replace(microsecond=0).isoformat()
    runtime.set_json(
        f"{runtime.namespace}:ai-task-worker-heartbeat",
        {"worker_id": "worker-stale", "heartbeat_at": stale},
        ttl_seconds=3600,
    )

    worker = service.ai_runtime_status()["tasks"]["worker"]
    assert worker["worker_id"] == "worker-stale"
    assert worker["heartbeat_at"] == stale
    assert worker["online"] is False
    assert worker["heartbeat_age_seconds"] >= 600


def test_ai_runtime_status_reports_worker_offline_when_heartbeat_missing(tmp_path):
    runtime = MemoryRedisRuntime(namespace="careerpilot:test", enabled=True)
    service = CareerPilotService(
        JsonStore(tmp_path / "worker-missing.json"),
        ai_config={"provider": "mock", "model": "mock-runtime-v1", "output_mode": "strict"},
    )
    service.task_runtime = runtime
    seed_if_empty(service.store)

    worker = service.ai_runtime_status()["tasks"]["worker"]
    assert worker["heartbeat_at"] is None
    assert worker["online"] is False
    assert worker["heartbeat_age_seconds"] is None


def test_ai_runtime_status_degrades_when_worker_heartbeat_fails(tmp_path):
    class FailingHeartbeatRuntime(MemoryRedisRuntime):
        def worker_heartbeat(self):
            raise RuntimeError("timeout")

    service = CareerPilotService(
        JsonStore(tmp_path / "worker-timeout.json"),
        ai_config={"provider": "mock", "model": "mock-runtime-v1", "output_mode": "strict"},
    )
    service.task_runtime = FailingHeartbeatRuntime(namespace="careerpilot:test", enabled=True)
    seed_if_empty(service.store)

    status = service.ai_runtime_status()

    assert status["tasks"]["status"] == "degraded"
    assert status["tasks"]["last_error"] == "timeout"
    assert status["tasks"]["worker"]["online"] is False


def test_generated_ai_records_can_be_deleted(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-delete-v1", "output_mode": "strict"})
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]
    version = service.create_resume_version(
        ResumeVersionIn(
            resume_id=resume.id,
            target_job_id=job.id,
            title="删除测试版本",
            content=resume.content,
            template_settings=resume.template_settings,
        )
    )

    task_response = service.create_ai_task(AiTaskCreateIn(task_type="career-strategy", summary="删除测试任务"))
    report = service.generate_career_strategy_report()
    score = service.generate_job_priority_scores()[0]
    pack = service.generate_interview_prep_pack(InterviewPrepPackIn(job_id=job.id, resume_version_id=version.id))
    candidate = service.extract_evidence_candidates()[0]

    assert service.delete_ai_task(task_response.task_id) is True
    assert service.delete_career_strategy_report(report.id) is True
    assert service.delete_job_priority_score(score.id) is True
    assert service.delete_interview_prep_pack(pack.id) is True
    assert service.delete_evidence_candidate(candidate.id) is True
    assert service.get_ai_task(task_response.task_id) is None
    assert service.get_career_strategy_report(report.id) is None
    assert service.store.get_item("job_priority_scores", score.id) is None
    assert service.get_interview_prep_pack(pack.id) is None
    assert service.store.get_item("evidence_candidates", candidate.id) is None


def test_ai_cache_key_changes_when_inputs_or_model_change(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-cache-v1", "output_mode": "strict"})
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]

    base = service.build_ai_cache_key(
        "match-report",
        prompt_version="v1",
        schema_version="v1",
        input_versions={"job": job.updated_at.isoformat(), "resume": resume.updated_at.isoformat()},
        params={"job_id": job.id, "resume_id": resume.id},
    )
    changed_job = service.build_ai_cache_key(
        "match-report",
        prompt_version="v1",
        schema_version="v1",
        input_versions={"job": "changed", "resume": resume.updated_at.isoformat()},
        params={"job_id": job.id, "resume_id": resume.id},
    )
    changed_model = CareerPilotService(
        JsonStore(tmp_path / "model-cache.json"),
        ai_config={"provider": "mock", "model": "mock-cache-v2", "output_mode": "strict"},
    ).build_ai_cache_key(
        "match-report",
        prompt_version="v1",
        schema_version="v1",
        input_versions={"job": job.updated_at.isoformat(), "resume": resume.updated_at.isoformat()},
        params={"job_id": job.id, "resume_id": resume.id},
    )

    assert base.startswith("careerpilot:ai:")
    assert base != changed_job
    assert base != changed_model


def test_intermediate_ai_artifact_cache_keys_hit_and_miss_on_exact_inputs(tmp_path):
    cache = MemoryAiCache(enabled=True)
    service = CareerPilotService(
        JsonStore(tmp_path / "artifact-cache.json"),
        ai_config={"provider": "mock", "model": "mock-artifact-cache", "output_mode": "strict"},
        ai_cache=cache,
    )

    jd_key = service.build_ai_artifact_cache_key(
        "jd-summary",
        schema_version="v1",
        input_versions={"job_id": "job-1", "content_hash": "hash-a", "updated_at": "2026-07-10T00:00:00"},
        provider_tier="fast",
        params={"language": "zh-CN"},
    )
    changed_jd_key = service.build_ai_artifact_cache_key(
        "jd-summary",
        schema_version="v1",
        input_versions={"job_id": "job-1", "content_hash": "hash-b", "updated_at": "2026-07-10T00:00:00"},
        provider_tier="fast",
        params={"language": "zh-CN"},
    )
    resume_key = service.build_ai_artifact_cache_key(
        "resume-summary",
        schema_version="v1",
        input_versions={"resume_version_id": "version-1", "content_hash": "resume-a"},
        provider_tier="fast",
    )

    assert jd_key.startswith("careerpilot:ai-artifact:jd-summary:")
    assert jd_key != changed_jd_key
    assert resume_key != jd_key
    assert service.get_cached_ai_artifact(jd_key, schema_version="v1") is None

    service.set_cached_ai_artifact(jd_key, schema_version="v1", output={"summary": "JD summary"})

    assert service.get_cached_ai_artifact(jd_key, schema_version="v1") == {"summary": "JD summary"}
    assert service.get_cached_ai_artifact(jd_key, schema_version="v2") is None
    assert service.get_cached_ai_artifact(changed_jd_key, schema_version="v1") is None


def test_prepare_context_fragments_runs_parallel_and_bounds_optional_failures(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-fragments", "output_mode": "strict"})

    def slow_fragment(value):
        time.sleep(0.05)
        return value

    def optional_failure():
        raise RuntimeError("optional evidence unavailable")

    started = time.perf_counter()
    result = service.prepare_context_fragments(
        {
            "job": {"required": True, "builder": lambda: slow_fragment({"job_id": "job-1"})},
            "resume": {"required": True, "builder": lambda: slow_fragment({"resume_id": "resume-1"})},
            "evidence": {"required": False, "builder": optional_failure},
        }
    )
    elapsed = time.perf_counter() - started

    assert elapsed < 0.09
    assert result["fragments"]["job"] == {"job_id": "job-1"}
    assert result["fragments"]["resume"] == {"resume_id": "resume-1"}
    assert result["missing"]["evidence"]["required"] is False
    assert "optional evidence unavailable" in result["missing"]["evidence"]["error"]

    with pytest.raises(RuntimeError, match="required context fragment failed: job"):
        service.prepare_context_fragments({"job": {"required": True, "builder": optional_failure}})


def test_model_route_selection_uses_current_provider_as_default_tiers(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-route-default", "output_mode": "strict"})

    deterministic = service.select_ai_model_route("filtering")
    summary = service.select_ai_model_route("summary")
    final = service.select_ai_model_route("final-reasoning")

    assert deterministic["tier"] == "deterministic"
    assert deterministic["provider_call"] is False
    assert deterministic["provider"] is None
    assert summary["tier"] == "fast"
    assert summary["provider"] == "mock"
    assert summary["model"] == "mock-route-default"
    assert final["tier"] == "full"
    assert final["provider"] == "mock"
    assert final["model"] == "mock-route-default"


def test_ai_cache_clear_deletes_only_cache_namespace(tmp_path):
    cache = MemoryAiCache(enabled=True)
    service = CareerPilotService(
        JsonStore(tmp_path / "careerpilot.json"),
        ai_config={"provider": "mock", "model": "mock-cache-clear", "output_mode": "strict"},
        ai_cache=cache,
    )
    seed_if_empty(service.store)
    cache.set_json("careerpilot:ai:one", {"value": 1})
    cache.set_json("careerpilot:ai:two", {"value": 2})
    cache.set_json("careerpilot:other:keep", {"value": 3})
    before_jobs = list(service.store.load().jobs)

    summary = service.clear_ai_cache()

    assert summary["deleted"] == 2
    assert cache.get_json("careerpilot:ai:one") is None
    assert cache.get_json("careerpilot:ai:two") is None
    assert cache.get_json("careerpilot:other:keep") == {"value": 3}
    assert service.store.load().jobs == before_jobs


def test_match_strategy_and_interview_cache_hits_still_save_new_records(tmp_path):
    cache = MemoryAiCache(enabled=True)
    service = CareerPilotService(
        JsonStore(tmp_path / "careerpilot.json"),
        ai_config={"provider": "mock", "model": "mock-workflow-cache", "output_mode": "strict"},
        ai_cache=cache,
    )
    seed_if_empty(service.store)
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]
    version = service.create_resume_version(
        ResumeVersionIn(
            resume_id=resume.id,
            target_job_id=job.id,
            title="缓存测试版本",
            content=resume.content,
            template_settings=resume.template_settings,
        )
    )
    service._analyze_job_with_ai(job)

    first_match = service.create_match_report(job.id, resume.id)
    second_match = service.create_match_report(job.id, resume.id)
    first_strategy = service.generate_career_strategy_report()
    second_strategy = service.generate_career_strategy_report()
    first_pack = service.generate_interview_prep_pack(InterviewPrepPackIn(job_id=job.id, resume_version_id=version.id))
    second_pack = service.generate_interview_prep_pack(InterviewPrepPackIn(job_id=job.id, resume_version_id=version.id))

    assert first_match.id != second_match.id
    assert first_strategy.id != second_strategy.id
    assert first_pack.id != second_pack.id
    calls = {call.id: call for call in service.store.load().ai_call_records}
    assert calls[second_match.ai_call_id].cache_hit is True
    assert calls[second_strategy.ai_call_id].cache_hit is True
    assert calls[second_pack.ai_call_id].cache_hit is True
    assert all(calls[item].stage == "completed" for item in [second_match.ai_call_id, second_strategy.ai_call_id, second_pack.ai_call_id])
    assert service.ai_runtime_status()["cache"]["hits"] >= 3


def test_mock_provider_streams_json_chunks_for_long_workflows(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-stream-v1", "output_mode": "strict"})
    provider = provider_for_config(service.ai_config)

    strategy_chunks = list(provider.stream_career_strategy("{}"))
    interview_chunks = list(provider.stream_interview_prep_pack("{}"))

    assert len(strategy_chunks) > 1
    assert "".join(strategy_chunks).startswith("{")
    assert len(interview_chunks) > 1
    assert "technical_questions" in "".join(interview_chunks)


def test_analyze_job_and_assess_fit(tmp_path):
    service = build_service(tmp_path)
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]

    analysis = service.analyze_job(job.id)
    fit = service.assess_fit(job.id, resume.id)

    assert analysis is not None
    assert "python" in analysis.keywords
    assert fit is not None
    assert fit.score >= 0
    assert fit.recommendations


def test_create_job_marks_analysis_stale(tmp_path):
    service = build_service(tmp_path)
    job = service.create_job(
        JobOpportunityIn(
            company="Acme",
            role="AI Web Engineer",
            source_url=None,
            description="负责构建 AI Web 应用，要求熟悉 React、Python、FastAPI、数据库和测试能力。",
        )
    )

    assert job.analysis_stale is True
    assert service.get_job(job.id).company == "Acme"


def test_evidence_item_crud_filters_archive_and_usage(tmp_path):
    service = build_service(tmp_path)

    item = service.create_evidence_item(
        EvidenceItemIn(
            evidence_type="project-evidence",
            title="CareerPilot 证据库",
            content="实现求职素材库，用用户确认的真实项目经历约束 AI 输出。",
            tags=["ai-web", "后端"],
            related_skills=["Python", "FastAPI"],
            source_type="manual",
        )
    )
    service.create_evidence_item(
        EvidenceItemIn(
            evidence_type="skill-evidence",
            title="React 可视化编辑",
            content="实现简历 A4 可视化预览和 PDF 导出。",
            tags=["前端"],
            related_skills=["React"],
            source_type="manual",
        )
    )

    assert item.verification_status == "user-confirmed"
    assert service.get_evidence_item(item.id).title == "CareerPilot 证据库"
    assert [entry.id for entry in service.list_evidence_items(evidence_type="project-evidence")] == [item.id]
    assert [entry.id for entry in service.list_evidence_items(tag="ai-web")] == [item.id]
    assert [entry.id for entry in service.list_evidence_items(related_skill="fastapi")] == [item.id]

    updated = service.update_evidence_item(
        item.id,
        EvidenceItemIn(
            evidence_type="metric-result",
            title="证据库落地",
            content="素材库支持筛选、引用记录和 AI 候选确认。",
            tags=["ai-web"],
            related_skills=["Python"],
            source_type="manual",
        ),
    )
    assert updated.evidence_type == "metric-result"
    assert updated.updated_at >= item.updated_at

    state = service.store.load()
    state.evidence_usages.append(
        EvidenceUsage(
            evidence_item_id=item.id,
            target_type="career-strategy-report",
            target_id="strategy-1",
            purpose="strategy-grounding",
        )
    )
    service.store.save(state)
    assert service.list_evidence_usage(item.id)[0].target_id == "strategy-1"
    assert service.list_evidence_items()[0].usage_count == 1

    archived = service.archive_evidence_item(item.id)
    assert archived.archived_at is not None
    assert item.id not in [entry.id for entry in service.list_evidence_items()]
    assert item.id in [entry.id for entry in service.list_evidence_items(archived=True)]


def test_service_safe_delete_and_generated_cleanup_preserve_business_data(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-cleanup-v1", "output_mode": "strict"})
    resume = service.list_resumes()[0]
    job = service.list_jobs()[0]
    version = service.create_resume_version(
        ResumeVersionIn(
            resume_id=resume.id,
            target_job_id=job.id,
            title="有关联版本",
            content=resume.content,
            template_settings=resume.template_settings,
        )
    )
    state = service.store.load()
    state.suggestions.append(
        AiSuggestion(
            resume_version_id=version.id,
            target_job_id=job.id,
            source_section="summary",
            original="旧建议",
            proposed="旧规则建议",
            rationale="历史规则生成",
        )
    )
    service.store.save(state)

    assert service.delete_resume(resume.id) is False
    before = service.store.load()
    summary = service.cleanup_generated_records(dry_run=True)
    assert summary["untraceable_suggestions"] == 1
    assert len(service.store.load().suggestions) == len(before.suggestions)

    cleaned = service.cleanup_generated_records(dry_run=False)
    after = service.store.load()
    assert cleaned["untraceable_suggestions"] == 1
    assert after.jobs == before.jobs
    assert after.resumes == before.resumes
    assert after.applications == before.applications
    assert all(suggestion.ai_call_id for suggestion in after.suggestions)


def test_resume_suggestions_are_ai_only_and_traceable(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-suggestion-v1", "output_mode": "strict"})
    resume = service.list_resumes()[0]
    job = service.list_jobs()[0]
    version = service.create_resume_version(
        ResumeVersionIn(
            resume_id=resume.id,
            target_job_id=job.id,
            title="AI-only 建议版本",
            content=resume.content,
            template_settings=resume.template_settings,
        )
    )

    suggestions = service.generate_suggestions(version.id, job.id, "job-tailoring")

    assert suggestions
    assert all(suggestion.ai_call_id for suggestion in suggestions)
    call = service.get_ai_call_record(suggestions[0].ai_call_id)
    assert call.purpose == "resume-suggestions"
    assert call.provider == "mock"
    assert call.status == "completed"


def test_resume_suggestions_do_not_save_fake_results_on_ai_failure(tmp_path):
    service = build_service(tmp_path, {"provider": "mock-fail", "model": "mock-fail", "output_mode": "strict"})
    resume = service.list_resumes()[0]
    job = service.list_jobs()[0]
    version = service.create_resume_version(
        ResumeVersionIn(
            resume_id=resume.id,
            target_job_id=job.id,
            title="失败建议版本",
            content=resume.content,
            template_settings=resume.template_settings,
        )
    )

    with pytest.raises(RuntimeError, match="AI 简历建议生成失败"):
        service.generate_suggestions(version.id, job.id, "job-tailoring")

    state = service.store.load()
    assert state.suggestions == []
    assert state.ai_call_records[-1].purpose == "resume-suggestions"
    assert state.ai_call_records[-1].status == "failed"


def test_resume_suggestions_reject_empty_ai_output(tmp_path, monkeypatch):
    class EmptySuggestionProvider:
        provider_name = "mock-empty"

        def generate_resume_suggestions(self, prompt):
            return []

    monkeypatch.setattr("backend.app.services.provider_for_config", lambda config: EmptySuggestionProvider())
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-empty", "output_mode": "strict"})
    resume = service.list_resumes()[0]
    job = service.list_jobs()[0]
    version = service.create_resume_version(
        ResumeVersionIn(
            resume_id=resume.id,
            target_job_id=job.id,
            title="空建议版本",
            content=resume.content,
            template_settings=resume.template_settings,
        )
    )

    with pytest.raises(RuntimeError, match="AI 简历建议生成失败"):
        service.generate_suggestions(version.id, job.id, "job-tailoring")

    state = service.store.load()
    assert state.suggestions == []
    assert state.ai_call_records[-1].purpose == "resume-suggestions"
    assert state.ai_call_records[-1].status == "failed"
    assert "至少返回一条" in state.ai_call_records[-1].error_message


def test_ai_evidence_extraction_success_insufficient_failure_and_invalid(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-evidence-v1"})

    candidates = service.extract_evidence_candidates()

    assert candidates
    assert candidates[0].status == "pending"
    assert candidates[0].proposed_type in {"project-evidence", "skill-evidence", "star-story", "metric-result", "personal-highlight"}
    assert candidates[0].ai_call_id
    call = service.get_ai_call_record(candidates[0].ai_call_id)
    assert call.purpose == "evidence-extraction"
    assert call.status == "completed"

    empty_service = CareerPilotService(JsonStore(tmp_path / "empty-careerpilot.json"), ai_config={"provider": "mock"})
    with pytest.raises(RuntimeError, match="insufficient-data"):
        empty_service.extract_evidence_candidates()
    assert empty_service.store.load().evidence_candidates == []

    failing = build_service(tmp_path / "failing", {"provider": "mock-fail", "output_mode": "strict"})
    with pytest.raises(RuntimeError, match="AI 素材抽取失败"):
        failing.extract_evidence_candidates()
    assert failing.store.load().evidence_candidates == []

    invalid = build_service(tmp_path / "invalid", {"provider": "mock-invalid", "output_mode": "strict"})
    with pytest.raises(RuntimeError, match="AI 素材抽取失败"):
        invalid.extract_evidence_candidates()
    assert invalid.store.load().evidence_candidates == []


def test_candidate_accept_edit_accept_and_reject_require_user_confirmation(tmp_path):
    service = build_service(tmp_path, {"provider": "mock"})
    candidate = service.extract_evidence_candidates()[0]

    accepted = service.accept_evidence_candidate(candidate.id, EvidenceCandidateAction())

    assert accepted.status == "accepted"
    assert accepted.evidence_item_id
    item = service.get_evidence_item(accepted.evidence_item_id)
    assert item.title == candidate.title
    assert item.source_type == candidate.source_type
    assert item.source_id == candidate.source_id
    assert item.verification_status == "user-confirmed"

    edited_candidate = next(item for item in service.extract_evidence_candidates() if item.status == "pending")
    edited = service.accept_evidence_candidate(
        edited_candidate.id,
        EvidenceCandidateAction(
            evidence_type="metric-result",
            title="编辑后确认的量化成果",
            content="把候选素材改成用户确认后的真实量化成果。",
            tags=["量化"],
            related_skills=["Python"],
        ),
    )
    edited_item = service.get_evidence_item(edited.evidence_item_id)
    assert edited_item.evidence_type == "metric-result"
    assert edited_item.title == "编辑后确认的量化成果"

    rejected_candidate = next(item for item in service.extract_evidence_candidates() if item.status == "pending")
    rejected = service.reject_evidence_candidate(rejected_candidate.id)
    assert rejected.status == "rejected"
    assert rejected.evidence_item_id is None
    assert all(item.source_candidate_id != rejected.id for item in service.list_evidence_items())


def test_evidence_grounded_ai_outputs_create_usage_records(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-grounded-v1"})
    evidence = service.create_evidence_item(
        EvidenceItemIn(
            evidence_type="project-evidence",
            title="AI 求职助手项目",
            content="用 Python FastAPI 和 React 构建 AI 求职助手，支持简历 PDF 导出和岗位匹配。",
            tags=["AI", "求职"],
            related_skills=["Python", "FastAPI", "React"],
            source_type="manual",
        )
    )
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]
    version = service.create_resume_version(
        ResumeVersionIn(
            resume_id=resume.id,
            target_job_id=job.id,
            title="证据引用测试版本",
            content=resume.content,
            template_settings=resume.template_settings,
        )
    )

    suggestions = service.generate_suggestions(version.id, job.id, "job-tailoring")
    strategy = service.generate_career_strategy_report()
    prep = service.generate_interview_prep_pack(InterviewPrepPackIn(job_id=job.id, resume_version_id=version.id))

    usage = service.list_evidence_usage(evidence.id)
    assert {item.target_type for item in usage} >= {"ai-suggestion", "career-strategy-report", "interview-prep-pack"}
    assert any(item.target_id == suggestions[0].id for item in usage)
    assert any(item.target_id == strategy.id for item in usage)
    assert any(item.target_id == prep.id for item in usage)
    assert evidence.id in suggestions[0].evidence_item_ids
    assert evidence.id in strategy.evidence_item_ids
    assert evidence.id in prep.evidence_item_ids


def test_production_ai_only_does_not_create_placeholder_candidates_or_fake_references(tmp_path):
    service = build_service(
        tmp_path,
        {"app_env": "production", "provider": "mock-fail", "model": "mock-fail", "output_mode": "strict"},
    )

    with pytest.raises(ValueError, match="production must not use mock"):
        service.extract_evidence_candidates()

    state = service.store.load()
    assert state.evidence_candidates == []
    assert state.evidence_usages == []


def test_create_match_report_has_evidence_and_rewrite_plan(tmp_path):
    service = build_service(tmp_path)
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]

    report = service.create_match_report(job.id, resume.id)

    assert report.job_id == job.id
    assert report.resume_id == resume.id
    assert report.score >= 0
    assert report.matched_requirements
    assert report.evidence
    assert report.rewrite_plan
    assert report.rewrite_plan[0].target_section
    assert service.get_match_report(report.id).id == report.id
    assert report.source in {"ai", "rules"}
    assert report.generation_status in {"completed", "fallback"}


def test_create_tailored_version_from_match_report_preserves_resume(tmp_path):
    service = build_service(tmp_path)
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]
    original_summary = resume.content.summary
    report = service.create_match_report(job.id, resume.id)

    version = service.create_tailored_version_from_report(report.id)

    assert version.target_job_id == job.id
    assert version.resume_id == resume.id
    assert version.content.summary != original_summary
    assert service.get_resume(resume.id).content.summary == original_summary


def test_mock_ai_provider_creates_ai_match_report_and_call_record(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "mock-match-v1"})
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]

    report = service.create_match_report(job.id, resume.id)

    assert report.source == "ai"
    assert report.generation_status == "completed"
    assert report.provider == "mock"
    assert report.model == "mock-match-v1"
    assert report.ai_call_id
    call = service.get_ai_call_record(report.ai_call_id)
    assert call.status == "completed"
    assert call.related_report_id == report.id
    assert "简历" not in call.input_summary
    assert call.duration_ms >= 0


def test_missing_ai_config_falls_back_to_rules_with_reason(tmp_path):
    service = build_service(tmp_path, {"provider": "openai", "api_key": None})
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]

    report = service.create_match_report(job.id, resume.id)

    assert report.source == "rules"
    assert report.generation_status == "fallback"
    assert report.fallback_reason == "未配置 AI API key"
    assert report.ai_call_id
    call = service.get_ai_call_record(report.ai_call_id)
    assert call.status == "fallback"
    assert "未配置 AI API key" in call.error_message


def test_ai_provider_failure_falls_back_to_rules(tmp_path):
    service = build_service(tmp_path, {"provider": "mock-fail"})
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]

    report = service.create_match_report(job.id, resume.id)

    assert report.source == "rules"
    assert report.generation_status == "fallback"
    assert "mock provider failed" in report.fallback_reason
    assert report.evidence
    assert report.rewrite_plan


def test_invalid_ai_output_falls_back_to_rules(tmp_path):
    service = build_service(tmp_path, {"provider": "mock-invalid"})
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]

    report = service.create_match_report(job.id, resume.id)

    assert report.source == "rules"
    assert report.generation_status == "fallback"
    assert "AI 输出结构不合法" in report.fallback_reason


def test_ai_output_validation_rejects_invalid_target_section(tmp_path):
    service = build_service(tmp_path, {"provider": "mock"})

    with pytest.raises(ValueError, match="target_section"):
        service.parse_ai_match_output(
            {
                "score": 88,
                "matched_requirements": ["React"],
                "missing_requirements": [],
                "evidence": [{"job_requirement": "React", "resume_section": "skills", "excerpt": "React"}],
                "risks": [],
                "rewrite_plan": [
                    {
                        "target_section": "private_notes",
                        "original": "",
                        "proposed": "编造内容",
                        "rationale": "不允许写入该字段",
                        "job_requirement": "React",
                        "priority": "high",
                    }
                ],
            }
        )


def test_ai_match_output_coerces_rewrite_plan_arrays_to_text(tmp_path):
    service = build_service(tmp_path, {"provider": "mock"})

    report = service.parse_ai_match_output(
        {
            "score": 82,
            "matched_requirements": ["Java"],
            "missing_requirements": ["Docker"],
            "evidence": [{"job_requirement": "Java", "resume_section": "skills", "excerpt": "Java"}],
            "risks": [],
            "rewrite_plan": [
                {
                    "target_section": "skills",
                    "original": [],
                    "proposed": ["编程语言: Java", "开发工具: Git, Linux, Docker"],
                    "rationale": "突出岗位相关技能",
                    "job_requirement": "Java 后端开发",
                    "priority": "high",
                }
            ],
        }
    )

    assert report.rewrite_plan[0].original == ""
    assert report.rewrite_plan[0].proposed == "编程语言: Java；开发工具: Git, Linux, Docker"


def test_ai_match_output_accepts_clean_target_sections_and_education(tmp_path):
    service = build_service(tmp_path, {"provider": "mock"})

    report = service.parse_ai_match_output(
        {
            "score": 86,
            "matched_requirements": ["Java"],
            "missing_requirements": [],
            "evidence": [{"job_requirement": "Java", "resume_section": "skills", "excerpt": "Java"}],
            "risks": [],
            "rewrite_plan": [
                {
                    "target_section": "education",
                    "original": "本科",
                    "proposed": "计算机相关课程与工程实践",
                    "rationale": "教育经历可以补充岗位基础能力证据",
                    "job_requirement": "后端开发基础",
                    "priority": "medium",
                },
                {
                    "target_section": "project",
                    "original": "项目描述",
                    "proposed": "突出服务端架构和性能优化",
                    "rationale": "项目经历应回应岗位要求",
                    "job_requirement": "服务端研发",
                    "priority": "high",
                },
                {
                    "target_section": "experience",
                    "original": "实习经历",
                    "proposed": "突出协作交付和稳定性建设",
                    "rationale": "经历描述应体现工程质量",
                    "job_requirement": "稳定性",
                    "priority": "medium",
                },
            ],
        }
    )

    assert [item.target_section for item in report.rewrite_plan] == ["education", "project", "experience"]


def test_legacy_nested_target_sections_are_normalized(tmp_path):
    service = build_service(tmp_path, {"provider": "mock"})

    report = service.parse_ai_match_output(
        {
            "score": 78,
            "matched_requirements": ["Golang"],
            "missing_requirements": [],
            "evidence": [{"job_requirement": "Golang", "resume_section": "skills", "excerpt": "Golang"}],
            "risks": [],
            "rewrite_plan": [
                {
                    "target_section": "projects.0.bullets.0",
                    "original": "项目描述",
                    "proposed": "突出项目中的后端设计",
                    "rationale": "兼容旧字段",
                    "job_requirement": "后端开发",
                    "priority": "high",
                },
                {
                    "target_section": "experience.0.bullets.0",
                    "original": "经历描述",
                    "proposed": "突出经历中的交付结果",
                    "rationale": "兼容旧字段",
                    "job_requirement": "工程交付",
                    "priority": "medium",
                },
            ],
        }
    )

    assert [item.target_section for item in report.rewrite_plan] == ["project", "experience"]


def test_dashscope_env_file_config_is_loaded(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "AI_PROVIDER=dashscope",
                "DASHSCOPE_API_KEY=test-key",
                "DASHSCOPE_MODEL=qwen-max",
                "DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1",
                "DASHSCOPE_ENABLE_THINKING=false",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    config = load_ai_config()
    provider = provider_for_config(config)

    assert config.provider == "dashscope"
    assert config.api_key == "test-key"
    assert config.model == "qwen-max"
    assert config.base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    assert config.enable_thinking is False
    assert provider.provider_name == "dashscope"


def test_env_file_config_is_found_from_child_working_directory(tmp_path, monkeypatch):
    child = tmp_path / "backend"
    child.mkdir()
    (tmp_path / ".env").write_text(
        "\n".join(
            [
                "AI_PROVIDER=dashscope",
                "DASHSCOPE_API_KEY=test-key",
                "DASHSCOPE_MODEL=qwen-max",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.chdir(child)

    config = load_ai_config()

    assert config.provider == "dashscope"
    assert config.api_key == "test-key"
    assert config.model == "qwen-max"


def test_production_env_defaults_to_strict_ai_output_mode(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("AI_OUTPUT_MODE", raising=False)

    config = load_ai_config()

    assert config.output_mode == "strict"
    assert config.fallback_enabled is False


def test_explicit_ai_output_mode_overrides_production_default(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("AI_OUTPUT_MODE", "fallback")

    config = load_ai_config()

    assert config.output_mode == "fallback"
    assert config.fallback_enabled is True


def test_ai_provider_failure_creates_failed_report_in_strict_mode(tmp_path):
    service = build_service(tmp_path, {"provider": "mock-fail", "output_mode": "strict"})
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]

    report = service.create_match_report(job.id, resume.id)

    assert report.source == "ai"
    assert report.generation_status == "failed"
    assert "mock provider failed" in report.fallback_reason
    assert report.score == 0
    assert report.evidence == []
    assert report.rewrite_plan == []
    assert report.ai_call_id
    call = service.get_ai_call_record(report.ai_call_id)
    assert call.status == "failed"
    assert call.related_report_id == report.id
    assert "mock provider failed" in call.error_message


def test_invalid_ai_output_creates_failed_report_in_strict_mode(tmp_path):
    service = build_service(tmp_path, {"provider": "mock-invalid", "output_mode": "strict"})
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]

    report = service.create_match_report(job.id, resume.id)

    assert report.source == "ai"
    assert report.generation_status == "failed"
    assert "AI 输出结构不合法" in report.fallback_reason
    assert report.evidence == []
    assert report.rewrite_plan == []
    assert report.ai_call_id
    call = service.get_ai_call_record(report.ai_call_id)
    assert call.status == "failed"
    assert "AI 输出结构不合法" in call.error_message


def test_ai_provider_failure_still_falls_back_in_fallback_mode(tmp_path):
    service = build_service(tmp_path, {"provider": "mock-fail", "output_mode": "fallback"})
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]

    report = service.create_match_report(job.id, resume.id)

    assert report.source == "rules"
    assert report.generation_status == "fallback"
    assert "mock provider failed" in report.fallback_reason
    assert report.evidence
    assert report.rewrite_plan
    assert report.ai_call_id


def test_production_rejects_mock_ai_providers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_ENV", "production")

    for provider in ("mock", "mock-fail", "mock-invalid"):
        config = load_ai_config({"provider": provider, "api_key": "test-key"})
        with pytest.raises(ValueError, match="mock"):
            provider_for_config(config)


def test_production_jd_analysis_does_not_use_rules_when_ai_is_unavailable(tmp_path):
    service = build_service(
        tmp_path,
        {"provider": "openai", "api_key": None, "output_mode": "strict", "app_env": "production"},
    )
    job = service.list_jobs()[0]

    with pytest.raises(RuntimeError, match="AI JD"):
        service.analyze_job(job.id)

    assert service.latest_analysis_for_job(job.id) is None


def test_production_resume_suggestions_do_not_use_deterministic_placeholder(tmp_path):
    service = build_service(
        tmp_path,
        {"provider": "openai", "api_key": None, "output_mode": "strict", "app_env": "production"},
    )
    resume = service.list_resumes()[0]
    version = service.create_resume_version(
        ResumeVersionIn(
            resume_id=resume.id,
            target_job_id=None,
            title="生产建议测试",
            content=resume.content,
            template_settings=resume.template_settings,
        )
    )

    with pytest.raises(RuntimeError, match="AI 简历建议"):
        service.generate_suggestions(version.id, None, "job-tailoring")

    assert service.store.load().suggestions == []


def test_generate_career_strategy_report_uses_ai_and_persists_traceable_report(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "strategy-v1"})

    report = service.generate_career_strategy_report()

    assert report.source == "ai"
    assert report.generation_status == "completed"
    assert report.ai_call_id
    assert report.direction_analysis
    assert report.resume_gaps
    assert report.application_strategy
    assert report.risks
    assert report.next_actions
    assert service.list_career_strategy_reports()[0].id == report.id
    assert service.get_ai_call_record(report.ai_call_id).purpose == "career-strategy"


def test_generate_career_strategy_report_requires_real_source_data(tmp_path):
    service = CareerPilotService(JsonStore(tmp_path / "empty.json"), ai_config={"provider": "mock"})

    with pytest.raises(RuntimeError, match="insufficient-data"):
        service.generate_career_strategy_report()

    assert service.store.load().strategy_reports == []


def test_production_strategy_report_does_not_create_rules_placeholder_on_ai_failure(tmp_path):
    service = build_service(
        tmp_path,
        {"provider": "openai", "api_key": None, "output_mode": "strict", "app_env": "production"},
    )

    with pytest.raises(RuntimeError, match="AI 求职策略"):
        service.generate_career_strategy_report()

    assert service.store.load().strategy_reports == []


def test_generate_job_priority_scores_groups_active_jobs_and_filters_archived(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "strategy-v1"})
    archived = service.create_job(
        JobOpportunityIn(
            company="OldCo",
            role="Archived Role",
            source_url=None,
            description="负责构建 AI Web 应用，要求熟悉 Python、FastAPI、React、PostgreSQL 和测试。",
        )
    )
    service.archive_job(archived.id)

    scores = service.generate_job_priority_scores()

    assert scores
    assert all(isinstance(item, JobPriorityScore) for item in scores)
    assert archived.id not in {item.job_id for item in scores}
    assert {item.priority_bucket for item in scores} <= {"优先投递", "改简历后投递", "暂不建议投递"}
    assert all(item.reason and item.recommended_next_action and item.ai_call_id for item in scores)
    assert service.list_latest_job_priority_scores()[0].company


def test_generate_job_priority_scores_can_include_archived_jobs(tmp_path):
    service = build_service(tmp_path, {"provider": "mock"})
    archived = service.create_job(
        JobOpportunityIn(
            company="OldCo",
            role="Archived Role",
            source_url=None,
            description="负责构建 AI Web 应用，要求熟悉 Python、FastAPI、React、PostgreSQL 和测试。",
        )
    )
    service.archive_job(archived.id)

    scores = service.generate_job_priority_scores(include_archived=True)

    assert archived.id in {item.job_id for item in scores}


def test_production_job_priority_scores_do_not_create_placeholder_on_ai_failure(tmp_path):
    service = build_service(
        tmp_path,
        {"provider": "openai", "api_key": None, "output_mode": "strict", "app_env": "production"},
    )

    with pytest.raises(RuntimeError, match="AI 岗位优先级"):
        service.generate_job_priority_scores()

    assert service.store.load().job_priority_scores == []


def test_generate_interview_prep_pack_uses_job_and_resume_version_context(tmp_path):
    service = build_service(tmp_path, {"provider": "mock", "model": "strategy-v1"})
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]
    version = service.create_resume_version(
        ResumeVersionIn(
            resume_id=resume.id,
            target_job_id=job.id,
            title="面试准备版本",
            content=resume.content,
            template_settings=resume.template_settings,
        )
    )

    pack = service.generate_interview_prep_pack(InterviewPrepPackIn(job_id=job.id, resume_version_id=version.id))

    assert pack.job_id == job.id
    assert pack.resume_version_id == version.id
    assert pack.source == "ai"
    assert pack.generation_status == "completed"
    assert pack.technical_questions
    assert pack.project_deep_dive_questions
    assert pack.behavioral_questions
    assert pack.self_introduction_outline
    assert pack.interviewer_questions
    assert pack.weak_point_defense_notes
    assert pack.ai_call_id
    assert service.list_interview_prep_packs(job_id=job.id)[0].id == pack.id


def test_generate_interview_prep_pack_rejects_invalid_target(tmp_path):
    service = build_service(tmp_path, {"provider": "mock"})

    with pytest.raises(ValueError, match="不存在"):
        service.generate_interview_prep_pack(InterviewPrepPackIn(job_id="missing", resume_version_id="missing"))

    assert service.store.load().interview_prep_packs == []


def test_production_interview_prep_does_not_create_placeholder_on_ai_failure(tmp_path):
    service = build_service(
        tmp_path,
        {"provider": "openai", "api_key": None, "output_mode": "strict", "app_env": "production"},
    )
    job = service.list_jobs()[0]
    resume = service.list_resumes()[0]
    version = service.create_resume_version(
        ResumeVersionIn(
            resume_id=resume.id,
            target_job_id=job.id,
            title="生产面试准备",
            content=resume.content,
            template_settings=resume.template_settings,
        )
    )

    with pytest.raises(RuntimeError, match="AI 面试准备"):
        service.generate_interview_prep_pack(InterviewPrepPackIn(job_id=job.id, resume_version_id=version.id))

    assert service.store.load().interview_prep_packs == []
