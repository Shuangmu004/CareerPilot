from fastapi.testclient import TestClient

from backend.app.main import app


def test_dashboard_returns_page_backend_insights():
    client = TestClient(app)

    response = client.get("/api/dashboard")

    assert response.status_code == 200
    body = response.json()
    assert "funnel" in body
    assert "recent_activity" in body
    assert "assets" in body
    assert "trends" in body
    assert "upcoming_followups" in body
    assert "action_required" in body


def test_jobs_support_search_archive_status_and_bulk_analysis():
    client = TestClient(app)
    job = client.get("/api/jobs").json()[0]

    search_response = client.get("/api/jobs", params={"q": job["company"]})
    assert search_response.status_code == 200
    assert any(item["id"] == job["id"] for item in search_response.json())

    status_response = client.patch(f"/api/jobs/{job['id']}/status", json={"status": "watching"})
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "watching"

    archive_response = client.post(f"/api/jobs/{job['id']}/archive")
    assert archive_response.status_code == 200
    assert archive_response.json()["status"] == "archived"
    assert archive_response.json()["archived_at"]

    archived_response = client.get("/api/jobs", params={"archived": "true"})
    assert any(item["id"] == job["id"] for item in archived_response.json())

    restore_response = client.post(f"/api/jobs/{job['id']}/restore")
    assert restore_response.status_code == 200
    assert restore_response.json()["status"] == "active"

    bulk_response = client.post("/api/jobs/bulk-analyze")
    assert bulk_response.status_code == 200
    assert "analyzed" in bulk_response.json()


def test_resume_versions_support_copy_rename_delete_and_rollback():
    client = TestClient(app)
    resume = client.get("/api/resumes").json()[0]
    create_response = client.post(
        "/api/resume-versions",
        json={
            "resume_id": resume["id"],
            "target_job_id": None,
            "title": "版本管理测试",
            "content": resume["content"],
            "template_settings": resume["template_settings"],
        },
    )
    version = create_response.json()

    copy_response = client.post(f"/api/resume-versions/{version['id']}/copy")
    assert copy_response.status_code == 200
    copied = copy_response.json()
    assert copied["id"] != version["id"]
    assert copied["parent_version_id"] == version["id"]

    rename_response = client.patch(f"/api/resume-versions/{copied['id']}/rename", json={"title": "复制后的版本"})
    assert rename_response.status_code == 200
    assert rename_response.json()["title"] == "复制后的版本"

    rollback_response = client.post(f"/api/resume-versions/{copied['id']}/rollback")
    assert rollback_response.status_code == 200
    assert rollback_response.json()["parent_version_id"] == copied["id"]

    delete_response = client.delete(f"/api/resume-versions/{copied['id']}")
    assert delete_response.status_code == 200
    assert delete_response.json()["deleted"] is True


def test_match_reports_support_filter_delete_and_retry():
    client = TestClient(app)
    job = client.get("/api/jobs").json()[0]
    resume = client.get("/api/resumes").json()[0]
    report = client.post("/api/match-reports", json={"job_id": job["id"], "resume_id": resume["id"]}).json()

    filtered = client.get("/api/match-reports", params={"job_id": job["id"], "resume_id": resume["id"]})
    assert filtered.status_code == 200
    assert any(item["id"] == report["id"] for item in filtered.json())

    retry = client.post(f"/api/match-reports/{report['id']}/retry")
    assert retry.status_code == 200
    retried = retry.json()
    assert retried["source_report_id"] == report["id"]
    assert retried["retry_count"] >= 1

    delete_response = client.delete(f"/api/match-reports/{report['id']}")
    assert delete_response.status_code == 200
    assert delete_response.json()["deleted"] is True


def test_application_events_support_timeline_interview_and_email_draft():
    client = TestClient(app)
    application = client.get("/api/applications").json()[0]

    event_response = client.post(
        f"/api/applications/{application['id']}/events",
        json={
            "event_type": "interview",
            "title": "一面",
            "detail": "准备项目深挖",
            "due_date": "2026-07-10",
        },
    )
    assert event_response.status_code == 200
    event = event_response.json()
    assert event["application_id"] == application["id"]

    draft_response = client.post(
        f"/api/applications/{application['id']}/events",
        json={
            "event_type": "email-draft",
            "title": "跟进邮件",
            "detail": "您好，想跟进一下面试反馈。",
        },
    )
    assert draft_response.status_code == 200

    timeline_response = client.get(f"/api/applications/{application['id']}/events")
    assert timeline_response.status_code == 200
    assert len(timeline_response.json()) >= 2


def test_settings_health_check_is_sanitized(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret-password")
    monkeypatch.setenv("DASHSCOPE_API_KEY", "secret-ai-key")
    client = TestClient(app)

    response = client.get("/api/config/health")

    assert response.status_code == 200
    body = response.json()
    assert "postgres" in body
    assert "redis" in body
    assert "ai" in body
    assert "secret-password" not in response.text
    assert "secret-ai-key" not in response.text
