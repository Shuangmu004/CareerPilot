import os
from pathlib import Path
from unittest.mock import patch

import pytest

from backend.app.ai_engine import _env, _load_dotenv
from backend.app.runtime_config import runtime_config_status
from backend.app.schemas import (
    ApiState,
    CareerStrategyReport,
    EvidenceCandidate,
    EvidenceItem,
    EvidenceUsage,
    InterviewPrepPack,
    JobOpportunity,
    JobPriorityScore,
)
from backend.app.seed import seed_if_empty
from backend.app.store import JsonStore, choose_store


ROOT = Path(__file__).resolve().parents[1]


def configured_database_url() -> str:
    dotenv = _load_dotenv(ROOT / ".env")
    return (
        os.getenv("TEST_DATABASE_URL")
        or _env("TEST_DATABASE_URL", dotenv)
        or os.getenv("DATABASE_URL")
        or _env("DATABASE_URL", dotenv)
        or ""
    )


def exercise_store_contract(store):
    state = ApiState()
    job = JobOpportunity(
        company="Acme",
        role="AI Engineer",
        source_url=None,
        description="负责构建 AI Web 应用，要求熟悉 Python、FastAPI、React、PostgreSQL 和测试。",
    )
    state.jobs.append(job)
    report = CareerStrategyReport(
        direction_analysis="聚焦 AI 应用开发岗位",
        resume_gaps=["补充真实项目指标"],
        application_strategy=["优先投递匹配度高的岗位"],
        risks=["投递方向过宽"],
        next_actions=["刷新目标岗位列表"],
        source="ai",
    )
    priority = JobPriorityScore(
        job_id=job.id,
        company=job.company,
        role=job.role,
        priority_bucket="优先投递",
        score=86,
        reason="岗位要求与当前简历项目高度相关",
        blocking_gaps=[],
        recommended_next_action="生成定制版简历",
        source="ai",
    )
    prep = InterviewPrepPack(
        job_id=job.id,
        resume_version_id="version-1",
        technical_questions=["如何设计 FastAPI 服务？"],
        project_deep_dive_questions=["介绍 AI 求职助手架构"],
        behavioral_questions=["一次推动项目落地的经历"],
        self_introduction_outline=["背景", "项目", "匹配点"],
        interviewer_questions=["团队如何使用 AI 工具？"],
        weak_point_defense_notes=["承认短板并给出补足计划"],
        source="ai",
    )
    state.strategy_reports.append(report)
    state.job_priority_scores.append(priority)
    state.interview_prep_packs.append(prep)
    evidence = EvidenceItem(
        evidence_type="project-evidence",
        title="CareerPilot 证据库",
        content="实现 AI 求职助手的证据库，用用户确认素材约束后续 AI 输出。",
        tags=["ai-web"],
        related_skills=["Python", "React"],
        source_type="manual",
        verification_status="user-confirmed",
    )
    candidate = EvidenceCandidate(
        source_type="resume",
        source_id="resume-1",
        proposed_type="project-evidence",
        title="候选素材",
        content="从真实简历中抽取出的待确认项目素材。",
        tags=["候选"],
        related_skills=["FastAPI"],
        confidence=0.82,
        ai_call_id="call-1",
    )
    usage = EvidenceUsage(
        evidence_item_id=evidence.id,
        target_type="career-strategy-report",
        target_id=report.id,
        purpose="strategy-grounding",
    )
    state.evidence_items.append(evidence)
    state.evidence_candidates.append(candidate)
    state.evidence_usages.append(usage)

    store.save(state)
    assert store.load().jobs[0].id == job.id
    assert store.load().strategy_reports[0].id == report.id
    assert store.load().job_priority_scores[0].id == priority.id
    assert store.load().interview_prep_packs[0].id == prep.id
    assert store.load().evidence_items[0].id == evidence.id
    assert store.load().evidence_candidates[0].id == candidate.id
    assert store.load().evidence_usages[0].id == usage.id
    assert store.get_item("jobs", job.id).company == "Acme"
    assert store.get_item("evidence_items", evidence.id).title == "CareerPilot 证据库"

    updated = job.model_copy(update={"company": "Nova"})
    store.upsert_item("jobs", updated)
    assert store.get_item("jobs", job.id).company == "Nova"

    store.update_item("jobs", job.id, lambda item: item.model_copy(update={"role": "Staff AI Engineer"}))
    assert store.get_item("jobs", job.id).role == "Staff AI Engineer"

    assert store.delete_item("jobs", job.id) is True
    assert store.get_item("jobs", job.id) is None
    assert store.delete_item("jobs", job.id) is False


def test_json_store_contract(tmp_path):
    exercise_store_contract(JsonStore(tmp_path / "careerpilot.json"))


def test_choose_store_uses_json_fallback_without_database_url(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("CAREERPILOT_STORE", "postgres")
    store = choose_store(tmp_path / "fallback.json")

    assert isinstance(store, JsonStore)
    seed_if_empty(store)
    assert store.load().jobs


def test_choose_store_rejects_json_fallback_in_production(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CAREERPILOT_STORE", "postgres")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="Postgres"):
        choose_store(tmp_path / "fallback.json")


def test_choose_store_requires_relational_postgres_in_production(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CAREERPILOT_STORE", "postgres")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:secret@127.0.0.1:1/careerpilot")

    with pytest.raises(RuntimeError, match="relational|Postgres"):
        choose_store(tmp_path / "fallback.json")


def test_relational_schema_defines_required_tables_and_indexes():
    from backend.app.postgres_relational_store import REQUIRED_INDEXES, REQUIRED_TABLES

    expected_tables = {
        "careerpilot_jobs",
        "careerpilot_job_analyses",
        "careerpilot_resumes",
        "careerpilot_resume_versions",
        "careerpilot_applications",
        "careerpilot_application_events",
        "careerpilot_match_reports",
        "careerpilot_ai_suggestions",
        "careerpilot_strategy_reports",
        "careerpilot_job_priority_scores",
        "careerpilot_interview_prep_packs",
        "careerpilot_evidence_items",
        "careerpilot_evidence_candidates",
        "careerpilot_evidence_usages",
        "careerpilot_pdf_exports",
        "careerpilot_ai_call_records",
        "careerpilot_ai_tasks",
    }

    assert expected_tables.issubset(set(REQUIRED_TABLES))
    joined_indexes = " ".join(REQUIRED_INDEXES)
    for field in ["job_id", "resume_id", "application_id", "task_type", "idempotency_key", "status", "source", "provider", "model", "created_at"]:
        assert field in joined_indexes


def test_json_store_round_trips_ai_tasks(tmp_path):
    from backend.app.schemas import AiTask, AiTaskStatus, AiTaskType

    store = JsonStore(tmp_path / "careerpilot.json")
    task = AiTask(
        task_type=AiTaskType.match_report,
        status=AiTaskStatus.queued,
        input_context={"job_id": "job-1", "resume_id": "resume-1"},
        idempotency_key="match-report:test",
        summary="生成匹配报告",
    )

    store.upsert_item("ai_tasks", task)
    loaded = store.get_item("ai_tasks", task.id)
    assert loaded.task_type == AiTaskType.match_report

    updated = store.update_item("ai_tasks", task.id, lambda item: item.model_copy(update={"status": AiTaskStatus.running}))
    assert updated.status == AiTaskStatus.running
    assert store.delete_item("ai_tasks", task.id) is True


def test_json_store_retries_transient_tmp_write_permission_error(tmp_path):
    store = JsonStore(tmp_path / "careerpilot.json")
    original_write_text = Path.write_text
    attempts = {"count": 0}

    def flaky_write_text(path, *args, **kwargs):
        if path.name.endswith(".tmp") and attempts["count"] == 0:
            attempts["count"] += 1
            raise PermissionError("tmp file busy")
        return original_write_text(path, *args, **kwargs)

    state = ApiState()
    state.jobs.append(
        JobOpportunity(
            company="Retry",
            role="AI Engineer",
            description="Python FastAPI React Redis Postgres and AI workflow development responsibilities.",
        )
    )

    with patch.object(Path, "write_text", flaky_write_text):
        store.save(state)

    assert attempts["count"] == 1
    assert store.load().jobs[0].company == "Retry"


def test_relational_upsert_does_not_assign_updated_at_twice():
    from backend.app.postgres_relational_store import PostgresRelationalStore

    class CaptureConnection:
        def __init__(self):
            self.sql = ""

        def execute(self, sql, values=()):
            self.sql = sql

    store = PostgresRelationalStore("postgresql://user:secret@example.test/careerpilot")
    spec = next(item for item in store.specs if item.collection == "jobs")
    connection = CaptureConnection()
    job = JobOpportunity(
        company="Acme",
        role="AI Engineer",
        source_url=None,
        description="负责构建 AI Web 应用，要求熟悉 Python、FastAPI、React、PostgreSQL 和测试。",
    )

    store._upsert_with_connection(connection, spec, job)

    update_clause = connection.sql.split("DO UPDATE SET", 1)[1]
    assert update_clause.count("updated_at") == 1


def test_initialize_database_uses_relational_schema_by_default(monkeypatch):
    import backend.scripts.init_db as init_db

    initialized = {}

    class DummyStore:
        def __init__(self, database_url: str):
            initialized["database_url"] = database_url

        def initialize(self) -> None:
            initialized["called"] = True

    monkeypatch.setattr(init_db, "PostgresRelationalStore", DummyStore)

    init_db.initialize_database("postgresql://user:secret@example.test/careerpilot")

    assert initialized == {
        "database_url": "postgresql://user:secret@example.test/careerpilot",
        "called": True,
    }


def test_seed_if_empty_does_not_create_placeholder_data_in_production(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_ENV", "production")
    store = JsonStore(tmp_path / "empty.json")

    seed_if_empty(store)

    state = store.load()
    assert state.jobs == []
    assert state.resumes == []
    assert state.applications == []


def test_runtime_config_status_reports_store_mode(monkeypatch):
    monkeypatch.setenv("CAREERPILOT_STORE", "postgres")
    monkeypatch.setenv("DATABASE_URL", "postgresql://myuser:secret-password@117.72.105.142:5432/mydb")

    status = runtime_config_status()

    assert status["storage"]["mode"] == "postgres-relational"
    assert status["storage"]["postgres_enabled"] is True
    assert "secret-password" not in str(status)
    assert "postgresql://" not in str(status)


def test_postgres_store_contract_when_test_database_is_configured():
    database_url = configured_database_url()
    if not database_url:
        pytest.skip("DATABASE_URL/TEST_DATABASE_URL 未配置，跳过真实 Postgres 集成测试")

    from backend.app.postgres_store import PostgresStore

    store = PostgresStore(database_url, table_name="careerpilot_records_test")
    store.initialize()
    store.clear()
    exercise_store_contract(store)


def test_postgres_relational_store_contract_when_test_database_is_configured():
    database_url = configured_database_url()
    if not database_url:
        pytest.skip("DATABASE_URL/TEST_DATABASE_URL 未配置，跳过真实 Postgres relational 集成测试")

    from backend.app.postgres_relational_store import PostgresRelationalStore

    store = PostgresRelationalStore(database_url, table_prefix="careerpilot_test")
    store.initialize()
    store.clear()
    exercise_store_contract(store)


def test_postgres_store_connection_error_is_sanitized():
    from backend.app.postgres_store import PostgresStore

    store = PostgresStore("postgresql://myuser:secret-password@127.0.0.1:1/mydb")

    with pytest.raises(RuntimeError) as exc_info:
        store.initialize()

    assert "secret-password" not in str(exc_info.value)
    assert "postgresql://" not in str(exc_info.value)


def test_import_json_to_store_is_idempotent(tmp_path):
    from backend.scripts.import_json_to_postgres import import_json_to_store

    source = tmp_path / "source.json"
    target = JsonStore(tmp_path / "target.json")
    source_store = JsonStore(source)
    seed_if_empty(source_store)

    first = import_json_to_store(source, target)
    second = import_json_to_store(source, target)

    assert first["total"] == second["total"]
    assert len(target.load().jobs) == len(source_store.load().jobs)
    assert len(target.load().resumes) == len(source_store.load().resumes)


def test_import_json_to_postgres_uses_relational_store_by_default(monkeypatch, tmp_path):
    import backend.scripts.import_json_to_postgres as importer

    source = tmp_path / "source.json"
    source_store = JsonStore(source)
    source_store.upsert_item(
        "jobs",
        JobOpportunity(
            company="Import Test",
            role="AI Engineer",
            source_url=None,
            description="用于验证 JSON 导入 relational Postgres 的真实测试岗位描述，覆盖保存、校验和幂等导入路径。",
        ),
    )
    created = {}

    class DummyStore(JsonStore):
        def __init__(self, database_url: str):
            created["database_url"] = database_url
            super().__init__(tmp_path / "target.json")

        def initialize(self) -> None:
            created["initialized"] = True

    monkeypatch.setattr(importer, "PostgresRelationalStore", DummyStore)

    result = importer.import_json_to_postgres(source, "postgresql://user:secret@example.test/careerpilot")

    assert created == {
        "database_url": "postgresql://user:secret@example.test/careerpilot",
        "initialized": True,
    }
    assert result["total"] > 0


def test_repository_json_state_contains_no_placeholder_business_data():
    state = JsonStore(Path("backend/data/careerpilot.json")).load()

    assert state.jobs == []
    assert state.resumes == []
    assert state.match_reports == []
    assert state.exports == []
    assert state.strategy_reports == []
    assert state.job_priority_scores == []
    assert state.interview_prep_packs == []
    assert state.evidence_items == []
    assert state.evidence_candidates == []
    assert state.evidence_usages == []


def test_repository_exports_directory_contains_no_sample_exports():
    export_files = [path for path in Path("backend/exports").glob("*") if path.is_file()]

    assert export_files == []
