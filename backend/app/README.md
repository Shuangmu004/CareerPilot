# CareerPilot 后端

这是 CareerPilot 的 Python FastAPI 后端，负责岗位 JD 分析、结构化简历、AI 建议、PDF 导出记录、投递追踪和 AI 求职策略。

## 本地运行

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

默认本地开发可以使用 JSON store；生产环境必须配置 Postgres relational store，不会自动写入示例岗位、示例简历或导出文件。

## 生产门禁

生产环境建议使用：

```bash
APP_ENV=production
CAREERPILOT_STORE=postgres
DATABASE_URL=postgresql://用户名:<password>@数据库地址:5432/数据库名
REDIS_URL=redis://:<password>@Redis地址:6379/0
AI_PROVIDER=dashscope
DASHSCOPE_API_KEY=真实密钥
AI_OUTPUT_MODE=strict
```

`/api/config/status` 会返回脱敏 readiness：Postgres、AI Provider、AI Key、AI 输出策略、前端构建、静态资源和 PDF 导出目录。`/api/config/health` 会返回 Postgres、Redis、AI 配置和导出目录健康状态。接口不会返回数据库密码、AI key、OSS key 或完整连接串。

## Postgres relational schema

初始化数据库：

```bash
python -m backend.scripts.init_db
```

脚本会幂等创建显式业务表，包括 `careerpilot_jobs`、`careerpilot_job_analyses`、`careerpilot_resumes`、`careerpilot_resume_versions`、`careerpilot_applications`、`careerpilot_application_events`、`careerpilot_match_reports`、`careerpilot_ai_suggestions`、`careerpilot_strategy_reports`、`careerpilot_job_priority_scores`、`careerpilot_interview_prep_packs`、`careerpilot_evidence_items`、`careerpilot_evidence_candidates`、`careerpilot_evidence_usages`、`careerpilot_pdf_exports` 和 `careerpilot_ai_call_records`。

从确认过的旧 JSON 导入：

```bash
python -m backend.scripts.import_json_to_postgres --json /path/to/confirmed-careerpilot.json
```

导入脚本先用 `ApiState` 校验 JSON，再按业务表主键 upsert。重复运行不会产生重复记录，输出只包含集合计数，不输出 DSN 或密码。回滚时保留原始 JSON 文件，修复数据库后可重复执行初始化和导入脚本。

## AI 运行体验

长耗时 AI 工作流支持 SSE 过程流，默认开启：

```bash
AI_STREAMING_ENABLED=true
AI_CACHE_ENABLED=true
AI_CACHE_TTL_SECONDS=1800
REDIS_URL=redis://:<password>@Redis地址:6379/0
```

Redis 只作为运行时层，承载 AI 精确缓存、短 TTL 生成锁和轻量限流计数，不作为业务事实来源。缓存 key 会包含工作流、provider、model、prompt/schema 版本和输入数据版本。缓存不可用、缓存值非法或 schema 版本不匹配时，后端会丢弃缓存并继续调用真实 AI provider，不会生成 rules/fallback 占位结果。

如果上线经过 Nginx 或其他反向代理，策略报告和面试准备包的 SSE endpoint 需要关闭响应缓冲，否则浏览器会等模型全部结束后才看到内容。Nginx 示例：

```nginx
location /api/strategy-reports/stream {
    proxy_pass http://127.0.0.1:8080;
    proxy_buffering off;
    proxy_cache off;
    add_header X-Accel-Buffering no;
}

location /api/interview-prep-packs/stream {
    proxy_pass http://127.0.0.1:8080;
    proxy_buffering off;
    proxy_cache off;
    add_header X-Accel-Buffering no;
}
```

## AI 任务 worker

Web 服务只创建任务和提供 SSE 观察通道；实际 AI 调用由 worker 消费 Redis 队列执行：

```bash
APP_ENV=production CAREERPILOT_STORE=postgres AI_OUTPUT_MODE=strict python -m backend.app.task_worker
```

worker 支持以下运行参数：

```env
AI_WORKER_CONCURRENCY=2
AI_PROVIDER_CONCURRENCY=2
AI_USER_CONCURRENCY=1
AI_QUEUE_MAX_PENDING=200
AI_TASK_TIMEOUT_SECONDS=120
AI_TASK_RETRY_COUNT=0
AI_TASK_EVENT_TTL_SECONDS=3600
AI_TASK_USE_REDIS=true
```

Postgres 是 `ai_tasks`、业务产物和 `ai_call_records` 的事实来源。Redis 只负责队列、stream 事件、claim/并发 Lua 原子操作、锁和限流计数。旧 JSON 导入 Postgres 时会跳过 `ai_tasks`，避免把本地 transient 队列状态带入生产。

排障顺序：

- `/api/ai/runtime-status` 查看 `tasks.queue_depth`、active task 数和 Redis 状态。
- 队列堆积时先确认 worker 是否运行，再看 provider 限流和 `AI_WORKER_CONCURRENCY`。
- SSE 中断只影响前端观察，不会取消 worker；浏览器恢复后会按 last event id 续读。
- Redis 事件过期时 SSE 会返回 Postgres 任务快照，前端仍能知道任务终态。

## PDF 导出目录

导出文件写入 `backend/exports`。上线前确认该目录可写，并确认服务器安装 Playwright Chromium 或系统 Chrome。导出失败时后端会保存 failed export record 和脱敏错误，前端不应把失败显示成成功。

## 说明

- 生产环境的 JD 分析、匹配报告、简历建议、策略报告、岗位优先级和面试准备包必须使用真实 AI provider。mock provider 仅用于测试或显式非生产开发。
- 策略相关 API 包括 `/api/strategy-reports`、`/api/job-priority-scores` 和 `/api/interview-prep-packs`。
- 策略相关记录会持久化为 `strategy_reports`、`job_priority_scores` 和 `interview_prep_packs` 集合，并关联 AI call record。
- 素材库 API 包括 `/api/evidence-items`、`/api/evidence-items/{id}/usage`、`/api/evidence-candidates/extract` 和 `/api/evidence-candidates/{id}/accept|reject`。
- 素材库新增三类持久化集合：`evidence_items` 保存用户确认素材，`evidence_candidates` 保存 AI 抽取的待确认候选，`evidence_usages` 保存素材被简历建议、策略报告和面试准备包引用的位置。
- AI 抽取失败、数据不足或返回非法结构时不会生成占位候选；生产环境仍拒绝 mock provider。
- PDF 导出当前先生成与预览同源的 HTML 文件；接入 Playwright 后可替换为真实 PDF 文件输出。

## 打包 smoke

前端构建并由 FastAPI 服务后，可以运行：

```bash
python -m backend.scripts.packaged_smoke --base-url http://127.0.0.1:8080
```

该脚本会用 headless Chrome 打开 Dashboard、Jobs、Resume Studio、Strategy、Evidence、Applications 和 Settings，检查页面标题、空白 root、`Internal Server Error` 和未捕获错误。
