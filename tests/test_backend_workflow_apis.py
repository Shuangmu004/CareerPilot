from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, service
from backend.app.redis_runtime import MemoryRedisRuntime
from backend.app.schemas import (
    AiTask,
    AiTaskStatus,
    AiTaskType,
    ApiState,
    Application,
    ApplicationEvent,
    ApplicationEventType,
    ApplicationStatus,
    BasicInfo,
    JobOpportunity,
    MatchEvidence,
    MatchReport,
    Resume,
    ResumeContent,
    ResumeVersion,
    RewritePlanItem,
)
from backend.app.store import JsonStore


@pytest.fixture()
def workflow_client(tmp_path):
    original_store = service.store
    original_runtime = service.task_runtime
    service.store = JsonStore(tmp_path / "workflow-state.json")
    service.task_runtime = MemoryRedisRuntime(namespace="careerpilot:test:workflow", enabled=True)
    try:
        yield TestClient(app)
    finally:
        service.store = original_store
        service.task_runtime = original_runtime


def _resume_content() -> ResumeContent:
    return ResumeContent(
        basic=BasicInfo(name="测试用户", role="后端工程师"),
        summary="具备后端服务、数据库与 AI 应用经验。",
        experience=[],
        projects=[],
        skills=["Python", "FastAPI", "PostgreSQL"],
    )


def _workflow_state() -> ApiState:
    job = JobOpportunity(
        id="job-workflow-1",
        company="示例公司",
        role="后端开发",
        description="负责后端服务开发、数据库设计、接口治理和 AI 能力接入，要求熟悉 Python FastAPI PostgreSQL。",
        analysis_id="analysis-1",
        analysis_stale=False,
    )
    resume = Resume(id="resume-1", title="主简历", content=_resume_content())
    version = ResumeVersion(
        id="version-1",
        resume_id=resume.id,
        target_job_id=job.id,
        title="后端开发定制版",
        content=resume.content,
    )
    report = MatchReport(
        id="report-1",
        job_id=job.id,
        resume_id=resume.id,
        resume_version_id=version.id,
        score=82,
        matched_requirements=["Python", "FastAPI"],
        missing_requirements=["高并发经验"],
        evidence=[MatchEvidence(job_requirement="FastAPI", resume_section="skills", excerpt="FastAPI")],
        risks=["缺少高并发项目量化"],
        rewrite_plan=[
            RewritePlanItem(
                target_section="experience.0.bullets.0",
                original="负责后端开发",
                proposed="负责高可用后端服务开发",
                rationale="更贴合岗位要求",
                job_requirement="后端服务开发",
            )
        ],
    )
    application = Application(
        id="application-1",
        job_id=job.id,
        status=ApplicationStatus.ready_to_apply,
        resume_version_id=version.id,
        follow_up_date=date(2026, 7, 20),
        notes="等待跟进",
    )
    event = ApplicationEvent(
        id="event-1",
        application_id=application.id,
        event_type=ApplicationEventType.follow_up,
        title="跟进 HR",
        due_date=date(2026, 7, 20),
    )
    return ApiState(
        jobs=[job],
        resumes=[resume],
        versions=[version],
        match_reports=[report],
        applications=[application],
        application_events=[event],
    )


def test_workflow_overview_tolerates_empty_data(workflow_client):
    response = workflow_client.get("/api/workflow/overview")

    assert response.status_code == 200
    body = response.json()
    assert body["totals"]["jobs"] == 0
    assert body["job_workflows"] == []
    assert body["next_actions"][0]["type"] == "create-job"
    assert body["next_actions"][0]["route"]["tab"] == "jobs"


def test_workflow_overview_includes_job_report_version_application_state(workflow_client):
    service.store.save(_workflow_state())

    response = workflow_client.get("/api/workflow/overview")

    assert response.status_code == 200
    body = response.json()
    workflow = body["job_workflows"][0]
    assert workflow["job_id"] == "job-workflow-1"
    assert workflow["analysis_state"]["status"] == "ready"
    assert workflow["match_report_state"]["report_id"] == "report-1"
    assert workflow["tailored_resume_state"]["version_id"] == "version-1"
    assert workflow["application_state"]["application_id"] == "application-1"
    assert workflow["follow_up_state"]["follow_up_date"] == "2026-07-20"


def test_jobs_workflow_list_and_single_response(workflow_client):
    service.store.save(_workflow_state())

    listed = workflow_client.get("/api/jobs/workflow")
    single = workflow_client.get("/api/jobs/job-workflow-1/workflow")

    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert single.status_code == 200
    assert single.json()["job_id"] == "job-workflow-1"
    assert single.json()["next_action"]["target_entity"] == {"type": "application", "id": "application-1"}


def test_next_actions_dashboard_job_and_application_scopes(workflow_client):
    service.store.save(_workflow_state())

    dashboard = workflow_client.get("/api/next-actions", params={"scope": "dashboard"})
    job = workflow_client.get("/api/next-actions", params={"scope": "job", "job_id": "job-workflow-1"})
    application = workflow_client.get(
        "/api/next-actions",
        params={"scope": "application", "application_id": "application-1"},
    )

    assert dashboard.status_code == 200
    assert job.status_code == 200
    assert application.status_code == 200
    assert dashboard.json()[0]["route"]["tab"] in {"applications", "jobs", "resume-studio"}
    assert job.json()[0]["target_entity"]["id"] == "application-1"
    assert application.json()[0]["type"] == "follow-up"


def test_workflow_errors_use_standard_envelope(workflow_client):
    missing = workflow_client.get("/api/jobs/missing-job/workflow")
    invalid = workflow_client.get("/api/next-actions", params={"scope": "job"})

    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"
    assert missing.json()["error"]["message"] == "资源不存在"
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"
    assert invalid.json()["error"]["field_errors"]


def test_ai_task_result_and_detail_include_route_metadata(workflow_client):
    state = _workflow_state()
    state.ai_tasks.append(
        AiTask(
            id="task-report-1",
            task_type=AiTaskType.match_report,
            status=AiTaskStatus.succeeded,
            input_context={"job_id": "job-workflow-1", "resume_id": "resume-1"},
            idempotency_key="task-report-key",
            result_ref="report-1",
            result={"report_id": "report-1", "job_id": "job-workflow-1"},
        )
    )
    state.ai_tasks.append(
        AiTask(
            id="task-suggestions-1",
            task_type=AiTaskType.resume_suggestions,
            status=AiTaskStatus.succeeded,
            input_context={"resume_version_id": "version-1", "target_job_id": "job-workflow-1"},
            idempotency_key="task-suggestions-key",
            result={"suggestion_ids": ["suggestion-1"], "resume_version_id": "version-1"},
        )
    )
    service.store.save(state)

    report_result = workflow_client.get("/api/ai-tasks/task-report-1/result")
    report_detail = workflow_client.get("/api/ai-tasks/task-report-1")
    suggestions_result = workflow_client.get("/api/ai-tasks/task-suggestions-1/result")

    assert report_result.status_code == 200
    assert report_result.json()["route"] == {
        "tab": "jobs",
        "anchor": "match-report-result",
        "params": {"job_id": "job-workflow-1", "report_id": "report-1"},
    }
    assert report_detail.json()["route"]["anchor"] == "match-report-result"
    assert suggestions_result.json()["route"]["tab"] == "resume-studio"
    assert suggestions_result.json()["route"]["anchor"] == "resume-suggestions-result"
