from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_frontend_contains_required_views():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "Dashboard" in source
    assert "Jobs" in source
    assert "Resume Studio" in source
    assert "Applications" in source
    assert "求职进展总览" in source
    assert "岗位 JD 分析" in source
    assert "简历工作台" in source
    assert "resume-workbench-toolbar" in source
    assert "投递管道" in source
    assert "exportResume" in source
    assert "updateSuggestion" in source


def test_frontend_contains_profile_workspace_for_personal_assets():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert '{ id: "Profile"' in source
    assert '"#profile": "Profile"' in source
    assert 'page: "Profile"' in source
    assert 'active === "Profile"' in source
    assert "function Profile(" in source
    assert "profile-workspace" in source
    assert "profile-tabs" in source
    assert "profile-list" in source
    assert "buildWorkflowActions({ jobs, matchReports, versions, applications" in source
    assert "onOpenPage(\"Resume Studio\")" in source
    assert "onOpenPage(\"Jobs\")" in source
    assert "onOpenPage(\"Applications\")" in source
    assert ".profile-workspace" in css
    assert ".profile-tabs" in css
    assert ".profile-list" in css


def test_settings_does_not_present_json_as_runtime_storage_fallback():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "非生产环境可使用本地 JSON" not in source
    assert "使用本地 JSON 数据" not in source
    assert 'storage?.mode || "json"' not in source


def test_api_validation_errors_are_translated_to_chinese():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "formatApiErrorDetail" in source
    assert "translateValidationMessage" in source
    assert "至少填写" in source
    assert "ctx.min_length" in source
    assert "个字符" in source
    assert "item.msg}).join" not in source
    assert "String should have at least" not in source


def test_job_card_keeps_description_unclamped_and_moves_pending_hint_to_aside():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    description_index = source.index('className="job-description"')
    aside_index = source.index('className="job-aside"')
    hint_index = source.index("点击分析后会显示关键词、技能和推荐改进点。")

    assert aside_index < hint_index
    assert description_index < aside_index
    job_description_block = css.split(".job-description", 1)[1].split("}", 1)[0]
    assert "max-height" not in job_description_block
    assert "overflow: auto" not in job_description_block


def test_scrollbars_match_immersive_theme():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "scrollbar-color" in css
    assert "::-webkit-scrollbar-thumb" in css
    assert "::-webkit-scrollbar-track" in css
    assert "rgba(72, 213, 200" in css


def test_frontend_has_background_ai_activity_resume_and_typewriter_support():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "ActivityStatus" in source
    assert "activeTasks" in source
    assert "careerpilot.activeTaskIds" in source
    assert "EventSource" in source
    assert "lastEventId" in source
    assert "typewriterQueue" in source
    assert "typewriter-text" in source
    assert "activity-status" in css
    assert "activity-popover" in css
    assert "<TaskTray" not in source


def test_frontend_ai_activity_status_uses_stable_stage_copy():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "function formatTaskStage" in source
    assert "formatTaskStage(task, workerOnline)" in source
    assert "workerOnline={Boolean(configHealth?.ai_runtime?.tasks?.worker?.online)}" in source
    assert "workerOnline={Boolean(configHealth?.ai_runtime?.tasks?.worker?.heartbeat_at)}" not in source
    assert "function ActivityStatus({ tasks, typewriterText, workerOnline" in source
    assert "等待 AI worker" in source
    assert "if (task.status === \"queued\" && !workerOnline) return \"等待 AI worker\";" in source
    assert "if (task.status === \"queued\") return \"后台准备中\";" in source
    assert '"queued": "AI 正在思考"' not in source
    assert "等待 worker" not in source
    assert "stage: task.stage || existing?.stage" in source
    assert "progress: task.progress ?? existing?.progress" in source
    assert "latest_message: task.latest_message || existing?.latest_message" in source
    assert "const terminal = isTerminalTaskStatus(data.status);" in source
    assert "if (data.delta && !terminal)" in source
    assert "delete next[taskId];" in source
    assert "!isTerminalTaskStatus(task.status) && typewriterText[task.id]" in source
    assert "正在同步任务进度。" not in source
    assert "同步中" not in source
    assert "reconnecting: !navigator.onLine" in source


def test_frontend_ai_activity_status_is_compact_and_deletable():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "TASK_TRAY_POSITION_KEY" not in source
    assert "careerpilot.taskTrayPosition" not in source
    assert "DEFAULT_TASK_TRAY_POSITION" not in source
    assert "<TaskTray" not in source
    assert "onDismiss={async (task)" in source
    assert "/ai-tasks/${task.id}" in source
    assert 'method: "DELETE"' in source
    assert "暂无 AI 任务" in source
    assert "return null" not in source.split("function ActivityStatus", 1)[1].split("function taskTargetTab", 1)[0]
    assert "activity-empty" in css
    assert ".activity-status summary" in css


def test_frontend_ai_task_submission_shows_optimistic_activity_entry():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    submit_body = source.split("async function submitAiTask(payload)", 1)[1].split("async function handleViewTaskResult", 1)[0]
    stream_effect = source.split("const sources = activeTasks", 1)[1].split("function handleTaskEvent", 1)[0]

    assert "optimisticId" in submit_body
    assert "client_pending: true" in submit_body
    assert "正在提交生成请求。" in submit_body
    assert "setActiveTasks((current) => [optimisticTask, ...current].slice(0, 8))" in submit_body
    assert "refreshTask(response.task_id);" in submit_body
    assert "await refreshTask(response.task_id)" not in submit_body
    assert "!task.client_pending && !isTerminalTaskStatus(task.status)" in stream_effect


def test_frontend_match_report_buttons_track_busy_per_job():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "const [busyMatchJobIds, setBusyMatchJobIds] = useState([]);" in source
    assert "setBusyMatchJobIds((current) => current.includes(job.id) ? current : [...current, job.id]);" in source
    assert "setBusyMatchJobIds((current) => current.filter((id) => id !== job.id));" in source
    assert "const isMatchBusy = busyMatchJobIds.includes(job.id);" in source
    assert "disabled={isMatchBusy}" in source
    assert "const [busyMatchJobId, setBusyMatchJobId]" not in source
    assert "busyMatchJobId === job.id" not in source


def test_frontend_ai_task_result_action_scrolls_to_target_section():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "function handleViewTaskResult" in source
    assert "function taskResultTarget" in source
    assert "function scrollToResultTarget" in source
    assert "function scheduleScrollToResultTarget" in source
    assert "refreshTaskResultTarget(target)" in source
    assert "document.getElementById(target.anchor)" in source
    assert "scheduleScrollToResultTarget(target)" in source
    assert "result-focus-pulse" in source
    assert "onViewResult={handleViewTaskResult}" in source
    assert "onOpenTaskPage" not in source
    assert "打开页面" not in source
    assert 'id="match-report-result"' in source
    assert 'id="resume-suggestions-result"' in source
    assert 'id="strategy-report-result"' in source
    assert 'id="job-priority-result"' in source
    assert 'id="interview-prep-result"' in source


def test_frontend_completed_ai_activity_has_done_action_and_result_navigation():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    activity_body = source.split("function ActivityStatus", 1)[1].split("function taskTargetTab", 1)[0]
    task_tray_body = activity_body

    assert "task.status === \"succeeded\" && <button className=\"secondary small\" onClick={() => onViewResult(task)}>查看结果</button>" in task_tray_body
    assert "task.status === \"succeeded\" && <button className=\"small\" onClick={() => onDismiss(task)}>完成</button>" in task_tray_body
    assert "正在提交生成请求。" in source


def test_frontend_request_helper_avoids_get_content_type_preflight():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    request_body = source.split("async function request", 1)[1].split("async function streamRequest", 1)[0]
    stream_body = source.split("async function streamRequest", 1)[1].split("const emptyJob", 1)[0]

    assert 'const method = (options.method || "GET").toUpperCase();' in request_body
    assert 'if (options.body !== undefined && !headers["Content-Type"])' in request_body
    assert 'headers["Content-Type"] = "application/json";' in request_body
    assert 'headers: { "Content-Type": "application/json" }' not in request_body
    assert 'headers: { "Content-Type": "application/json" }' in stream_body


def test_frontend_uses_scoped_refresh_instead_of_business_load_all():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "async function bootstrapLoadAll()" in source
    assert "async function refreshJobsData()" in source
    assert "async function refreshMatchReportsData()" in source
    assert "async function refreshResumeData()" in source
    assert "async function refreshApplicationsData()" in source
    assert "async function refreshStrategyData()" in source
    assert "async function refreshInterviewPrepPacksData()" in source
    assert "async function refreshEvidenceData()" in source
    assert "async function refreshRuntimeStatus()" in source
    assert "async function refreshTaskResultTarget(target)" in source
    assert "bootstrapLoadAll().catch" in source
    assert "loadAll" not in source
    assert "reload={refreshJobsData}" in source
    assert "refreshMatchReportsData={refreshMatchReportsData}" in source
    assert "reload={refreshResumeData}" in source
    assert "reload={refreshApplicationsData}" in source
    assert "reload={refreshStrategyData}" in source
    assert "refreshInterviewPrepPacksData={refreshInterviewPrepPacksData}" in source
    assert "reload={refreshEvidenceData}" in source
    assert "reload={refreshRuntimeStatus}" in source
    assert "active === \"Settings\"" in source


def test_dashboard_waits_for_bootstrap_before_deriving_empty_state():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
    bootstrap_body = source.split("async function bootstrapLoadAll()", 1)[1].split("async function refreshDashboardData", 1)[0]
    dashboard_body = source.split("function Dashboard({", 1)[1].split("function Metric", 1)[0]

    assert "const [initializingDashboard, setInitializingDashboard] = useState(true);" in source
    assert "setInitializingDashboard(false);" in bootstrap_body
    assert "loading={initializingDashboard}" in source
    assert "loading," in source.split("function Dashboard({", 1)[1].split("}) {", 1)[0]
    assert "if (loading)" in dashboard_body
    assert "dashboard-loading-shell" in dashboard_body
    assert "首页数据加载中" in dashboard_body
    assert "dashboard-loading-shell" in css
    assert "dashboard-loading-grid" in css


def test_frontend_match_report_delete_is_optimistic_and_does_not_refresh_jobs_dashboard():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    delete_body = source.split("async function deleteMatchReport(report)", 1)[1].split("return (", 1)[0]

    assert "setMatchReports((current) => current.filter((item) => item.id !== report.id))" in delete_body
    assert "await refreshMatchReportsData();" in delete_body
    assert "setMatchReports(previousReports);" in delete_body
    assert "await reload();" not in delete_body
    assert "refreshDashboardData" not in delete_body


def test_frontend_common_delete_actions_are_optimistic_or_scoped():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    expectations = {
        "deleteJob(job)": [
            "setJobs((current) => current.filter((item) => item.id !== job.id))",
            "setJobs(previousJobs);",
            "正在删除岗位...",
        ],
        "deleteEvidence(item)": [
            "setEvidenceItems((current) => current.filter((currentItem) => currentItem.id !== item.id))",
            "await refreshEvidenceItemsData();",
            "setEvidenceItems(previousItems);",
        ],
        "deleteEvidenceCandidate(candidate)": [
            "setEvidenceCandidates((current) => current.filter((item) => item.id !== candidate.id))",
            "await refreshEvidenceCandidatesData();",
            "setEvidenceCandidates(previousCandidates);",
        ],
        "deleteApplication(item)": [
            "setApplications((current) => current.filter((application) => application.id !== item.id))",
            "setApplications(previousApplications);",
            "正在删除投递记录...",
        ],
        "deleteStrategyReport(report)": [
            "setStrategyReports((current) => current.filter((item) => item.id !== report.id))",
            "await refreshStrategyReportsData();",
            "setStrategyReports(previousReports);",
        ],
        "deleteJobPriorityScore(score)": [
            "setJobPriorityScores((current) => current.filter((item) => item.id !== score.id))",
            "await refreshJobPriorityScoresData();",
            "setJobPriorityScores(previousScores);",
        ],
    }

    for function_name, fragments in expectations.items():
        body = source.split(f"async function {function_name}", 1)[1].split("async function", 1)[0]
        for fragment in fragments:
            assert fragment in body


def test_frontend_ai_task_stream_errors_reconnect_with_backoff_without_immediate_refresh():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    stream_effect = source.split("const sources = activeTasks", 1)[1].split("function handleTaskEvent", 1)[0]

    assert "taskStreamRetryRef" in source
    assert "Math.min(12000, 1800 * retryCount)" in stream_effect
    assert "setTaskStreamRetryTick" in stream_effect
    assert "网络已断开，恢复后会继续读取任务事件。" in stream_effect
    assert "refreshTask(task.id)" not in stream_effect


def test_frontend_migrates_ai_workflows_to_task_submission():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "submitAiTask" in source
    for task_type in [
        "job-analysis",
        "match-report",
        "resume-suggestions",
        "career-strategy",
        "job-priority",
        "interview-prep",
        "evidence-extraction",
    ]:
        assert f'task_type: "{task_type}"' in source
    assert "navigator.onLine" in source


def test_frontend_ai_streaming_uses_shared_view_model_and_stage_mapping():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "const AI_RUN_STAGES" in source
    for stage in [
        "preparing_context",
        "queued",
        "calling_model",
        "streaming",
        "validating_output",
        "saving_result",
        "succeeded",
        "failed",
        "cancelled",
        "reconnecting",
    ]:
        assert f'"{stage}"' in source

    for helper in [
        "normalizeTaskAiRun",
        "normalizeStreamAiRun",
        "mergeAiRunEvent",
        "isTerminalAiRun",
        "getAiRunStageMeta",
    ]:
        assert f"function {helper}" in source


def test_frontend_ai_streaming_surfaces_reuse_shared_components():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    for component in ["AiRunTimeline", "AiStreamingText", "AiStreamingSurface"]:
        assert f"function {component}" in source

    task_tray_body = source.split("function TaskTray", 1)[1].split("function taskTargetTab", 1)[0]
    assert "<AiRunTimeline" in task_tray_body
    assert "<AiStreamingText" in task_tray_body

    strategy_body = source.split("function Strategy", 1)[1].split("function StrategyList", 1)[0]
    assert "<AiStreamingSurface" in strategy_body
    assert "normalizeStreamAiRun" in strategy_body


def test_frontend_ai_progress_surfaces_are_page_local_across_ai_pages():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    page_slices = {
        "Jobs": source.split("function Jobs", 1)[1].split("function MatchReportPanel", 1)[0],
        "Resume Studio": source.split("function ResumeStudio", 1)[1].split("async function createVersionForDraft", 1)[0],
        "Strategy": source.split("function Strategy", 1)[1].split("function StrategyList", 1)[0],
        "Evidence": source.split("function Evidence", 1)[1].split("function Applications", 1)[0],
    }

    for body in page_slices.values():
        assert "<AiStreamingSurface" in body
        assert "localAiRun" in body
        assert "page-local-ai-surface" in body


def test_frontend_global_task_tray_is_secondary_to_page_local_ai_progress():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
    task_tray_body = source.split("function TaskTray", 1)[1].split("function taskTargetTab", 1)[0]

    assert 'aria-label="AI task activity"' in task_tray_body
    assert "page-local-ai-surface" in source
    assert "task-tray-secondary" in task_tray_body
    assert ".task-tray-secondary" in css
    assert ".page-local-ai-surface" in css


def test_frontend_ai_streaming_keeps_process_text_separate_from_results():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "processTranscript" in source
    assert "generation_progress" in source
    assert "official_result_pending" in source
    assert "data.delta && !terminal" in source
    assert "saved" in source
    assert "refreshTaskResultTarget" in source


def test_frontend_ai_answers_use_polished_result_card_language():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
    surface_body = source.split("function AiStreamingSurface", 1)[1].split("function Jobs", 1)[0]

    for fragment in [
        "ai-answer-card",
        "answer-summary",
        "answer-process",
        "AI 生成进度",
        "结果已保存",
        "生成过程",
        "当前结论",
    ]:
        assert fragment in surface_body

    assert "AI result saved" not in surface_body
    assert "AI generation in progress" not in surface_body
    assert ".ai-answer-card" in css
    assert ".answer-summary" in css
    assert ".answer-process" in css


def test_dashboard_uses_editorial_career_brief_design():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "今天该推进哪一个机会？" in source
    assert "职业简报" in source
    assert "优先信号" in source
    assert "顾问提示" in source
    assert "getDashboardBrief" in source
    assert "getAdvisorNote" in source
    assert "dashboard-brief" in css
    assert "priority-signal" in css
    assert "advisor-note" in css
    assert "--paper:" in css
    assert "--copper:" in css
    assert "--ink-deep:" in css


def test_dashboard_contains_dynamic_command_center_interactions():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "activeActionFilter" in source
    assert "selectedActionId" in source
    assert "ACTION_FILTERS" in source
    assert "filterDashboardActions" in source
    assert "advisor-rail" in css
    assert "action-filter-bar" in css
    assert "action-detail" in css
    assert "workflow-pulse" in css
    assert "dashboard-enter" in css
    assert "@media (prefers-reduced-motion: reduce)" in css


def test_frontend_uses_immersive_high_motion_product_system():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "immersive-shell" in source
    assert "immersive-page" in source
    assert "immersive-war-room" in css
    assert "immersive-surface" in css
    assert "--void:" in css
    assert "--signal:" in css
    assert "--gold:" in css
    assert "--glass:" in css
    assert "scanlineDrift" in css
    assert "signalSweep" in css
    assert "panelGlow" in css
    assert "aiSkeleton" in css
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "transform: scale" not in css
    assert ".paper {\n  --resume-accent" in css
    assert "background: #fff;" in css
    assert ".full-preview-paper .paper" in css


def test_immersive_theme_removes_legacy_white_ui_surfaces():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    forbidden_legacy_surfaces = [
        "background: #fff4dd",
        "background: #eaf7f0",
        "background: #f3f9fd",
        "background: #fbfcfe",
        "background: #fff;\n  box-shadow: var(--shadow-soft);",
        "background: #fff;\n  padding: 12px;",
    ]
    for surface in forbidden_legacy_surfaces:
        assert surface not in css

    assert ".paper {\n  --resume-accent" in css
    assert "background: #fff;" in css


def test_dashboard_clickthrough_navigation_contract():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "#dashboard-action" not in source
    assert "#job-focus" not in source
    assert "#pipeline-focus" not in source
    assert "selectedClickthroughActionId" not in source
    assert "selectedClickthroughJobId" not in source
    assert "selectedPipelineStatus" not in source
    assert "openActionFocus" not in source
    assert "openJobFocus" not in source
    assert "openPipelineFocus" not in source
    assert "openWorkflowPage" in source
    assert "function ActionFocus" not in source
    assert "function JobFocus" not in source
    assert "function PipelineFocus" not in source
    assert "clickthrough-card" in css
    assert "clickthrough-row" in css
    assert "clickthrough-target" in css


def test_dashboard_focus_hash_pages_are_removed_from_navigation_contract():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    for hash_value in [
        "#signal-focus",
        "#advisor-focus",
        "#follow-up-focus",
        "#dashboard-action",
        "#job-focus",
        "#pipeline-focus",
    ]:
        assert hash_value not in source

    for component in ["SignalFocus", "AdvisorFocus", "FollowUpFocus"]:
        assert f"function {component}" not in source

    assert "const TABS" in source
    assert "children:" not in source
    assert "nav-group" not in css
    assert "nav-parent" not in css
    assert "nav-children" not in css
    assert "nav-child" not in css
    assert "expandedNavParents" not in source
    assert "toggleNavParent" not in source
    assert "parentHasActiveChild" not in source


def test_hover_states_avoid_brown_fill_on_dashboard_clickthroughs():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "button:hover {\n  background: var(--accent-strong);" not in css
    assert ".metric:hover" in css
    assert ".advisor-note:hover" in css
    assert ".priority-signal-main:hover" in css
    assert "rgba(72, 213, 200, 0.16)" in css


def test_resume_preview_uses_readable_dark_paper_text():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert ".paper {\n  --resume-accent" in css
    assert "color: #1f2933;" in css
    assert ".paper h1,\n.paper h2,\n.paper h3" in css
    assert ".paper p,\n.paper li" in css
    assert "color: #263241;" in css
    assert ".full-preview-paper .paper {\n  zoom: var(--full-preview-zoom);\n  color: #1f2933;" in css


def test_dashboard_clickthroughs_route_to_distinct_semantic_focus_pages():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "openSignalFocus" not in source
    assert "openAdvisorFocus" not in source
    assert "openFollowUpFocus" not in source
    assert "selectedFollowUpId" not in source
    assert "onOpenSignal" not in source
    assert "onOpenAdvisor" not in source
    assert "onOpenFollowUp" not in source
    assert "onClick={() => onOpenPage(\"Strategy\")}" in source
    assert "onClick={() => onOpenPage(\"Applications\")}" in source


def test_resume_template_uses_a4_constraints():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "width: 210mm" in css
    assert "min-height: 297mm" in css
    assert "grid-template-columns: 66mm 1fr" in css


def test_frontend_layout_has_no_page_level_horizontal_scroll():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert ".dashboard-grid" in css
    assert ".studio" in css
    assert "--desktop-min-width" not in css
    assert "--workspace-min-width" not in css
    assert "min-width: var(--desktop-min-width)" not in css
    assert "html {\n  background: var(--bg);\n  overflow-x: auto;" not in css
    assert ".app-shell {\n  display: grid;\n  grid-template-columns: var(--sidebar) minmax(0, 1fr);\n  min-width:" not in css


def test_frontend_desktop_layout_removes_mobile_folding_rules():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "@media (max-width" not in css
    assert "transform: scale" not in css
    assert "overflow-wrap: anywhere" in css
    assert "text-overflow: ellipsis" in css


def test_resume_studio_uses_core_grid_and_assist_tabs():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "--preview-zoom: 0.8" in css
    assert "className=\"skills-textarea\"" in source
    assert ".skills-textarea" in css
    assert "min-height: 128px" in css
    assert "studio-core" in css
    assert "studio-assist" in css
    assert "assist-tabs" in css
    assert "grid-template-columns: minmax(700px, 1fr) minmax(360px, 420px)" in css
    assert "resume-preview-workbench-canvas" in source
    assert "resume-editor-console" in source
    assert "grid-template-columns: var(--studio-editor-width) var(--studio-preview-width) var(--studio-side-width)" not in css
    assert "className=\"side-stack\"" not in source
    assert "activeAssistTab" in source


def test_resume_studio_has_full_page_preview_and_pdf_download():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "fullPreviewOpen" in source
    assert "整页预览" in source
    assert "className=\"full-preview-modal\"" in source
    assert "className=\"full-preview-paper\"" in source
    assert "window.open" in source
    assert "/pdf-exports/${exportRecord.id}/download" in source
    assert ".full-preview-modal" in css
    assert ".full-preview-paper .paper" in css
    assert "--full-preview-zoom" in css


def test_resume_template_gallery_registry_and_order():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "const RESUME_TEMPLATES = [" in source
    assert 'id: "sysu-technical"' in source
    assert 'id: "classic-sidebar"' in source
    assert 'recommended: true' in source
    assert source.index('id: "sysu-technical"') < source.index('id: "classic-sidebar"')
    assert "中文技术岗精简版" in source
    assert "某科技公司" in source
    assert "buildTechnicalTemplateSampleContent" in source
    assert "某内容科技公司" in source
    assert "高并发业务平台" in source
    assert "智能体应用平台" in source
    sensitive_terms = [
        "林" + "福" + "强",
        "150" + "1459" + "1438",
        "174" + "250" + "2587" + "@qq.com",
        "Shuang" + "mu004",
    ]
    for term in sensitive_terms:
        assert term not in source


def test_resume_template_gallery_ui_and_change_template():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "function ResumeTemplateGallery" in source
    assert "showTemplateGallery" in source
    assert "onSelectTemplate" in source
    assert "更换模板" in source
    assert 'template.id === "sysu-technical" && isStarterResumeContent(current.content)' in source
    assert "resume-template-gallery" in css
    assert "resume-template-card" in css
    assert "template-mini-paper" in css
    assert ".resume-template-card > .badge" in css
    assert "right: 12px;" in css


def test_resume_preview_dispatches_selected_template_renderers():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "function ClassicSidebarResumePreview" in source
    assert "function TechnicalResumePreview" in source
    assert "resolveResumeTemplate(normalizedResume.template_settings.template_id)" in source
    assert 'template.id === "sysu-technical"' in source
    assert "technical-resume-paper" in source
    assert "technical-resume-paper" in css
    assert "technical-resume-hero" in css
    assert "min-height: 34mm;" in css
    assert "padding: 2mm 9mm 10mm;" in css
    assert ".technical-resume-paper .technical-section-title" in css
    assert ".technical-resume-paper .technical-resume-body" in css
    assert "margin: 0 0 3.4mm;" in css
    assert "text-wrap: pretty;" in css
    assert "right-top school" not in source.lower()


def test_resume_editor_supports_multi_section_controls():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "function ResumeEntryEditor" in source
    assert "function ResumeSectionVisibility" in source
    assert "internships" in source
    assert "additional_experience" in source
    assert "moveResumeEntry" in source
    assert "deleteResumeEntry" in source
    assert "addResumeEntry" in source
    assert "添加其他经历" in source or "其他经历" in source
    assert '<ResumeSectionVisibility sectionKey="summary"' not in source
    assert '<ResumeSectionVisibility sectionKey="skills"' not in source
    assert "个人简介" not in source
    assert "第一段工作经历 bullet" not in source
    assert "第一个项目 bullet" not in source
    assert "resume-section-editor" in css
    assert "resume-entry-card" in css
    assert "flex-direction: column;" in css
    assert "order: 10;" in css
    assert "writing-mode: horizontal-tb;" in css
    assert "min-width: 140px;" in css
    assert "justify-content: flex-start;" in css
    assert ".section-editor-head label strong" in css


def test_technical_resume_template_has_polished_markup_contracts():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    technical_body = source.split("function TechnicalResumePreview", 1)[1].split("const emptyEvidenceForm", 1)[0]
    for fragment in [
        "technical-hero-mark",
        "technical-identity-main",
        "technical-contact-row",
        "technical-section-rule",
        "technical-entry-meta",
        "technical-entry-detail",
        "technical-entry-label",
        "technical-bullet-list",
        "technical-skill-cloud",
    ]:
        assert fragment in technical_body

    assert "resolveResumeTemplate(normalizedResume.template_settings.template_id)" in source
    assert 'template.id === "sysu-technical"' in source
    assert "ClassicSidebarResumePreview" in source


def test_ai_streaming_and_technical_resume_css_contracts():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    for selector in [
        ".ai-run-timeline",
        ".ai-run-step",
        ".ai-run-step.active",
        ".ai-streaming-surface",
        ".ai-streaming-text",
        ".ai-streaming-text.process-transcript",
        ".technical-hero-mark",
        ".technical-contact-row",
        ".technical-section-rule",
        ".technical-entry-meta",
        ".technical-entry-detail",
        ".technical-bullet-list",
        ".technical-skill-cloud",
    ]:
        assert selector in css

    assert "@media print" in css
    assert ".technical-resume-paper" in css


def test_resume_preview_supports_multipage_copy_without_clipping():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "可继续编辑或导出多页 PDF" in source
    assert "当前约 1 页" in source
    assert "overflow: visible;" in css
    assert ".paper-scroll {\n  overflow: visible;" in css
    assert ".full-preview-stage" in css


def test_resume_studio_uses_preview_first_workbench_regions():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "resume-workbench-core" in source
    assert "resume-preview-workbench-canvas" in source
    assert "resume-editor-console" in source
    assert "resume-preview-canvas-stage" in source
    assert "aria-label=\"简历实时预览\"" in source
    assert "aria-label=\"简历编辑控制台\"" in source
    assert ".resume-workbench-core" in css
    assert ".resume-preview-workbench-canvas" in css
    assert ".resume-editor-console" in css


def test_resume_preview_canvas_centers_paper_without_dark_gutter():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert ".resume-preview-canvas-stage" in css
    assert "place-items: start center;" in css
    assert "padding: 14px 12px 18px;" in css
    assert "linear-gradient(90deg, rgba(238, 243, 247, 0.08)" in css
    assert "margin: 0 auto;" in css


def test_resume_editor_console_groups_controls_and_section_tabs():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "RESUME_EDITOR_TABS" in source
    assert "activeResumeTab" in source
    assert "renderActiveResumeEditor" in source
    assert "resume-workbench-actions" in source
    assert "resume-section-tabs" in source
    assert "当前章节会实时同步到左侧 A4 预览" in source
    assert ".resume-section-tabs button.active" in css
    assert "--resume-workbench-height:" in css
    assert "flex: 1 1 auto;" in css


def test_resume_workbench_toolbar_owns_global_actions():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    toolbar_block = source.split('className="resume-workbench-toolbar"', 1)[1].split('className="studio-core resume-workbench-core"', 1)[0]
    console_block = source.split('className="resume-editor-console"', 1)[1].split("</aside>", 1)[0]

    assert "resume-workbench-toolbar" in source
    assert "resume-template-chip" in source
    assert "resume-toolbar-field" in source
    assert "resume-workbench-more" in source
    assert "生成 AI 建议" in toolbar_block
    assert "导出 PDF" in toolbar_block
    assert "保存草稿" in toolbar_block
    assert "更换模板" in toolbar_block
    assert "目标岗位" in toolbar_block
    assert "生成 AI 建议" not in console_block
    assert "导出 PDF" not in console_block
    assert "当前模板" not in console_block
    assert "目标岗位" not in console_block
    assert ".resume-workbench-toolbar" in css
    assert ".resume-workbench-more" in css


def test_resume_workbench_expands_full_a4_preview_and_scrolls_editor():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "--resume-workbench-height: auto;" in css
    assert ".resume-preview-workbench-canvas {\n  display: grid;\n  grid-template-rows: auto auto;" in css
    assert "overflow: visible;" in css
    assert ".paper-scroll {\n  overflow: visible;\n  height: auto;" in css
    assert ".resume-editor-console {\n  min-width: 0;\n  height: 100%;" in css
    assert "max-height: 100%;" in css
    assert ".resume-console-editor" in css
    assert "flex: 1 1 0;" in css
    assert "overflow: auto;" in css


def test_resume_long_form_textareas_are_larger():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "resume-long-textarea resume-description-textarea" in source
    assert "resume-long-textarea resume-bullets-textarea" in source
    assert ".resume-entry-card .resume-long-textarea" in css
    assert "min-height: 132px;" in css
    assert ".resume-entry-card .resume-bullets-textarea" in css
    assert "min-height: 196px;" in css
    assert ".skills-textarea {\n  min-height: 128px;" in css


def test_resume_workbench_preview_does_not_use_negative_overlap():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
    preview_block = css.split(".resume-preview-workbench-canvas", 1)[1].split(".preview-toolbar", 1)[0]
    stage_block = css.split(".resume-preview-canvas-stage", 1)[1].split(".paper {", 1)[0]

    assert "margin-top: -" not in preview_block
    assert "margin-top: -" not in stage_block
    assert "position: absolute" not in preview_block
    assert "position: absolute" not in stage_block
    assert "z-index" not in preview_block


def test_applications_use_vertical_status_list():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "application-filters" in css
    assert "application-list" in css
    assert "application-row" in css
    assert "grid-template-columns: repeat(7, var(--kanban-column-width))" not in css
    assert "className=\"kanban\"" not in source
    assert "activeStatus" in source
    assert "@media (min-width: 1900px)" in css


def test_frontend_contains_match_report_workflow():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "matchReports" in source
    assert "createMatchReport" in source
    assert "createTailoredVersion" in source
    assert "生成匹配报告" in source
    assert "匹配报告" in source
    assert "改写计划" in source
    assert "生成定制版简历" in source
    assert "onOpenResumeVersions" in source
    assert "resume-versions-result" in source
    assert "id=\"resume-versions-result\"" in source
    assert "match-report" in css
    assert "rewrite-plan" in css
    assert "evidence-list" in css


def test_careerpilot_core_workflow_helpers_and_dashboard_actions():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "function getJobWorkflowState" in source
    assert "function buildWorkflowActions" in source
    assert "function getFollowUpHealth" in source
    assert "今日行动" in source
    assert "workflow-action-cockpit" in source
    assert "workflow-action-row" in source
    assert ".workflow-action-cockpit" in css
    assert ".workflow-action-row" in css


def test_jobs_show_opportunity_readiness_and_single_next_action():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "job-readiness-trail" in source
    assert "job-next-action" in source
    assert "handleJobNextAction" in source
    assert "匹配报告" in source
    assert "已生成" in source
    assert "定制简历" in source
    assert "加入投递" in source
    assert ".job-readiness-trail" in css
    assert ".job-next-action" in css


def test_match_report_has_decision_summary():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "match-decision-summary" in source
    assert "决策建议" in source
    assert "建议优先推进" in source
    assert "核心优势" in source
    assert "主要风险" in source
    assert ".match-decision-summary" in css


def test_applications_surface_crm_context_and_ai_result_action():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "application-crm-meta" in source
    assert "跟进：" in source
    assert "未关联目标岗位" in source
    assert "查看结果" in source
    assert "打开页面" not in source
    assert ".application-crm-meta" in css


def test_frontend_contains_ai_match_engine_status_ui():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "AI 生成" in source
    assert "规则降级" in source
    assert "生成失败" in source
    assert "降级原因" in source
    assert "重新生成报告" not in source
    assert "AI 生成失败" in source
    assert "canCreateTailoredVersion" in source
    assert "disabled={!canCreateTailoredVersion}" in source
    assert "report.generation_status === \"failed\"" in source
    assert "provider" in source
    assert "model" in source
    assert "ai_call_id" in source


def test_settings_page_shows_infrastructure_status_without_old_mock_copy():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "/config/status" in source
    assert "基础设施" in source
    assert "Postgres" in source
    assert "Redis" in source
    assert "业务存储" in source
    assert "正在使用 Postgres" in source
    assert "当前 API 地址" in source
    assert "AI 输出策略" in source
    assert "生产就绪" in source
    assert "Postgres 门禁" in source
    assert "AI Provider 门禁" in source
    assert "确定性 AI mock" not in source


def test_empty_states_guide_real_content_without_seed_copy():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "还没有岗位" in source
    assert "先添加一个目标岗位" in source
    assert "还没有简历" in source
    assert "创建空白简历" in source
    assert "createBlankResume" in source
    assert "后端种子数据未加载" not in source


def test_frontend_defaults_to_same_origin_api_for_packaged_deploy():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    env = (ROOT / "frontend" / ".env").read_text(encoding="utf-8")
    readme = (ROOT / "frontend" / "README.md").read_text(encoding="utf-8")

    assert 'import.meta.env.VITE_API_URL || "/api"' in source
    assert "VITE_API_URL=/api" in env
    assert "localhost:8080" in readme
    assert "117.72.105.142" not in source
    assert "117.72.105.142" not in env
    assert "服务器IP或域名:8000" not in readme


def test_vite_dev_server_proxies_same_origin_api_to_backend():
    config = (ROOT / "frontend" / "vite.config.js").read_text(encoding="utf-8")

    assert '"/api"' in config
    assert '"http://localhost:8000"' in config
    assert "changeOrigin: true" in config


def test_frontend_contains_page_backend_workflow_endpoints():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "/jobs/bulk-analyze" in source
    assert "/archive" in source
    assert "/restore" in source
    assert "/copy" in source
    assert "/rename" in source
    assert "/rollback" in source
    assert "/retry" in source
    assert "/events" in source
    assert "/config/health" in source


def test_jobs_page_uses_followup_copy_and_hides_degraded_cleanup_button():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    jobs_body = source.split("function Jobs", 1)[1].split("function MatchReportPanel", 1)[0]
    match_panel_body = source.split("function MatchReportPanel", 1)[1].split("function cleanJob", 1)[0]

    assert "移出当前跟进" in jobs_body
    assert "恢复跟进" in jobs_body
    assert "归档岗位" not in jobs_body
    assert "恢复岗位" not in jobs_body
    assert "清理历史降级记录" not in match_panel_body
    assert "onCleanup" not in match_panel_body


def test_frontend_contains_strategy_copilot_dashboard_without_demo_copy():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "Strategy" in source
    assert "AI 求职策略驾驶舱" in source
    assert "/strategy-reports" in source
    assert "/job-priority-scores" in source
    assert "/interview-prep-packs" in source
    assert "生成策略报告" in source
    assert "生成岗位优先级" in source
    assert "生成面试准备包" in source
    assert "优先投递" in source
    assert "改简历后投递" in source
    assert "暂不建议投递" in source
    assert "请先创建真实简历、岗位和投递记录" in source
    assert "demo strategy" not in source.lower()
    assert "demo interview" not in source.lower()
    assert "strategy-grid" in css


def test_frontend_contains_evidence_library_workspace_without_demo_copy():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "Evidence" in source
    assert "求职素材库" in source
    assert "#evidence" in source
    assert "/evidence-items" in source
    assert "/evidence-candidates/extract" in source
    assert "/evidence-candidates/${candidate.id}/accept" in source
    assert "/evidence-candidates/${candidate.id}/reject" in source
    assert "创建真实素材" in source
    assert "抽取候选素材" in source
    assert "编辑后确认" in source
    assert "引用记录" in source
    assert "请创建或抽取真实求职素材" in source
    assert "demo evidence" not in source.lower()
    assert "demo candidate" not in source.lower()
    assert "示例素材" not in source
    assert "示例项目" not in source
    assert "evidence-workspace" in css
    assert "evidence-list" in css
    assert "candidate-list" in css
    assert "@media (max-width" not in css


def test_frontend_launch_audit_has_no_dead_actions_or_stale_endpoints():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    forbidden_fragments = [
        "href=\"#\"",
        "onClick={() => {}}",
        "onClick={function () {}}",
        "未实现",
        "敬请期待",
        "coming soon",
        "TODO",
        "117.72.105.142",
        "服务器IP或域名:8000",
    ]
    for fragment in forbidden_fragments:
        assert fragment not in source

    assert "const PAGE_ACTION_MATRIX" in source
    for page in ["Dashboard", "Jobs", "Resume Studio", "Strategy", "Evidence", "Applications", "Settings"]:
        assert f'page: "{page}"' in source


def test_frontend_launch_ready_actions_are_visible_and_guarded():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "creatingApplication" in source
    assert "创建投递记录" in source
    assert "creatingApplicationEvent" in source
    assert "创建跟进事件" in source
    assert "/applications" in source
    assert "/events" in source
    assert "查看导出失败原因" in source
    assert "downloadExport" in source
    assert "operationBusy" in source
    assert "setOperationBusy" in source
    assert "disabled={operationBusy" in source
    assert "Failed to fetch" in source
    assert "后端服务不可访问" in source


def test_frontend_hardened_workflows_have_crud_cleanup_actions():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    required_fragments = [
        "deleteResume",
        "updateVersion",
        "deleteSuggestion",
        "cleanupGeneratedRecords",
        "/generated-records/cleanup",
        "/evidence-items/${item.id}/restore",
        "/evidence-items/${item.id}",
        "/applications/${item.id}",
        "/application-events/${event.id}",
        "/pdf-exports/${item.id}",
        "清理历史建议",
        "删除建议",
        "恢复素材",
        "删除导出记录",
    ]
    for fragment in required_fragments:
        assert fragment in source


def test_frontend_generated_ai_content_has_delete_actions():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    required_fragments = [
        "deleteStrategyReport",
        "/strategy-reports/${report.id}",
        "删除策略报告",
        "deleteJobPriorityScore",
        "/job-priority-scores/${score.id}",
        "岗位优先级已删除",
        "deleteInterviewPrepPack",
        "/interview-prep-packs/${pack.id}",
        "删除准备包",
        "deleteEvidenceCandidate",
        "/evidence-candidates/${candidate.id}",
        "删除候选",
    ]
    for fragment in required_fragments:
        assert fragment in source

    assert "result-toolbar" in css


def test_frontend_interview_prep_delete_is_optimistic_and_scoped():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    delete_body = source.split("async function deleteInterviewPrepPack(pack)", 1)[1].split("return (", 1)[0]

    assert "setInterviewPrepPacks((current) => current.filter((item) => item.id !== pack.id))" in delete_body
    assert "await refreshInterviewPrepPacksData();" in delete_body
    assert "setInterviewPrepPacks(previousPacks);" in delete_body
    assert "await reload();" not in delete_body
    assert "正在删除面试准备包..." in delete_body


def test_frontend_ai_runtime_experience_copy_and_actions():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    required_source = [
        "AiRunStatus",
        "AI 正在思考",
        "准备上下文",
        "调用模型",
        "校验输出",
        "保存结果",
        "缓存命中",
        "耗时",
        "流式生成中",
        "回退同步重试",
        "/ai/runtime-status",
        "/ai/cache",
        "/strategy-reports/stream",
        "/interview-prep-packs/stream",
    ]
    for fragment in required_source:
        assert fragment in source

    for fragment in ["ai-run-status", "ai-skeleton", "stream-panel"]:
        assert fragment in css

    forbidden = ["完整 prompt", "Redis key", "API key：", "数据库连接串："]
    for fragment in forbidden:
        assert fragment not in source


def test_frontend_user_visible_copy_is_localized_and_hides_internal_enums():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "const STATUS_LABELS" in source
    assert "const AI_STATUS_LABELS" in source
    assert "服务商" in source
    assert "模型" in source
    assert "项目经历" in source
    assert "工作经历" in source
    assert "技能" in source

    forbidden_visible_fragments = [
        'eyebrow="Overview"',
        'eyebrow="Jobs"',
        'eyebrow="Resume Studio"',
        ">Profile<",
        ">Projects<",
        ">Experience<",
        ">Skills<",
        "provider:",
        "model:",
        "ai_call_id:",
        "调用编号",
        "来源 URL",
    ]
    for fragment in forbidden_visible_fragments:
        assert fragment not in source


def test_frontend_custom_select_stays_anchored_and_selected_text_is_readable():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "custom-select-value" in source
    assert ".custom-select-trigger .custom-select-value" in css
    assert "font-size: 17px" in css
    assert ".custom-select-menu" in css
    assert "position: absolute" in css
    assert "top: calc(100% + 6px)" in css
    assert ".strategy-context.panel" in css
    assert "overflow: visible" in css


def test_frontend_initial_load_keeps_available_page_data_when_one_endpoint_fails():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "async function loadResource" in source
    assert "初始化部分接口加载失败" in source
    assert 'loadResource("/resumes", setResumes, [])' in source
    assert 'loadResource("/config/status", setConfigStatus, null)' in source
    bootstrap_body = source.split("async function bootstrapLoadAll()", 1)[1].split("function reconcileActiveTasks", 1)[0]
    assert "Promise.all([" not in bootstrap_body
    assert "Promise.allSettled([" in bootstrap_body


def test_frontend_initial_load_prioritizes_dashboard_and_backgrounds_noncritical_data():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    bootstrap_body = source.split("async function bootstrapLoadAll()", 1)[1].split("async function refreshDashboardData", 1)[0]

    assert "async function loadDashboardCriticalData()" in source
    assert "async function loadSecondaryStartupData()" in source
    assert "await loadDashboardCriticalData();" in bootstrap_body
    assert "loadSecondaryStartupData();" in bootstrap_body
    assert "await loadSecondaryStartupData();" not in bootstrap_body
    assert 'loadResource("/strategy-reports", setStrategyReports, [])' not in source.split("async function loadDashboardCriticalData()", 1)[1].split("async function loadSecondaryStartupData", 1)[0]
    assert 'loadResource("/evidence-items"' not in source.split("async function loadDashboardCriticalData()", 1)[1].split("async function loadSecondaryStartupData", 1)[0]


def test_resume_preview_overflow_measurement_is_debounced():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    resume_body = source.split("function ResumeStudio", 1)[1].split("async function saveResume", 1)[0]

    assert "window.setTimeout(() =>" in resume_body
    assert "window.clearTimeout(timer)" in resume_body
    assert "}, 120);" in resume_body


def test_settings_page_contains_launch_readiness_details():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")

    assert "静态资源" in source
    assert "前端构建" in source
    assert "导出目录" in source
    assert "PDF 导出目录" in source
    assert "生产环境变量" in source
    assert "上线检查" in source


def test_packaged_smoke_script_covers_all_desktop_pages():
    script = (ROOT / "backend" / "scripts" / "packaged_smoke.py").read_text(encoding="utf-8")

    for route in ["#dashboard", "#jobs", "#resume-studio", "#strategy", "#evidence", "#applications", "#settings"]:
        assert route in script
    assert "--dump-dom" in script
    assert "Internal Server Error" in script
    assert "Uncaught" in script


def test_launch_documentation_contains_executable_checks_without_secrets():
    docs = [
        (ROOT / "README.md").read_text(encoding="utf-8"),
        (ROOT / "backend" / "app" / "README.md").read_text(encoding="utf-8"),
        (ROOT / "frontend" / "README.md").read_text(encoding="utf-8"),
        (ROOT / "docs" / "launch-checklist.md").read_text(encoding="utf-8"),
    ]
    combined = "\n".join(docs)

    assert "python -m backend.scripts.packaged_smoke" in combined
    assert "backend/.venv/bin/pytest -q" in combined
    assert "npm run build" in combined
    assert "AI_OUTPUT_MODE=strict" in combined
    assert "secret storage" in combined
    assert "Failed to fetch" in combined
    assert "PDF 下载失败" in combined
    forbidden = [
        "sk-live-",
        "tvly-live-",
        "AKIA",
        "aliyun-access-key-secret",
        "postgresql://user:plain-password@",
    ]
    for item in forbidden:
        assert item not in combined
