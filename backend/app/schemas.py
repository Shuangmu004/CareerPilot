from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, HttpUrl, computed_field, field_validator


def new_id() -> str:
    return uuid4().hex


class ApplicationStatus(str, Enum):
    saved = "saved"
    ready_to_apply = "ready-to-apply"
    applied = "applied"
    interview = "interview"
    offer = "offer"
    rejected = "rejected"
    archived = "archived"


class JobStatus(str, Enum):
    active = "active"
    watching = "watching"
    applied = "applied"
    archived = "archived"


class ResumeVersionStatus(str, Enum):
    active = "active"
    archived = "archived"


class MatchReportStatus(str, Enum):
    active = "active"
    deleted = "deleted"


class ApplicationEventType(str, Enum):
    status_change = "status-change"
    follow_up = "follow-up"
    interview = "interview"
    note = "note"
    email_draft = "email-draft"


class SuggestionStatus(str, Enum):
    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"
    superseded = "superseded"


class ExportStatus(str, Enum):
    pending = "pending"
    completed = "completed"
    failed = "failed"


class MatchReportSource(str, Enum):
    ai = "ai"
    rules = "rules"


class GenerationStatus(str, Enum):
    completed = "completed"
    fallback = "fallback"
    failed = "failed"


class AiCallStatus(str, Enum):
    completed = "completed"
    failed = "failed"
    fallback = "fallback"


class AiTaskStatus(str, Enum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"
    cancelled = "cancelled"
    stale = "stale"


class AiTaskType(str, Enum):
    job_analysis = "job-analysis"
    match_report = "match-report"
    resume_suggestions = "resume-suggestions"
    career_strategy = "career-strategy"
    job_priority = "job-priority"
    interview_prep = "interview-prep"
    evidence_extraction = "evidence-extraction"


class AiRunStage(str, Enum):
    acknowledged = "acknowledged"
    queued = "queued"
    preparing_context = "preparing_context"
    cache_lookup = "cache_lookup"
    cache_hit = "cache_hit"
    model_routing = "model_routing"
    calling_model = "calling_model"
    streaming_or_generating = "streaming_or_generating"
    streaming = "streaming"
    validating_output = "validating_output"
    saving_result = "saving_result"
    completed = "completed"
    failed = "failed"


class EvidenceType(str, Enum):
    project_evidence = "project-evidence"
    skill_evidence = "skill-evidence"
    star_story = "star-story"
    metric_result = "metric-result"
    personal_highlight = "personal-highlight"


class EvidenceStatus(str, Enum):
    user_confirmed = "user-confirmed"
    archived = "archived"


class EvidenceCandidateStatus(str, Enum):
    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"


class JobOpportunityIn(BaseModel):
    company: str = Field(min_length=1, max_length=120)
    role: str = Field(min_length=1, max_length=160)
    source_url: Optional[HttpUrl] = None
    description: str = Field(min_length=40)


class JobOpportunity(JobOpportunityIn):
    id: str = Field(default_factory=new_id)
    analysis_id: Optional[str] = None
    analysis_stale: bool = True
    status: JobStatus = JobStatus.active
    archived_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class JobStatusAction(BaseModel):
    status: JobStatus


class JobAnalysis(BaseModel):
    id: str = Field(default_factory=new_id)
    job_id: str
    requirements: List[str]
    responsibilities: List[str]
    required_skills: List[str]
    preferred_skills: List[str]
    seniority_signals: List[str]
    keywords: List[str]
    source: str = "rules"
    ai_call_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FitAssessment(BaseModel):
    job_id: str
    resume_id: str
    score: int = Field(ge=0, le=100)
    matched_skills: List[str]
    missing_skills: List[str]
    relevant_sections: List[str]
    recommendations: List[str]


class MatchReportIn(BaseModel):
    job_id: str
    resume_id: str


class MatchEvidence(BaseModel):
    job_requirement: str
    resume_section: str
    excerpt: str


class RewritePriority(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class RewritePlanItem(BaseModel):
    target_section: str
    original: str
    proposed: str
    rationale: str
    job_requirement: str
    priority: RewritePriority = RewritePriority.medium


class MatchReport(BaseModel):
    id: str = Field(default_factory=new_id)
    job_id: str
    resume_id: str
    resume_version_id: Optional[str] = None
    score: int = Field(ge=0, le=100)
    matched_requirements: List[str]
    missing_requirements: List[str]
    evidence: List[MatchEvidence]
    risks: List[str]
    rewrite_plan: List[RewritePlanItem]
    source: MatchReportSource = MatchReportSource.rules
    generation_status: GenerationStatus = GenerationStatus.completed
    provider: Optional[str] = None
    model: Optional[str] = None
    fallback_reason: Optional[str] = None
    ai_call_id: Optional[str] = None
    source_report_id: Optional[str] = None
    retry_count: int = 0
    status: MatchReportStatus = MatchReportStatus.active
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AiEngineConfig(BaseModel):
    app_env: str = "local"
    provider: str = "openai"
    model: str = "gpt-4.1-mini"
    api_key: Optional[str] = None
    base_url: str = "https://api.openai.com/v1"
    timeout_seconds: float = 20
    retry_count: int = 1
    output_mode: str = "fallback"
    fallback_enabled: bool = True
    enable_thinking: bool = False

    @field_validator("output_mode")
    @classmethod
    def validate_output_mode(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {"strict", "fallback"}:
            raise ValueError("output_mode must be strict or fallback")
        return normalized


class AiCallRecord(BaseModel):
    id: str = Field(default_factory=new_id)
    purpose: str = "match-report"
    provider: str = "rules"
    model: Optional[str] = None
    status: AiCallStatus = AiCallStatus.completed
    duration_ms: int = 0
    first_event_ms: Optional[int] = None
    cache_hit: bool = False
    cache_status: Optional[str] = None
    streaming_enabled: bool = False
    stage: str = "completed"
    error_message: Optional[str] = None
    input_summary: str = ""
    output_summary: str = ""
    related_report_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AiRuntimeEvent(BaseModel):
    run_id: str
    event_type: str
    stage: str
    message: str
    elapsed_ms: int = 0
    delta: Optional[str] = None


class AiCacheClearSummary(BaseModel):
    deleted: int = 0
    namespace: str = "careerpilot:ai"


class RouteMetadata(BaseModel):
    tab: str
    anchor: str
    params: Dict[str, Any] = Field(default_factory=dict)


class TargetEntity(BaseModel):
    type: str
    id: str


class NextAction(BaseModel):
    id: str
    priority: int
    type: str
    title: str
    description: str
    target_entity: TargetEntity
    route: RouteMetadata


class AiTaskEvent(BaseModel):
    task_id: str
    event_id: str = ""
    event_type: str = "task"
    status: Optional[AiTaskStatus] = None
    stage: str = ""
    message: str = ""
    delta: Optional[str] = None
    progress: Optional[int] = Field(default=None, ge=0, le=100)
    latency_ms: Optional[int] = Field(default=None, ge=0)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AiTask(BaseModel):
    id: str = Field(default_factory=new_id)
    task_type: AiTaskType
    status: AiTaskStatus = AiTaskStatus.queued
    input_context: Dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str
    summary: str = ""
    requester_id: Optional[str] = None
    session_id: Optional[str] = None
    provider: str = "openai"
    model: Optional[str] = None
    schema_version: str = "v1"
    result_ref: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    latency: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    retry_of_task_id: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 1
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    heartbeat_at: Optional[datetime] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @computed_field
    @property
    def can_cancel(self) -> bool:
        return self.status in {AiTaskStatus.queued, AiTaskStatus.running}


class AiTaskDetail(AiTask):
    route: Optional[RouteMetadata] = None


class AiTaskCreateIn(BaseModel):
    task_type: AiTaskType
    input_context: Dict[str, Any] = Field(default_factory=dict)
    summary: str = ""
    requester_id: Optional[str] = None
    session_id: Optional[str] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    schema_version: str = "v1"


class AiTaskCreateResponse(BaseModel):
    task_id: str
    status: AiTaskStatus
    deduped: bool = False


class AiTaskRetryResponse(BaseModel):
    task_id: str
    status: AiTaskStatus


class BasicInfo(BaseModel):
    name: str = Field(min_length=1)
    role: str = Field(min_length=1)
    email: str = ""
    phone: str = ""
    location: str = ""
    links: List[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    school: str = ""
    degree: str = ""
    major: str = ""
    start_date: str = ""
    end_date: str = ""


class ExperienceItem(BaseModel):
    company: str = ""
    role: str = ""
    start_date: str = ""
    end_date: str = ""
    bullets: List[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    name: str = ""
    role: str = ""
    start_date: str = ""
    end_date: str = ""
    bullets: List[str] = Field(default_factory=list)


class ResumeContent(BaseModel):
    basic: BasicInfo
    summary: str = ""
    education: List[EducationItem] = Field(default_factory=list)
    experience: List[ExperienceItem] = Field(default_factory=list)
    projects: List[ProjectItem] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)

    @field_validator("skills")
    @classmethod
    def trim_skills(cls, value: List[str]) -> List[str]:
        return [item.strip() for item in value if item.strip()]


class TemplateSettings(BaseModel):
    template: str = "modern"
    density: str = "standard"
    accent_color: str = "#146c94"


class ResumeIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    content: ResumeContent
    template_settings: TemplateSettings = Field(default_factory=TemplateSettings)


class Resume(ResumeIn):
    id: str = Field(default_factory=new_id)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ResumeVersionIn(BaseModel):
    resume_id: str
    target_job_id: Optional[str] = None
    title: str = Field(min_length=1, max_length=160)
    content: ResumeContent
    template_settings: TemplateSettings = Field(default_factory=TemplateSettings)


class ResumeVersion(ResumeVersionIn):
    id: str = Field(default_factory=new_id)
    export_status: Optional[ExportStatus] = None
    parent_version_id: Optional[str] = None
    source: str = "manual"
    status: ResumeVersionStatus = ResumeVersionStatus.active
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RenameVersionIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)


class CleanupGeneratedRecordsIn(BaseModel):
    dry_run: bool = True


class CleanupGeneratedRecordsSummary(BaseModel):
    dry_run: bool = True
    untraceable_suggestions: int = 0
    degraded_match_reports: int = 0
    degraded_strategy_reports: int = 0
    degraded_job_priority_scores: int = 0
    degraded_interview_prep_packs: int = 0
    total: int = 0


class AiSuggestionIn(BaseModel):
    resume_version_id: str
    target_job_id: Optional[str] = None
    prompt_intent: str = "job-tailoring"


class AiSuggestion(BaseModel):
    id: str = Field(default_factory=new_id)
    resume_version_id: str
    target_job_id: Optional[str] = None
    ai_call_id: Optional[str] = None
    source_section: str
    original: str
    proposed: str
    rationale: str
    status: SuggestionStatus = SuggestionStatus.pending
    prompt_intent: str = "job-tailoring"
    evidence_item_ids: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CareerStrategyReportIn(BaseModel):
    trigger: str = "manual"


class CareerStrategyReport(BaseModel):
    id: str = Field(default_factory=new_id)
    direction_analysis: str
    resume_gaps: List[str] = Field(default_factory=list)
    application_strategy: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    next_actions: List[str] = Field(default_factory=list)
    source: str = "ai"
    generation_status: GenerationStatus = GenerationStatus.completed
    provider: Optional[str] = None
    model: Optional[str] = None
    fallback_reason: Optional[str] = None
    ai_call_id: Optional[str] = None
    evidence_item_ids: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class JobPriorityScoreIn(BaseModel):
    include_archived: bool = False


class JobPriorityScore(BaseModel):
    id: str = Field(default_factory=new_id)
    job_id: str
    company: str = ""
    role: str = ""
    priority_bucket: str
    score: int = Field(ge=0, le=100)
    reason: str
    blocking_gaps: List[str] = Field(default_factory=list)
    recommended_next_action: str
    source: str = "ai"
    generation_status: GenerationStatus = GenerationStatus.completed
    provider: Optional[str] = None
    model: Optional[str] = None
    fallback_reason: Optional[str] = None
    ai_call_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class InterviewPrepPackIn(BaseModel):
    job_id: str
    resume_version_id: str


class InterviewPrepPack(BaseModel):
    id: str = Field(default_factory=new_id)
    job_id: str
    resume_version_id: str
    technical_questions: List[str] = Field(default_factory=list)
    project_deep_dive_questions: List[str] = Field(default_factory=list)
    behavioral_questions: List[str] = Field(default_factory=list)
    self_introduction_outline: List[str] = Field(default_factory=list)
    interviewer_questions: List[str] = Field(default_factory=list)
    weak_point_defense_notes: List[str] = Field(default_factory=list)
    source: str = "ai"
    generation_status: GenerationStatus = GenerationStatus.completed
    provider: Optional[str] = None
    model: Optional[str] = None
    fallback_reason: Optional[str] = None
    ai_call_id: Optional[str] = None
    evidence_item_ids: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EvidenceItemIn(BaseModel):
    evidence_type: EvidenceType
    title: str = Field(min_length=1, max_length=160)
    content: str = Field(min_length=1)
    tags: List[str] = Field(default_factory=list)
    related_skills: List[str] = Field(default_factory=list)
    source_type: str = Field(default="manual", min_length=1, max_length=80)
    source_id: Optional[str] = None
    verification_status: EvidenceStatus = EvidenceStatus.user_confirmed
    situation: str = ""
    task: str = ""
    action: str = ""
    result: str = ""

    @field_validator("tags", "related_skills")
    @classmethod
    def trim_values(cls, value: List[str]) -> List[str]:
        return [item.strip() for item in value if item.strip()]


class EvidenceItem(EvidenceItemIn):
    id: str = Field(default_factory=new_id)
    source_candidate_id: Optional[str] = None
    usage_count: int = 0
    archived_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class EvidenceCandidate(BaseModel):
    id: str = Field(default_factory=new_id)
    source_type: str = Field(min_length=1, max_length=80)
    source_id: Optional[str] = None
    proposed_type: EvidenceType
    title: str = Field(min_length=1, max_length=160)
    content: str = Field(min_length=1)
    tags: List[str] = Field(default_factory=list)
    related_skills: List[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    ai_call_id: str
    status: EvidenceCandidateStatus = EvidenceCandidateStatus.pending
    evidence_item_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class EvidenceCandidateAction(BaseModel):
    evidence_type: Optional[EvidenceType] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    content: Optional[str] = Field(default=None, min_length=1)
    tags: Optional[List[str]] = None
    related_skills: Optional[List[str]] = None


class EvidenceUsage(BaseModel):
    id: str = Field(default_factory=new_id)
    evidence_item_id: str
    target_type: str = Field(min_length=1, max_length=80)
    target_id: str = Field(min_length=1)
    purpose: str = Field(min_length=1, max_length=120)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SuggestionAction(BaseModel):
    action: SuggestionStatus

    @field_validator("action")
    @classmethod
    def allowed_action(cls, value: SuggestionStatus) -> SuggestionStatus:
        if value not in {SuggestionStatus.accepted, SuggestionStatus.rejected, SuggestionStatus.superseded}:
            raise ValueError("action must be accepted, rejected, or superseded")
        return value


class PdfExport(BaseModel):
    id: str = Field(default_factory=new_id)
    resume_version_id: str
    status: ExportStatus = ExportStatus.pending
    file_path: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ApplicationIn(BaseModel):
    job_id: str
    status: ApplicationStatus = ApplicationStatus.saved
    resume_version_id: Optional[str] = None
    pdf_export_id: Optional[str] = None
    notes: str = ""
    follow_up_date: Optional[date] = None
    interview_prep: List[str] = Field(default_factory=list)


class Application(ApplicationIn):
    id: str = Field(default_factory=new_id)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ApplicationEventIn(BaseModel):
    event_type: ApplicationEventType
    title: str = Field(min_length=1, max_length=160)
    detail: str = ""
    due_date: Optional[date] = None


class ApplicationEvent(ApplicationEventIn):
    id: str = Field(default_factory=new_id)
    application_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DashboardSummary(BaseModel):
    upcoming_followups: List[Application]
    action_required: List[Application]
    totals: Dict[str, int]
    funnel: Dict[str, int] = Field(default_factory=dict)
    recent_activity: List[Dict[str, Any]] = Field(default_factory=list)
    assets: Dict[str, int] = Field(default_factory=dict)
    trends: Dict[str, Any] = Field(default_factory=dict)


class JobWorkflowState(BaseModel):
    job_id: str
    company: str
    role: str
    status: JobStatus
    analysis_state: Dict[str, Any] = Field(default_factory=dict)
    match_report_state: Dict[str, Any] = Field(default_factory=dict)
    tailored_resume_state: Dict[str, Any] = Field(default_factory=dict)
    application_state: Dict[str, Any] = Field(default_factory=dict)
    follow_up_state: Dict[str, Any] = Field(default_factory=dict)
    next_action: Optional[NextAction] = None


class WorkflowOverview(BaseModel):
    totals: Dict[str, int]
    next_actions: List[NextAction] = Field(default_factory=list)
    job_workflows: List[JobWorkflowState] = Field(default_factory=list)
    empty_state: Optional[Dict[str, Any]] = None


class ApiErrorDetail(BaseModel):
    code: str
    message: str
    detail: Optional[Any] = None
    retryable: bool = False
    field_errors: List[Dict[str, Any]] = Field(default_factory=list)


class ApiErrorEnvelope(BaseModel):
    error: ApiErrorDetail


class ApiState(BaseModel):
    jobs: List[JobOpportunity] = Field(default_factory=list)
    analyses: List[JobAnalysis] = Field(default_factory=list)
    match_reports: List[MatchReport] = Field(default_factory=list)
    ai_call_records: List[AiCallRecord] = Field(default_factory=list)
    ai_tasks: List[AiTask] = Field(default_factory=list)
    resumes: List[Resume] = Field(default_factory=list)
    versions: List[ResumeVersion] = Field(default_factory=list)
    suggestions: List[AiSuggestion] = Field(default_factory=list)
    strategy_reports: List[CareerStrategyReport] = Field(default_factory=list)
    job_priority_scores: List[JobPriorityScore] = Field(default_factory=list)
    interview_prep_packs: List[InterviewPrepPack] = Field(default_factory=list)
    evidence_items: List[EvidenceItem] = Field(default_factory=list)
    evidence_candidates: List[EvidenceCandidate] = Field(default_factory=list)
    evidence_usages: List[EvidenceUsage] = Field(default_factory=list)
    exports: List[PdfExport] = Field(default_factory=list)
    applications: List[Application] = Field(default_factory=list)
    application_events: List[ApplicationEvent] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
