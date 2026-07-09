from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .schemas import (
    AiCacheClearSummary,
    AiSuggestion,
    AiSuggestionIn,
    AiTask,
    AiTaskCreateIn,
    AiTaskCreateResponse,
    AiTaskDetail,
    AiTaskRetryResponse,
    Application,
    ApplicationEvent,
    ApplicationEventIn,
    ApplicationIn,
    CareerStrategyReport,
    CareerStrategyReportIn,
    CleanupGeneratedRecordsIn,
    CleanupGeneratedRecordsSummary,
    DashboardSummary,
    EvidenceCandidate,
    EvidenceCandidateAction,
    EvidenceItem,
    EvidenceItemIn,
    EvidenceUsage,
    FitAssessment,
    InterviewPrepPack,
    InterviewPrepPackIn,
    JobAnalysis,
    JobWorkflowState,
    JobOpportunity,
    JobOpportunityIn,
    JobPriorityScore,
    JobPriorityScoreIn,
    JobStatusAction,
    MatchReport,
    MatchReportIn,
    PdfExport,
    RenameVersionIn,
    Resume,
    ResumeIn,
    ResumeVersion,
    ResumeVersionIn,
    SuggestionAction,
    NextAction,
    WorkflowOverview,
)
from .runtime_config import cors_origins, runtime_config_status, runtime_health_status
from .seed import default_store
from .services import CareerPilotService


app = FastAPI(title="CareerPilot API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

service = CareerPilotService(default_store())
EXPORTS_DIR = Path(__file__).resolve().parents[1] / "exports"
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
FRONTEND_INDEX = FRONTEND_DIST / "index.html"

if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")


def serve_frontend_index() -> FileResponse:
    if not FRONTEND_INDEX.exists():
        raise HTTPException(status_code=404, detail="前端构建产物不存在，请先运行 npm run build")
    return FileResponse(FRONTEND_INDEX, media_type="text/html")


def error_payload(
    code: str,
    message: str,
    detail: Optional[Any] = None,
    retryable: bool = False,
    field_errors: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "detail": detail,
            "retryable": retryable,
            "field_errors": field_errors or [],
        }
    }


def error_response(
    status_code: int,
    code: str,
    message: str,
    detail: Optional[Any] = None,
    retryable: bool = False,
    field_errors: Optional[List[Dict[str, Any]]] = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_payload(code, message, detail=detail, retryable=retryable, field_errors=field_errors),
    )


@app.get("/", include_in_schema=False)
def frontend_root() -> FileResponse:
    return serve_frontend_index()


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "careerpilot"}


@app.get("/api/config/status")
def config_status() -> dict:
    status = runtime_config_status()
    status["generated_records"] = service.generated_records_audit()
    status["ai_runtime"] = service.ai_runtime_status()
    return status


@app.get("/api/config/health")
def config_health() -> dict:
    status = runtime_health_status()
    status["generated_records"] = service.generated_records_audit()
    status["ai_runtime"] = service.ai_runtime_status()
    return status


@app.get("/api/ai/runtime-status")
def ai_runtime_status() -> dict:
    return service.ai_runtime_status()


@app.delete("/api/ai/cache", response_model=AiCacheClearSummary)
def clear_ai_cache() -> dict:
    return service.clear_ai_cache()


@app.post("/api/ai-tasks", response_model=AiTaskCreateResponse)
def create_ai_task(payload: AiTaskCreateIn) -> AiTaskCreateResponse:
    return service.create_ai_task(payload)


@app.get("/api/ai-tasks", response_model=List[AiTask])
def list_ai_tasks() -> List[AiTask]:
    return service.list_ai_tasks()


@app.get("/api/ai-tasks/{task_id}", response_model=AiTaskDetail)
def get_ai_task(task_id: str) -> AiTaskDetail:
    task = service.get_ai_task_detail(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="AI 任务不存在")
    return task


@app.post("/api/ai-tasks/{task_id}/cancel", response_model=AiTask)
def cancel_ai_task(task_id: str) -> AiTask:
    task = service.cancel_ai_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="AI 任务不存在")
    return task


@app.post("/api/ai-tasks/{task_id}/retry", response_model=AiTaskRetryResponse)
def retry_ai_task(task_id: str) -> AiTaskRetryResponse:
    response = service.retry_ai_task(task_id)
    if not response:
        raise HTTPException(status_code=404, detail="AI 任务不存在")
    return response


@app.get("/api/ai-tasks/{task_id}/result")
def get_ai_task_result(task_id: str) -> dict:
    result = service.get_ai_task_result(task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="任务结果尚未生成")
    return result


@app.get("/api/ai-tasks/{task_id}/events")
def stream_ai_task_events(
    task_id: str,
    last_event_id: Optional[str] = Header(default=None, alias="Last-Event-ID"),
    after: Optional[str] = None,
) -> StreamingResponse:
    if not service.get_ai_task(task_id):
        raise HTTPException(status_code=404, detail="AI 任务不存在")
    return StreamingResponse(
        service.stream_ai_task_events(task_id, after_id=after or last_event_id),
        media_type="text/event-stream",
    )


@app.delete("/api/ai-tasks/{task_id}")
def delete_ai_task(task_id: str) -> dict:
    deleted = service.delete_ai_task(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="AI 任务不存在")
    return {"deleted": True}


@app.get("/api/dashboard", response_model=DashboardSummary)
def dashboard() -> DashboardSummary:
    return service.get_dashboard()


@app.get("/api/workflow/overview", response_model=WorkflowOverview)
def workflow_overview() -> WorkflowOverview:
    return service.build_workflow_overview()


@app.get("/api/next-actions", response_model=List[NextAction])
def next_actions(
    scope: str = "dashboard",
    job_id: Optional[str] = None,
    application_id: Optional[str] = None,
    limit: int = 10,
):
    if scope not in {"dashboard", "job", "application"}:
        return error_response(
            422,
            "VALIDATION_ERROR",
            "参数不合法",
            field_errors=[{"field": "scope", "message": "scope 必须是 dashboard、job 或 application"}],
        )
    if limit < 0 or limit > 50:
        return error_response(
            422,
            "VALIDATION_ERROR",
            "参数不合法",
            field_errors=[{"field": "limit", "message": "limit 必须在 0 到 50 之间"}],
        )
    if scope == "job" and not job_id:
        return error_response(
            422,
            "VALIDATION_ERROR",
            "参数不合法",
            field_errors=[{"field": "job_id", "message": "scope=job 时必须提供 job_id"}],
        )
    if scope == "application" and not application_id:
        return error_response(
            422,
            "VALIDATION_ERROR",
            "参数不合法",
            field_errors=[{"field": "application_id", "message": "scope=application 时必须提供 application_id"}],
        )
    if job_id and not service.get_job(job_id):
        return error_response(404, "NOT_FOUND", "资源不存在", detail={"job_id": job_id})
    if application_id and not service.get_application(application_id):
        return error_response(404, "NOT_FOUND", "资源不存在", detail={"application_id": application_id})
    return service.build_next_actions(scope=scope, job_id=job_id, application_id=application_id, limit=limit)


@app.get("/api/jobs", response_model=List[JobOpportunity])
def list_jobs(
    q: Optional[str] = None,
    status: Optional[str] = None,
    archived: Optional[bool] = None,
    analysis: Optional[str] = None,
) -> List[JobOpportunity]:
    return service.list_jobs(q=q, status=status, archived=archived, analysis=analysis)


@app.post("/api/jobs", response_model=JobOpportunity)
def create_job(payload: JobOpportunityIn) -> JobOpportunity:
    return service.create_job(payload)


@app.get("/api/jobs/workflow", response_model=List[JobWorkflowState])
def jobs_workflow() -> List[JobWorkflowState]:
    return service.build_jobs_workflow()


@app.get("/api/jobs/{job_id}/workflow", response_model=JobWorkflowState)
def job_workflow(job_id: str):
    workflow = service.build_job_workflow(job_id)
    if not workflow:
        return error_response(404, "NOT_FOUND", "资源不存在", detail={"job_id": job_id})
    return workflow


@app.get("/api/jobs/{job_id}", response_model=JobOpportunity)
def get_job(job_id: str) -> JobOpportunity:
    job = service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return job


@app.put("/api/jobs/{job_id}", response_model=JobOpportunity)
def update_job(job_id: str, payload: JobOpportunityIn) -> JobOpportunity:
    job = service.update_job(job_id, payload)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return job


@app.delete("/api/jobs/{job_id}")
def delete_job(job_id: str) -> dict:
    deleted = service.delete_job(job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return {"deleted": True}


@app.patch("/api/jobs/{job_id}/status", response_model=JobOpportunity)
def update_job_status(job_id: str, payload: JobStatusAction) -> JobOpportunity:
    job = service.update_job_status(job_id, payload.status)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return job


@app.post("/api/jobs/{job_id}/archive", response_model=JobOpportunity)
def archive_job(job_id: str) -> JobOpportunity:
    job = service.archive_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return job


@app.post("/api/jobs/{job_id}/restore", response_model=JobOpportunity)
def restore_job(job_id: str) -> JobOpportunity:
    job = service.restore_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return job


@app.post("/api/jobs/bulk-analyze")
def bulk_analyze_jobs() -> dict:
    return service.bulk_analyze_jobs()


@app.post("/api/jobs/{job_id}/analyze", response_model=JobAnalysis)
def analyze_job(job_id: str) -> JobAnalysis:
    analysis = service.analyze_job(job_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return analysis


@app.get("/api/jobs/{job_id}/analysis", response_model=JobAnalysis)
def get_job_analysis(job_id: str) -> JobAnalysis:
    analysis = service.latest_analysis_for_job(job_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="分析结果不存在")
    return analysis


@app.get("/api/jobs/{job_id}/fit/{resume_id}", response_model=FitAssessment)
def assess_fit(job_id: str, resume_id: str) -> FitAssessment:
    fit = service.assess_fit(job_id, resume_id)
    if not fit:
        raise HTTPException(status_code=404, detail="岗位分析或简历不存在")
    return fit


@app.get("/api/match-reports", response_model=List[MatchReport])
def list_match_reports(
    job_id: Optional[str] = None,
    resume_id: Optional[str] = None,
    source: Optional[str] = None,
    status: Optional[str] = None,
) -> List[MatchReport]:
    return service.list_match_reports(job_id=job_id, resume_id=resume_id, source=source, status=status)


@app.post("/api/match-reports", response_model=MatchReport)
def create_match_report(payload: MatchReportIn) -> MatchReport:
    report = service.create_match_report(payload.job_id, payload.resume_id)
    if not report:
        raise HTTPException(status_code=404, detail="岗位或简历不存在")
    return report


@app.get("/api/match-reports/{report_id}", response_model=MatchReport)
def get_match_report(report_id: str) -> MatchReport:
    report = service.get_match_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="匹配报告不存在")
    return report


@app.post("/api/match-reports/{report_id}/tailored-version", response_model=ResumeVersion)
def create_tailored_version(report_id: str) -> ResumeVersion:
    version = service.create_tailored_version_from_report(report_id)
    if not version:
        raise HTTPException(status_code=404, detail="匹配报告不存在或关联数据已失效")
    return version


@app.post("/api/match-reports/{report_id}/retry", response_model=MatchReport)
def retry_match_report(report_id: str) -> MatchReport:
    report = service.retry_match_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="匹配报告不存在")
    return report


@app.delete("/api/match-reports/{report_id}")
def delete_match_report(report_id: str) -> dict:
    deleted = service.delete_match_report(report_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="匹配报告不存在")
    return {"deleted": True}


@app.get("/api/strategy-reports", response_model=List[CareerStrategyReport])
def list_strategy_reports() -> List[CareerStrategyReport]:
    return service.list_career_strategy_reports()


@app.post("/api/strategy-reports", response_model=CareerStrategyReport)
def create_strategy_report(payload: CareerStrategyReportIn = CareerStrategyReportIn()) -> CareerStrategyReport:
    try:
        return service.generate_career_strategy_report()
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@app.post("/api/strategy-reports/stream")
def stream_strategy_report() -> StreamingResponse:
    return StreamingResponse(service.stream_career_strategy_report(), media_type="text/event-stream")


@app.get("/api/strategy-reports/{report_id}", response_model=CareerStrategyReport)
def get_strategy_report(report_id: str) -> CareerStrategyReport:
    report = service.get_career_strategy_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="策略报告不存在")
    return report


@app.delete("/api/strategy-reports/{report_id}")
def delete_strategy_report(report_id: str) -> dict:
    deleted = service.delete_career_strategy_report(report_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="策略报告不存在")
    return {"deleted": True}


@app.get("/api/job-priority-scores", response_model=List[JobPriorityScore])
def list_job_priority_scores() -> List[JobPriorityScore]:
    return service.list_latest_job_priority_scores()


@app.post("/api/job-priority-scores", response_model=List[JobPriorityScore])
def create_job_priority_scores(payload: JobPriorityScoreIn = JobPriorityScoreIn()) -> List[JobPriorityScore]:
    try:
        return service.generate_job_priority_scores(include_archived=payload.include_archived)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@app.delete("/api/job-priority-scores/{score_id}")
def delete_job_priority_score(score_id: str) -> dict:
    deleted = service.delete_job_priority_score(score_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="岗位优先级不存在")
    return {"deleted": True}


@app.get("/api/interview-prep-packs", response_model=List[InterviewPrepPack])
def list_interview_prep_packs(
    job_id: Optional[str] = None,
    resume_version_id: Optional[str] = None,
) -> List[InterviewPrepPack]:
    return service.list_interview_prep_packs(job_id=job_id, resume_version_id=resume_version_id)


@app.post("/api/interview-prep-packs", response_model=InterviewPrepPack)
def create_interview_prep_pack(payload: InterviewPrepPackIn) -> InterviewPrepPack:
    try:
        return service.generate_interview_prep_pack(payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@app.post("/api/interview-prep-packs/stream")
def stream_interview_prep_pack(payload: InterviewPrepPackIn) -> StreamingResponse:
    return StreamingResponse(service.stream_interview_prep_pack(payload), media_type="text/event-stream")


@app.get("/api/interview-prep-packs/{pack_id}", response_model=InterviewPrepPack)
def get_interview_prep_pack(pack_id: str) -> InterviewPrepPack:
    pack = service.get_interview_prep_pack(pack_id)
    if not pack:
        raise HTTPException(status_code=404, detail="面试准备包不存在")
    return pack


@app.delete("/api/interview-prep-packs/{pack_id}")
def delete_interview_prep_pack(pack_id: str) -> dict:
    deleted = service.delete_interview_prep_pack(pack_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="面试准备包不存在")
    return {"deleted": True}


@app.post("/api/evidence-items", response_model=EvidenceItem)
def create_evidence_item(payload: EvidenceItemIn) -> EvidenceItem:
    return service.create_evidence_item(payload)


@app.get("/api/evidence-items", response_model=List[EvidenceItem])
def list_evidence_items(
    evidence_type: Optional[str] = None,
    tag: Optional[str] = None,
    related_skill: Optional[str] = None,
    archived: Optional[bool] = False,
) -> List[EvidenceItem]:
    return service.list_evidence_items(
        evidence_type=evidence_type,
        tag=tag,
        related_skill=related_skill,
        archived=archived,
    )


@app.get("/api/evidence-items/{item_id}", response_model=EvidenceItem)
def get_evidence_item(item_id: str) -> EvidenceItem:
    item = service.get_evidence_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="素材不存在")
    return item


@app.put("/api/evidence-items/{item_id}", response_model=EvidenceItem)
def update_evidence_item(item_id: str, payload: EvidenceItemIn) -> EvidenceItem:
    item = service.update_evidence_item(item_id, payload)
    if not item:
        raise HTTPException(status_code=404, detail="素材不存在")
    return item


@app.post("/api/evidence-items/{item_id}/archive", response_model=EvidenceItem)
def archive_evidence_item(item_id: str) -> EvidenceItem:
    item = service.archive_evidence_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="素材不存在")
    return item


@app.post("/api/evidence-items/{item_id}/restore", response_model=EvidenceItem)
def restore_evidence_item(item_id: str) -> EvidenceItem:
    item = service.restore_evidence_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="素材不存在")
    return item


@app.delete("/api/evidence-items/{item_id}")
def delete_evidence_item(item_id: str) -> dict:
    deleted = service.delete_evidence_item(item_id)
    if not deleted:
        raise HTTPException(status_code=400, detail="素材不存在或仍被 AI 输出引用")
    return {"deleted": True}


@app.get("/api/evidence-items/{item_id}/usage", response_model=List[EvidenceUsage])
def list_evidence_usage(item_id: str) -> List[EvidenceUsage]:
    if not service.get_evidence_item(item_id):
        raise HTTPException(status_code=404, detail="素材不存在")
    return service.list_evidence_usage(item_id)


@app.post("/api/evidence-candidates/extract", response_model=List[EvidenceCandidate])
def extract_evidence_candidates() -> List[EvidenceCandidate]:
    try:
        return service.extract_evidence_candidates()
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@app.get("/api/evidence-candidates", response_model=List[EvidenceCandidate])
def list_evidence_candidates(status: Optional[str] = None) -> List[EvidenceCandidate]:
    return service.list_evidence_candidates(status=status)


@app.post("/api/evidence-candidates/{candidate_id}/accept", response_model=EvidenceCandidate)
def accept_evidence_candidate(candidate_id: str, payload: EvidenceCandidateAction = EvidenceCandidateAction()) -> EvidenceCandidate:
    candidate = service.accept_evidence_candidate(candidate_id, payload)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选素材不存在")
    return candidate


@app.post("/api/evidence-candidates/{candidate_id}/reject", response_model=EvidenceCandidate)
def reject_evidence_candidate(candidate_id: str) -> EvidenceCandidate:
    candidate = service.reject_evidence_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选素材不存在")
    return candidate


@app.delete("/api/evidence-candidates/{candidate_id}")
def delete_evidence_candidate(candidate_id: str) -> dict:
    deleted = service.delete_evidence_candidate(candidate_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="候选素材不存在")
    return {"deleted": True}


@app.get("/api/resumes", response_model=List[Resume])
def list_resumes() -> List[Resume]:
    return service.list_resumes()


@app.post("/api/resumes", response_model=Resume)
def create_resume(payload: ResumeIn) -> Resume:
    return service.create_resume(payload)


@app.get("/api/resumes/{resume_id}", response_model=Resume)
def get_resume(resume_id: str) -> Resume:
    resume = service.get_resume(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="简历不存在")
    return resume


@app.put("/api/resumes/{resume_id}", response_model=Resume)
def update_resume(resume_id: str, payload: ResumeIn) -> Resume:
    resume = service.update_resume(resume_id, payload)
    if not resume:
        raise HTTPException(status_code=404, detail="简历不存在")
    return resume


@app.delete("/api/resumes/{resume_id}")
def delete_resume(resume_id: str) -> dict:
    deleted = service.delete_resume(resume_id)
    if not deleted:
        raise HTTPException(status_code=400, detail="简历不存在或仍有关联版本、报告、投递或导出记录")
    return {"deleted": True}


@app.get("/api/resume-versions", response_model=List[ResumeVersion])
def list_versions() -> List[ResumeVersion]:
    return service.list_resume_versions()


@app.post("/api/resume-versions", response_model=ResumeVersion)
def create_version(payload: ResumeVersionIn) -> ResumeVersion:
    return service.create_resume_version(payload)


@app.get("/api/resume-versions/{version_id}", response_model=ResumeVersion)
def get_version(version_id: str) -> ResumeVersion:
    version = service.get_resume_version(version_id)
    if not version:
        raise HTTPException(status_code=404, detail="简历版本不存在")
    return version


@app.put("/api/resume-versions/{version_id}", response_model=ResumeVersion)
def update_version(version_id: str, payload: ResumeVersionIn) -> ResumeVersion:
    version = service.update_resume_version(version_id, payload)
    if not version:
        raise HTTPException(status_code=404, detail="简历版本不存在")
    return version


@app.post("/api/resume-versions/{version_id}/copy", response_model=ResumeVersion)
def copy_version(version_id: str) -> ResumeVersion:
    version = service.copy_resume_version(version_id)
    if not version:
        raise HTTPException(status_code=404, detail="简历版本不存在")
    return version


@app.patch("/api/resume-versions/{version_id}/rename", response_model=ResumeVersion)
def rename_version(version_id: str, payload: RenameVersionIn) -> ResumeVersion:
    version = service.rename_resume_version(version_id, payload.title)
    if not version:
        raise HTTPException(status_code=404, detail="简历版本不存在")
    return version


@app.post("/api/resume-versions/{version_id}/rollback", response_model=ResumeVersion)
def rollback_version(version_id: str) -> ResumeVersion:
    version = service.rollback_resume_version(version_id)
    if not version:
        raise HTTPException(status_code=404, detail="简历版本不存在")
    return version


@app.delete("/api/resume-versions/{version_id}")
def delete_version(version_id: str) -> dict:
    deleted = service.delete_resume_version(version_id)
    if not deleted:
        raise HTTPException(status_code=400, detail="简历版本不存在或已被投递记录使用")
    return {"deleted": True}


@app.post("/api/suggestions", response_model=List[AiSuggestion])
def generate_suggestions(payload: AiSuggestionIn) -> List[AiSuggestion]:
    try:
        suggestions = service.generate_suggestions(
            payload.resume_version_id,
            payload.target_job_id,
            payload.prompt_intent,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    if not suggestions:
        raise HTTPException(status_code=404, detail="简历版本不存在")
    return suggestions


@app.get("/api/suggestions", response_model=List[AiSuggestion])
def list_suggestions(
    resume_version_id: Optional[str] = None,
    target_job_id: Optional[str] = None,
    status: Optional[str] = None,
    include_untraceable: bool = False,
) -> List[AiSuggestion]:
    return service.list_suggestions(
        resume_version_id=resume_version_id,
        target_job_id=target_job_id,
        status=status,
        include_untraceable=include_untraceable,
    )


@app.patch("/api/suggestions/{suggestion_id}", response_model=AiSuggestion)
def update_suggestion(suggestion_id: str, payload: SuggestionAction) -> AiSuggestion:
    suggestion = service.update_suggestion_status(suggestion_id, payload.action)
    if not suggestion:
        raise HTTPException(status_code=404, detail="建议不存在")
    return suggestion


@app.delete("/api/suggestions/{suggestion_id}")
def delete_suggestion(suggestion_id: str) -> dict:
    deleted = service.delete_suggestion(suggestion_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="建议不存在")
    return {"deleted": True}


@app.post("/api/generated-records/cleanup", response_model=CleanupGeneratedRecordsSummary)
def cleanup_generated_records(payload: CleanupGeneratedRecordsIn = CleanupGeneratedRecordsIn()) -> dict:
    return service.cleanup_generated_records(dry_run=payload.dry_run)


@app.get("/api/pdf-exports", response_model=List[PdfExport])
def list_exports() -> List[PdfExport]:
    return service.list_exports()


@app.post("/api/resume-versions/{version_id}/export", response_model=PdfExport)
def export_pdf(version_id: str) -> PdfExport:
    return service.create_pdf_export(version_id, EXPORTS_DIR)


@app.get("/api/pdf-exports/{export_id}/download")
def download_export(export_id: str) -> FileResponse:
    export = next((item for item in service.list_exports() if item.id == export_id), None)
    if not export or not export.file_path:
        raise HTTPException(status_code=404, detail="导出文件不存在")
    path = Path(export.file_path)
    media_type = "application/pdf" if path.suffix == ".pdf" else "text/html"
    return FileResponse(export.file_path, media_type=media_type, filename=path.name)


@app.delete("/api/pdf-exports/{export_id}")
def delete_export(export_id: str) -> dict:
    deleted = service.delete_pdf_export(export_id, EXPORTS_DIR)
    if not deleted:
        raise HTTPException(status_code=404, detail="导出记录不存在")
    return {"deleted": True}


@app.get("/api/applications", response_model=List[Application])
def list_applications() -> List[Application]:
    return service.list_applications()


@app.post("/api/applications", response_model=Application)
def create_application(payload: ApplicationIn) -> Application:
    return service.create_application(payload)


@app.get("/api/applications/{application_id}", response_model=Application)
def get_application(application_id: str) -> Application:
    application = service.get_application(application_id)
    if not application:
        raise HTTPException(status_code=404, detail="投递记录不存在")
    return application


@app.put("/api/applications/{application_id}", response_model=Application)
def update_application(application_id: str, payload: ApplicationIn) -> Application:
    application = service.update_application(application_id, payload)
    if not application:
        raise HTTPException(status_code=404, detail="投递记录不存在")
    return application


@app.delete("/api/applications/{application_id}")
def delete_application(application_id: str) -> dict:
    deleted = service.delete_application(application_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="投递记录不存在")
    return {"deleted": True}


@app.get("/api/applications/{application_id}/events", response_model=List[ApplicationEvent])
def list_application_events(application_id: str) -> List[ApplicationEvent]:
    if not service.store.get_item("applications", application_id):
        raise HTTPException(status_code=404, detail="投递记录不存在")
    return service.list_application_events(application_id)


@app.post("/api/applications/{application_id}/events", response_model=ApplicationEvent)
def create_application_event(application_id: str, payload: ApplicationEventIn) -> ApplicationEvent:
    event = service.create_application_event(application_id, payload)
    if not event:
        raise HTTPException(status_code=404, detail="投递记录不存在")
    return event


@app.get("/api/application-events/{event_id}", response_model=ApplicationEvent)
def get_application_event(event_id: str) -> ApplicationEvent:
    event = service.get_application_event(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="投递事件不存在")
    return event


@app.put("/api/application-events/{event_id}", response_model=ApplicationEvent)
def update_application_event(event_id: str, payload: ApplicationEventIn) -> ApplicationEvent:
    event = service.update_application_event(event_id, payload)
    if not event:
        raise HTTPException(status_code=404, detail="投递事件不存在")
    return event


@app.delete("/api/application-events/{event_id}")
def delete_application_event(event_id: str) -> dict:
    deleted = service.delete_application_event(event_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="投递事件不存在")
    return {"deleted": True}


@app.get("/{full_path:path}", include_in_schema=False)
def frontend_fallback(full_path: str) -> FileResponse:
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="接口不存在")

    requested = (FRONTEND_DIST / full_path).resolve()
    frontend_root = FRONTEND_DIST.resolve()
    if requested.is_file() and requested.is_relative_to(frontend_root):
        return FileResponse(requested)

    return serve_frontend_index()
