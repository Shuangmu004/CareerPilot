from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.ai_engine import load_ai_config
from backend.app.main import app, service
from backend.app.schemas import AiSuggestion, EvidenceItemIn


def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_backend_serves_packaged_frontend_index_when_dist_exists():
    client = TestClient(app)
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "CareerPilot" in response.text


def test_config_status_returns_infrastructure_without_secrets(monkeypatch):
    monkeypatch.setenv("APP_HOST", "localhost")
    monkeypatch.setenv("VITE_API_URL", "http://localhost:8080/api")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CAREERPILOT_STORE", "postgres")
    monkeypatch.setenv("POSTGRES_HOST", "117.72.105.142")
    monkeypatch.setenv("POSTGRES_PORT", "5432")
    monkeypatch.setenv("POSTGRES_USER", "myuser")
    monkeypatch.setenv("POSTGRES_DB", "mydb")
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret-password")
    monkeypatch.setenv("REDIS_URL", "redis://117.72.105.142:6379/0")
    monkeypatch.setenv("DASHSCOPE_API_KEY", "secret-ai-key")
    monkeypatch.setenv("AI_OUTPUT_MODE", "strict")

    client = TestClient(app)
    response = client.get("/api/config/status")

    assert response.status_code == 200
    body = response.json()
    assert body["app"]["host"] == "localhost"
    assert body["app"]["api_url"] == "http://localhost:8080/api"
    assert body["database"] == {
        "configured": True,
        "host": "117.72.105.142",
        "port": 5432,
        "database": "mydb",
        "user": "myuser",
    }
    assert body["redis"]["configured"] is True
    assert body["redis"]["host"] == "117.72.105.142"
    assert body["redis"]["port"] == 6379
    assert body["redis"]["database"] == 0
    assert body["redis"]["runtime"] == "redis"
    assert body["redis"]["uses"] == ["ai-cache", "ai-locks", "ai-rate-limit"]
    assert body["ai"]["output_mode"] == "strict"
    assert "production_readiness" in body
    readiness = body["production_readiness"]
    assert readiness["checks"]["postgres"]["ok"] is True
    assert readiness["checks"]["ai_provider"]["ok"] is True
    assert readiness["checks"]["ai_key"]["ok"] is True
    assert readiness["checks"]["ai_output_mode"]["ok"] is True
    serialized = response.text
    assert "secret-password" not in serialized
    assert "secret-ai-key" not in serialized
    assert "POSTGRES_PASSWORD" not in serialized


def test_config_status_reports_launch_readiness_details_without_secrets(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CAREERPILOT_STORE", "postgres")
    monkeypatch.setenv("DATABASE_URL", "postgresql://myuser:secret-password@117.72.105.142:5432/mydb")
    monkeypatch.setenv("AI_PROVIDER", "dashscope")
    monkeypatch.setenv("DASHSCOPE_API_KEY", "secret-ai-key")
    monkeypatch.setenv("AI_OUTPUT_MODE", "strict")
    monkeypatch.setenv("REDIS_URL", "redis://:secret-redis@117.72.105.142:6379/0")

    client = TestClient(app)
    response = client.get("/api/config/status")

    assert response.status_code == 200
    body = response.json()
    checks = body["production_readiness"]["checks"]
    assert checks["frontend_build"]["ok"] is True
    assert checks["static_assets"]["ok"] is True
    assert checks["export_directory"]["ok"] is True
    assert body["frontend"]["index_exists"] is True
    assert body["exports"]["writable"] is True
    serialized = response.text
    assert "secret-password" not in serialized
    assert "secret-ai-key" not in serialized
    assert "secret-redis" not in serialized
    assert "postgresql://" not in serialized


def test_config_health_reports_export_directory_and_sanitized_dependency_errors(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://myuser:secret-password@127.0.0.1:1/mydb")
    monkeypatch.setenv("REDIS_URL", "redis://:secret-redis@127.0.0.1:1/0")

    client = TestClient(app)
    response = client.get("/api/config/health")

    assert response.status_code == 200
    body = response.json()
    assert "exports" in body
    assert body["exports"]["configured"] is True
    assert body["exports"]["status"] in {"ok", "degraded"}
    serialized = response.text
    assert "secret-password" not in serialized
    assert "secret-redis" not in serialized
    assert "postgresql://" not in serialized


def test_ai_runtime_status_cache_and_sse_contract():
    service.ai_config = load_ai_config({"provider": "mock", "model": "mock-runtime-api", "output_mode": "strict"})
    client = TestClient(app)

    status_response = client.get("/api/ai/runtime-status")
    assert status_response.status_code == 200
    status = status_response.json()
    assert "recent_calls" in status
    assert "cache" in status
    assert "streaming" in status
    assert "enabled" in status["cache"]
    assert "ttl_seconds" in status["cache"]

    clear_response = client.delete("/api/ai/cache")
    assert clear_response.status_code == 200
    assert clear_response.json()["deleted"] >= 0

    stream_response = client.post("/api/strategy-reports/stream")
    assert stream_response.status_code == 200
    assert "text/event-stream" in stream_response.headers["content-type"]
    body = stream_response.text
    for event_type in ["started", "calling_model", "streaming", "validating_output", "saving_result", "saved"]:
        assert f'"event_type":"{event_type}"' in body
    assert '"run_id"' in body
    assert '"elapsed_ms"' in body


def test_ai_streaming_failure_sends_error_without_saving_strategy_report():
    service.ai_config = load_ai_config({"provider": "mock-invalid", "model": "mock-invalid", "output_mode": "strict"})
    client = TestClient(app)
    before = len(client.get("/api/strategy-reports").json())

    response = client.post("/api/strategy-reports/stream")

    assert response.status_code == 200
    assert '"event_type":"error"' in response.text
    assert len(client.get("/api/strategy-reports").json()) == before


def test_cors_allows_packaged_localhost_origin():
    client = TestClient(app)
    response = client.options(
        "/api/config/status",
        headers={
            "Origin": "http://localhost:8080",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:8080"


def test_jobs_endpoint_returns_seed_data():
    client = TestClient(app)
    response = client.get("/api/jobs")

    assert response.status_code == 200
    assert response.json()


def test_jd_to_resume_version_to_suggestion_flow():
    service.ai_config = load_ai_config({"provider": "mock", "model": "mock-suggestion-flow", "output_mode": "strict"})
    client = TestClient(app)
    job = client.get("/api/jobs").json()[0]
    resume = client.get("/api/resumes").json()[0]

    analysis_response = client.post(f"/api/jobs/{job['id']}/analyze")
    assert analysis_response.status_code == 200

    fit_response = client.get(f"/api/jobs/{job['id']}/fit/{resume['id']}")
    assert fit_response.status_code == 200
    assert "score" in fit_response.json()

    version_response = client.post(
        "/api/resume-versions",
        json={
            "resume_id": resume["id"],
            "target_job_id": job["id"],
            "title": "测试定制版",
            "content": resume["content"],
            "template_settings": resume["template_settings"],
        },
    )
    assert version_response.status_code == 200
    version = version_response.json()

    suggestion_response = client.post(
        "/api/suggestions",
        json={
            "resume_version_id": version["id"],
            "target_job_id": job["id"],
            "prompt_intent": "job-tailoring",
        },
    )
    assert suggestion_response.status_code == 200
    suggestion = suggestion_response.json()[0]

    action_response = client.patch(
        f"/api/suggestions/{suggestion['id']}",
        json={"action": "accepted"},
    )
    assert action_response.status_code == 200
    assert action_response.json()["status"] == "accepted"


def test_match_report_to_tailored_resume_version_flow():
    client = TestClient(app)
    job = client.get("/api/jobs").json()[0]
    resume = client.get("/api/resumes").json()[0]

    report_response = client.post(
        "/api/match-reports",
        json={"job_id": job["id"], "resume_id": resume["id"]},
    )
    assert report_response.status_code == 200
    report = report_response.json()
    assert report["score"] >= 0
    assert report["evidence"]
    assert report["rewrite_plan"]
    assert report["source"] in {"ai", "rules"}
    assert report["generation_status"] in {"completed", "fallback"}
    assert "fallback_reason" in report
    assert "ai_call_id" in report

    list_response = client.get("/api/match-reports")
    assert list_response.status_code == 200
    assert any(item["id"] == report["id"] for item in list_response.json())

    detail_response = client.get(f"/api/match-reports/{report['id']}")
    assert detail_response.status_code == 200
    assert detail_response.json()["id"] == report["id"]

    version_response = client.post(f"/api/match-reports/{report['id']}/tailored-version")
    assert version_response.status_code == 200
    version = version_response.json()
    assert version["target_job_id"] == job["id"]
    assert version["resume_id"] == resume["id"]

    exports_response = client.get("/api/pdf-exports")
    assert exports_response.status_code == 200


def test_application_status_update():
    client = TestClient(app)
    application = client.get("/api/applications").json()[0]

    response = client.put(
        f"/api/applications/{application['id']}",
        json={
            **application,
            "status": "applied",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "applied"


def test_existing_workflow_crud_completion_api_contract(tmp_path):
    service.ai_config = load_ai_config({"provider": "mock", "model": "mock-crud-v1", "output_mode": "strict"})
    client = TestClient(app)
    base_resume = client.get("/api/resumes").json()[0]
    job = client.get("/api/jobs").json()[0]

    create_resume = client.post(
        "/api/resumes",
        json={
            "title": "可删除简历",
            "content": base_resume["content"],
            "template_settings": base_resume["template_settings"],
        },
    )
    assert create_resume.status_code == 200
    deletable_resume = create_resume.json()
    delete_resume = client.delete(f"/api/resumes/{deletable_resume['id']}")
    assert delete_resume.status_code == 200
    assert delete_resume.json()["deleted"] is True

    protected_resume = client.post(
        "/api/resumes",
        json={
            "title": "有关联简历",
            "content": base_resume["content"],
            "template_settings": base_resume["template_settings"],
        },
    ).json()
    version_response = client.post(
        "/api/resume-versions",
        json={
            "resume_id": protected_resume["id"],
            "target_job_id": job["id"],
            "title": "待更新版本",
            "content": protected_resume["content"],
            "template_settings": protected_resume["template_settings"],
        },
    )
    assert version_response.status_code == 200
    version = version_response.json()
    blocked_delete = client.delete(f"/api/resumes/{protected_resume['id']}")
    assert blocked_delete.status_code == 400
    assert "关联" in blocked_delete.json()["detail"]

    updated_content = {**version["content"], "summary": "更新后的简历版本摘要"}
    update_version = client.put(
        f"/api/resume-versions/{version['id']}",
        json={
            "resume_id": protected_resume["id"],
            "target_job_id": job["id"],
            "title": "已更新版本",
            "content": updated_content,
            "template_settings": version["template_settings"],
        },
    )
    assert update_version.status_code == 200
    assert update_version.json()["title"] == "已更新版本"
    assert update_version.json()["content"]["summary"] == "更新后的简历版本摘要"

    suggestions = client.post(
        "/api/suggestions",
        json={
            "resume_version_id": version["id"],
            "target_job_id": job["id"],
            "prompt_intent": "job-tailoring",
        },
    )
    assert suggestions.status_code == 200
    suggestion = suggestions.json()[0]
    assert suggestion["ai_call_id"]
    filtered = client.get("/api/suggestions", params={"resume_version_id": version["id"]})
    assert filtered.status_code == 200
    assert all(item["resume_version_id"] == version["id"] for item in filtered.json())
    delete_suggestion = client.delete(f"/api/suggestions/{suggestion['id']}")
    assert delete_suggestion.status_code == 200
    assert delete_suggestion.json()["deleted"] is True

    item_response = client.post(
        "/api/evidence-items",
        json={
            "evidence_type": "project-evidence",
            "title": "CRUD 素材",
            "content": "用于验证素材恢复和删除接口。",
            "tags": ["crud"],
            "related_skills": ["Python"],
            "source_type": "manual",
        },
    )
    assert item_response.status_code == 200
    evidence = item_response.json()
    assert client.post(f"/api/evidence-items/{evidence['id']}/archive").status_code == 200
    restore_evidence = client.post(f"/api/evidence-items/{evidence['id']}/restore")
    assert restore_evidence.status_code == 200
    assert restore_evidence.json()["archived_at"] is None
    delete_evidence = client.delete(f"/api/evidence-items/{evidence['id']}")
    assert delete_evidence.status_code == 200
    assert delete_evidence.json()["deleted"] is True

    application = client.post(
        "/api/applications",
        json={
            "job_id": job["id"],
            "status": "saved",
            "resume_version_id": version["id"],
            "pdf_export_id": None,
            "notes": "CRUD 投递",
            "follow_up_date": None,
            "interview_prep": [],
        },
    ).json()
    detail = client.get(f"/api/applications/{application['id']}")
    assert detail.status_code == 200
    event = client.post(
        f"/api/applications/{application['id']}/events",
        json={"event_type": "note", "title": "初始事件", "detail": "待更新", "due_date": None},
    ).json()
    event_detail = client.get(f"/api/application-events/{event['id']}")
    assert event_detail.status_code == 200
    update_event = client.put(
        f"/api/application-events/{event['id']}",
        json={"event_type": "follow-up", "title": "更新事件", "detail": "已更新", "due_date": None},
    )
    assert update_event.status_code == 200
    assert update_event.json()["title"] == "更新事件"
    delete_application = client.delete(f"/api/applications/{application['id']}")
    assert delete_application.status_code == 200
    assert delete_application.json()["deleted"] is True
    assert client.get(f"/api/application-events/{event['id']}").status_code == 404

    export_response = client.post(f"/api/resume-versions/{version['id']}/export")
    assert export_response.status_code == 200
    export_record = export_response.json()
    delete_export = client.delete(f"/api/pdf-exports/{export_record['id']}")
    assert delete_export.status_code == 200
    assert delete_export.json()["deleted"] is True


def test_ai_cleanup_api_removes_untraceable_generated_records_without_business_data():
    client = TestClient(app)
    before = {
        "jobs": len(client.get("/api/jobs").json()),
        "resumes": len(client.get("/api/resumes").json()),
        "applications": len(client.get("/api/applications").json()),
    }
    resume = client.get("/api/resumes").json()[0]
    version = client.post(
        "/api/resume-versions",
        json={
            "resume_id": resume["id"],
            "target_job_id": None,
            "title": "历史污染测试版本",
            "content": resume["content"],
            "template_settings": resume["template_settings"],
        },
    ).json()
    state = service.store.load()
    state.suggestions.append(
        AiSuggestion(
            resume_version_id=version["id"],
            target_job_id=None,
            source_section="summary",
            original="旧建议",
            proposed="旧规则建议",
            rationale="历史规则生成",
        )
    )
    service.store.save(state)

    dry_run = client.post("/api/generated-records/cleanup", json={"dry_run": True})
    assert dry_run.status_code == 200
    assert dry_run.json()["untraceable_suggestions"] >= 1
    assert any(item["ai_call_id"] is None for item in client.get("/api/suggestions", params={"include_untraceable": "true"}).json())

    cleanup = client.post("/api/generated-records/cleanup", json={"dry_run": False})
    assert cleanup.status_code == 200
    assert cleanup.json()["untraceable_suggestions"] >= 1
    assert all(item["ai_call_id"] for item in client.get("/api/suggestions").json())
    after = {
        "jobs": len(client.get("/api/jobs").json()),
        "resumes": len(client.get("/api/resumes").json()),
        "applications": len(client.get("/api/applications").json()),
    }
    assert after == before


def test_strategy_copilot_api_flow():
    service.ai_config = load_ai_config({"provider": "mock", "model": "mock-test-v1", "output_mode": "fallback"})
    client = TestClient(app)
    job = client.get("/api/jobs").json()[0]
    resume = client.get("/api/resumes").json()[0]
    version_response = client.post(
        "/api/resume-versions",
        json={
            "resume_id": resume["id"],
            "target_job_id": job["id"],
            "title": "策略测试版本",
            "content": resume["content"],
            "template_settings": resume["template_settings"],
        },
    )
    version = version_response.json()

    strategy_response = client.post("/api/strategy-reports")
    assert strategy_response.status_code == 200
    strategy = strategy_response.json()
    assert strategy["direction_analysis"]
    assert strategy["generation_status"] == "completed"
    assert "api_key" not in strategy_response.text.lower()

    strategy_list = client.get("/api/strategy-reports")
    assert strategy_list.status_code == 200
    assert any(item["id"] == strategy["id"] for item in strategy_list.json())
    assert client.get(f"/api/strategy-reports/{strategy['id']}").status_code == 200

    scores_response = client.post("/api/job-priority-scores")
    assert scores_response.status_code == 200
    scores = scores_response.json()
    assert scores
    assert scores[0]["priority_bucket"] in {"优先投递", "改简历后投递", "暂不建议投递"}
    latest_scores = client.get("/api/job-priority-scores")
    assert latest_scores.status_code == 200
    assert latest_scores.json()[0]["company"]

    prep_response = client.post(
        "/api/interview-prep-packs",
        json={"job_id": job["id"], "resume_version_id": version["id"]},
    )
    assert prep_response.status_code == 200
    prep = prep_response.json()
    assert prep["technical_questions"]
    assert prep["job_id"] == job["id"]
    assert client.get("/api/interview-prep-packs", params={"job_id": job["id"]}).status_code == 200
    assert client.get(f"/api/interview-prep-packs/{prep['id']}").status_code == 200


def test_strategy_copilot_api_returns_404_for_invalid_targets():
    service.ai_config = load_ai_config({"provider": "mock", "model": "mock-test-v1", "output_mode": "fallback"})
    client = TestClient(app)

    assert client.get("/api/strategy-reports/missing").status_code == 404
    assert client.get("/api/interview-prep-packs/missing").status_code == 404
    response = client.post(
        "/api/interview-prep-packs",
        json={"job_id": "missing", "resume_version_id": "missing"},
    )
    assert response.status_code == 404


def test_evidence_library_api_flow_without_secrets():
    service.ai_config = load_ai_config({"provider": "mock", "model": "mock-evidence-api", "output_mode": "fallback"})
    client = TestClient(app)

    create_response = client.post(
        "/api/evidence-items",
        json={
            "evidence_type": "project-evidence",
            "title": "CareerPilot 证据库 API",
            "content": "通过真实用户确认素材约束 AI 求职输出。",
            "tags": ["api", "ai-web"],
            "related_skills": ["Python", "FastAPI"],
            "source_type": "manual",
        },
    )
    assert create_response.status_code == 200
    item = create_response.json()
    assert item["verification_status"] == "user-confirmed"
    assert "api_key" not in create_response.text.lower()

    list_response = client.get("/api/evidence-items", params={"tag": "ai-web"})
    assert list_response.status_code == 200
    assert any(entry["id"] == item["id"] for entry in list_response.json())

    update_response = client.put(
        f"/api/evidence-items/{item['id']}",
        json={
            "evidence_type": "metric-result",
            "title": "CareerPilot 证据库 API 更新",
            "content": "保留真实素材来源，并支持 usage 查询。",
            "tags": ["api"],
            "related_skills": ["Python"],
            "source_type": "manual",
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["evidence_type"] == "metric-result"

    usage_response = client.get(f"/api/evidence-items/{item['id']}/usage")
    assert usage_response.status_code == 200
    assert usage_response.json() == []

    extract_response = client.post("/api/evidence-candidates/extract")
    assert extract_response.status_code == 200
    candidates = extract_response.json()
    assert candidates
    candidate = candidates[0]
    assert candidate["status"] == "pending"
    assert candidate["ai_call_id"]

    candidate_list = client.get("/api/evidence-candidates")
    assert candidate_list.status_code == 200
    assert any(entry["id"] == candidate["id"] for entry in candidate_list.json())

    accept_response = client.post(
        f"/api/evidence-candidates/{candidate['id']}/accept",
        json={
            "title": "编辑后确认的 API 素材",
            "content": "用户编辑后确认进入正式素材库。",
        },
    )
    assert accept_response.status_code == 200
    accepted = accept_response.json()
    assert accepted["status"] == "accepted"
    assert accepted["evidence_item_id"]

    next_candidate = next(entry for entry in client.post("/api/evidence-candidates/extract").json() if entry["status"] == "pending")
    reject_response = client.post(f"/api/evidence-candidates/{next_candidate['id']}/reject")
    assert reject_response.status_code == 200
    assert reject_response.json()["status"] == "rejected"

    archive_response = client.post(f"/api/evidence-items/{item['id']}/archive")
    assert archive_response.status_code == 200
    assert archive_response.json()["archived_at"]

    assert client.get("/api/evidence-items/missing").status_code == 404
    assert client.post("/api/evidence-candidates/missing/accept", json={}).status_code == 404
    assert client.post("/api/evidence-candidates/missing/reject").status_code == 404


def test_launch_ready_end_to_end_workflow_includes_application_events_and_export_download():
    service.ai_config = load_ai_config({"provider": "mock", "model": "mock-launch-v1", "output_mode": "fallback"})
    client = TestClient(app)

    job_response = client.post(
        "/api/jobs",
        json={
            "company": "Launch AI",
            "role": "AI Web Engineer",
            "source_url": None,
            "description": "负责上线 AI Web 求职助手，要求熟悉 Python、FastAPI、React、Postgres、PDF 导出和端到端测试能力。",
        },
    )
    assert job_response.status_code == 200
    job = job_response.json()
    resume = client.get("/api/resumes").json()[0]

    assert client.post(f"/api/jobs/{job['id']}/analyze").status_code == 200
    report_response = client.post("/api/match-reports", json={"job_id": job["id"], "resume_id": resume["id"]})
    assert report_response.status_code == 200
    version_response = client.post(f"/api/match-reports/{report_response.json()['id']}/tailored-version")
    assert version_response.status_code == 200
    version = version_response.json()

    export_response = client.post(f"/api/resume-versions/{version['id']}/export")
    assert export_response.status_code == 200
    export_record = export_response.json()
    assert export_record["status"] in {"completed", "failed"}
    download_response = client.get(f"/api/pdf-exports/{export_record['id']}/download")
    assert download_response.status_code == 200
    assert download_response.content
    if export_record.get("file_path"):
        Path(export_record["file_path"]).unlink(missing_ok=True)

    application_response = client.post(
        "/api/applications",
        json={
            "job_id": job["id"],
            "status": "ready-to-apply",
            "resume_version_id": version["id"],
            "pdf_export_id": export_record["id"],
            "notes": "上线验收投递记录",
            "follow_up_date": None,
            "interview_prep": [],
        },
    )
    assert application_response.status_code == 200
    application = application_response.json()
    event_response = client.post(
        f"/api/applications/{application['id']}/events",
        json={"event_type": "follow-up", "title": "检查投递反馈", "detail": "上线工作流验收"},
    )
    assert event_response.status_code == 200
    events = client.get(f"/api/applications/{application['id']}/events").json()
    assert any(item["title"] == "检查投递反馈" for item in events)
    dashboard = client.get("/api/dashboard").json()
    assert any(item["id"] == application["id"] for item in dashboard["action_required"])
