# CareerPilot 上线检查

## Secret 规则

- 真实 API key、数据库密码、Redis 密码、OSS key 只能放在 `.env`、服务器环境变量或部署平台 secret storage。
- 不要把 secret 写入 README、OpenSpec、截图、测试 fixture、前端源码或构建产物。
- 对外展示配置时只展示是否配置、host、port、database、user 等非敏感字段。

## 环境变量

生产环境最低要求：

```env
APP_ENV=production
CAREERPILOT_STORE=postgres
DATABASE_URL=postgresql://用户名:<password>@数据库地址:5432/数据库名
AI_PROVIDER=dashscope
DASHSCOPE_API_KEY=真实密钥
AI_OUTPUT_MODE=strict
VITE_API_URL=/api
```

Redis 可配置但当前不是核心业务阻塞项：

```env
REDIS_URL=redis://数据库地址:6379/0
```

## 构建与启动

```bash
backend/.venv/bin/pytest -q
backend/.venv/bin/pytest tests/test_frontend_static.py -q
cd frontend && npm run build
cd ..
backend/.venv/bin/uvicorn backend.app.main:app --host 0.0.0.0 --port 8080
```

## Smoke 验证

```bash
python -m backend.scripts.packaged_smoke --base-url http://127.0.0.1:8080
```

手动检查 Settings 页面：

- Postgres 门禁通过
- AI Provider 门禁通过
- AI 输出策略为 strict
- 前端构建存在
- 静态资源存在
- PDF 导出目录可写

## 常见故障定位

- `Failed to fetch`：检查前端是否同源 `/api`，后端服务是否运行，反向代理是否转发 `/api`。
- AI 失败：检查 provider、key、模型名、base URL 和 strict 输出模式。生产失败不能降级成占位成功。
- Postgres 失败：检查 `DATABASE_URL`、防火墙、端口、账号权限和 `CAREERPILOT_STORE=postgres`。
- 前端空白：先运行 `npm run build`，再检查 `frontend/dist/index.html` 和 `frontend/dist/assets`。
- PDF 下载失败：检查 `backend/exports` 权限，以及 Playwright Chromium 或系统 Chrome。
