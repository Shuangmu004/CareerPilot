# CareerPilot

CareerPilot 是一个 AI 求职工作助手 Web 项目，目标是帮助求职者完成岗位 JD 分析、结构化简历编辑、AI 优化建议、A4 预览、PDF 导出、投递追踪和求职策略决策。

## 技术栈

- 前端：React + JavaScript + Vite
- 后端：Python + FastAPI + Pydantic
- 数据：生产 Postgres 显式业务表持久化，本地/测试可使用 JSON store
- PDF：HTML/CSS 简历模板 + 服务端 Playwright/Chromium

## 本地开发

后端：

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

前端：

```bash
cd frontend
npm install
npm run dev
```

访问 `http://localhost:5173`。

## 本地打包运行配置

前后端一起打包运行时，浏览器访问 `http://localhost:8080`，前端通过同源 `/api` 调后端，不再写公网 API 地址。本地 `.env` 仍可配置远程 Postgres、Redis 和 AI provider。`.env` 已被 `.gitignore` 忽略，密码和密钥不要写入 README、OpenSpec 或源码。

```env
APP_HOST=localhost
VITE_API_URL=http://localhost:8080/api

POSTGRES_HOST=服务器IP或内网地址
POSTGRES_PORT=5432
POSTGRES_USER=数据库用户名
POSTGRES_DB=数据库名
POSTGRES_PASSWORD=数据库密码
DATABASE_URL=postgresql://用户名:<password>@服务器IP或内网地址:5432/数据库名
CAREERPILOT_STORE=postgres

REDIS_HOST=服务器IP或内网地址
REDIS_PORT=6379
REDIS_URL=redis://服务器IP或内网地址:6379/0

APP_ENV=production
AI_OUTPUT_MODE=strict
AI_PROVIDER=dashscope
AI_API_KEY=填入真实 AI Key
```

生产环境必须使用 Postgres relational store、真实 AI provider、真实 AI key 和 `AI_OUTPUT_MODE=strict`。后端提供 `/api/config/status` 返回脱敏配置状态。该接口只说明 Postgres/Redis 是否已配置、当前业务 store 是否启用 Postgres，不会返回数据库密码、AI key 或其他 secret。

## 上线前验收清单

上线前按下面顺序执行，任何一步失败都先修复再继续：

```bash
backend/.venv/bin/pytest -q
backend/.venv/bin/pytest tests/test_frontend_static.py -q
cd frontend && npm run build
```

打包后启动同源服务：

```bash
APP_ENV=production CAREERPILOT_STORE=postgres AI_OUTPUT_MODE=strict backend/.venv/bin/uvicorn backend.app.main:app --host 0.0.0.0 --port 8080
```

另起一个或多个 worker 进程消费 AI 任务队列：

```bash
APP_ENV=production CAREERPILOT_STORE=postgres AI_OUTPUT_MODE=strict python -m backend.app.task_worker
```

推荐生产进程布局是：1 个 FastAPI Web 服务、至少 1 个 AI worker、Postgres 作为业务事实来源、Redis 作为队列/事件流/锁/限流运行时。Web 进程只负责创建 durable `ai_tasks` 记录和返回 `task_id`；worker 从 Redis 队列领取任务，最终结果写回 Postgres。

服务启动后执行 packaged smoke：

```bash
python -m backend.scripts.packaged_smoke --base-url http://127.0.0.1:8080
```

Settings 页面里的“上线检查”必须通过。重点检查 Postgres、AI Provider、AI Key、AI 输出策略、前端构建、静态资源和 PDF 导出目录。

## AI 输出策略

生产环境必须使用 `AI_OUTPUT_MODE=strict`。在 strict 模式下，JD 分析、匹配报告、简历建议、求职策略报告、岗位优先级和面试准备包都必须走真实 AI provider；如果 AI 接口超时、限流、配置错误或返回结构不合法，页面会显示明确失败或错误，不会把规则结果包装成正式 AI 输出。

开发和测试环境可以使用 `AI_OUTPUT_MODE=fallback`，这样 AI 不可用时仍会生成规则降级报告，方便本地开发和诊断。设置页会展示当前 AI 输出策略，便于上线前检查。

## AI 任务队列与并发

长耗时 AI 工作流使用异步任务队列。前端提交任务后立即得到 `task_id`，右下角任务托盘通过 SSE 订阅 `/api/ai-tasks/{task_id}/events`，断网或刷新后会用最后事件 ID 续读。

常用环境变量：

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

Redis 职责只限运行时：任务队列、短期事件流、claim/并发 Lua 原子操作、锁和限流计数。Postgres 仍然保存 `ai_tasks`、业务结果和 `ai_call_records`，因此 SSE 断开不会取消后端任务，Redis 事件过期时也能回退到 Postgres 任务快照。

## 求职素材库

Evidence 页面用于维护用户确认过的真实素材，包括项目证据、技能证据、STAR 故事、量化成果和个人亮点。AI 可以从已有简历、匹配报告、策略报告和面试准备包中抽取候选素材，但候选必须由用户确认或编辑后确认，才会进入正式素材库。

后续简历建议、策略报告和面试准备包会读取未归档的正式素材，并通过 `evidence_item_ids` 和 usage 记录保留引用关系。没有可用素材时，系统不会编造素材 id，也不会把候选素材当成事实使用。

## Postgres 持久化

初始化数据库表：

```bash
source backend/.venv/bin/activate
python -m backend.scripts.init_db
```

脚本会创建 `careerpilot_jobs`、`careerpilot_resumes`、`careerpilot_applications`、`careerpilot_ai_call_records` 等显式业务表，并为 `job_id`、`resume_id`、`application_id`、`status`、`source`、`provider`、`model`、`created_at` 等高频字段建立索引。复杂嵌套结构仍保存在每张表的 `payload JSONB` 中，避免在业务模型快速演进时过度拆表。

把用户确认保留的 JSON 数据导入 Postgres：

```bash
python -m backend.scripts.import_json_to_postgres --json /path/to/confirmed-careerpilot.json
```

导入脚本先通过现有 Pydantic `ApiState` 校验 JSON，再按业务表 `id` upsert，重复执行不会生成重复记录。仓库自带的 `backend/data/careerpilot.json` 保持空 API state，不作为生产初始化数据。只有在确认文件中是真实用户数据时才导入。

回滚预期：保留原始 JSON 文件；如果初始化或导入失败，修复数据库权限/连接后重复执行脚本。不要在生产启动时自动导入 JSON，避免覆盖真实数据。

## 常见故障

- 任务一直排队：确认 worker 进程已启动，检查 `/api/ai/runtime-status` 的 `tasks.queue_depth` 和 worker 日志。
- 任务反复失败：检查 AI provider、模型名、API key、`AI_OUTPUT_MODE=strict` 和 provider 限流；错误信息会写入任务详情但不会泄露密钥。
- 前端流式显示中断：通常是 SSE 网络断开或代理缓冲；任务不会被取消，恢复网络后任务托盘会续读事件。
- Redis 不可用：生产环境必须修复 Redis；本地开发可使用内存 fallback，但不能用于多进程生产。

- `Failed to fetch`：前端无法访问后端。打包部署应使用同源 `/api`，确认后端运行在访问域名下，或本地 Vite proxy 指向 `http://localhost:8000`。
- AI 失败：生产环境不会降级成占位成功结果。检查 `AI_PROVIDER`、真实 API key、base URL、模型名和 `AI_OUTPUT_MODE=strict`。
- Postgres 连接失败：检查 `CAREERPILOT_STORE=postgres`、`DATABASE_URL`、防火墙和数据库账号权限。错误信息会脱敏，不会显示密码。
- 前端 dist 缺失：运行 `cd frontend && npm run build`，确认 `frontend/dist/index.html` 和 `frontend/dist/assets` 存在。
- PDF 下载失败：检查 `backend/exports` 是否可写，确认服务器具备 Playwright Chromium 或系统 Chrome。

## 当前实现

- 岗位机会 CRUD 与 JD 分析 API
- 结构化简历 API、简历版本和版本历史
- DashScope/OpenAI-compatible AI 匹配引擎，生产环境使用 strict AI-only 输出
- AI 求职策略驾驶舱：策略报告、岗位优先级评分和面试准备包
- 求职素材库：真实素材 CRUD、AI 候选抽取、用户确认和引用记录
- A4 简历预览、溢出提示和导出入口
- 投递记录 API 与管道看板
- Dashboard 汇总卡片

## 求职策略驾驶舱

Strategy 页面基于用户已经录入的真实岗位、简历版本、匹配报告、投递记录和跟进事件生成决策建议。第一版包含：

- 策略报告：判断当前更适合投什么方向、简历缺口、投递策略、风险和下一步行动。
- 岗位优先级：把目标岗位标记为 `优先投递`、`改简历后投递` 或 `暂不建议投递`。
- 面试准备包：围绕具体岗位和简历版本生成技术题、项目深挖题、行为题、自我介绍、反问问题和弱点防守。

这些能力不会自动爬取岗位，也不会自动投递。生产环境 AI 失败时返回明确错误，不生成演示策略或占位面试题。
