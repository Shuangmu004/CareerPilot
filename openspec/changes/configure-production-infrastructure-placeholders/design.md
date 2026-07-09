## Context

CareerPilot 当前是本地开发形态：

- 前端默认 API 地址为 `http://localhost:8000/api`。
- README 和 Settings 页面仍偏向本地运行说明。
- 后端业务数据仍使用本地 JSON store。
- AI 配置已经开始通过 `.env` 管理，但生产服务器、Postgres 和 Redis 尚未纳入统一配置。

用户提供的服务器 IP 为 `117.72.105.142`，Postgres 暴露 `5432`，Redis 暴露 `6379`。数据库用户名和库名可以作为非敏感配置记录；数据库密码必须只进入本地 `.env` 或部署环境变量，不能进入源码、README 或 OpenSpec。

## Goals / Non-Goals

**Goals:**

- 将生产服务器 IP、API 地址、Postgres DSN、Redis URL 纳入 `.env` 配置。
- 后端提供安全的运行时配置摘要和健康检查，不泄露密码。
- 前端 Settings 页面展示当前 API 地址、AI provider、数据库/缓存配置状态。
- README 更新为本地与服务器两套运行方式，去掉误导性的 mock 占位描述。
- 保持当前本地 JSON store 可继续工作。

**Non-Goals:**

- 不把业务数据从 JSON 迁移到 Postgres。
- 不实现 SQLAlchemy、Alembic、连接池或 Redis 缓存业务逻辑。
- 不把数据库密码、AI key、OSS secret 写入仓库文件。
- 不自动执行 Docker 命令或远程部署命令。
- 不改变已完成的简历编辑、PDF 导出、AI 匹配报告核心流程。

## Decisions

### 配置统一走 `.env`，源码只读取变量名

建议新增或补充变量：

- `APP_HOST=117.72.105.142`
- `VITE_API_URL=http://117.72.105.142:8000/api`
- `POSTGRES_HOST=117.72.105.142`
- `POSTGRES_PORT=5432`
- `POSTGRES_USER=myuser`
- `POSTGRES_DB=mydb`
- `POSTGRES_PASSWORD=<仅本地 .env 保存>`
- `DATABASE_URL=postgresql://myuser:<password>@117.72.105.142:5432/mydb`
- `REDIS_HOST=117.72.105.142`
- `REDIS_PORT=6379`
- `REDIS_URL=redis://117.72.105.142:6379/0`

理由：项目仍在开发阶段，使用 `.env` 成本最低，也符合当前 DashScope 配置方式。源码和文档只说明变量，不写明密码。

### 先做配置与健康检查，不做存储迁移

后端新增配置摘要，例如：

```json
{
  "appHost": "117.72.105.142",
  "database": {"configured": true, "host": "117.72.105.142", "port": 5432, "database": "mydb"},
  "redis": {"configured": true, "host": "117.72.105.142", "port": 6379},
  "ai": {"provider": "dashscope", "model": "qwen-max"}
}
```

理由：完整 Postgres/Redis 接入会牵涉数据模型、迁移、连接错误、测试隔离和部署运维。当前用户要求是替换占位和接入已有 IP，先完成配置可见性更稳。

### 前端不写死 IP，仍使用 `VITE_API_URL`

前端默认值可以保留本地开发地址，但生产运行应通过 `.env` 或构建环境注入 `VITE_API_URL`。Settings 页面显示实际 API 地址和后端返回的配置状态。

理由：如果把 IP 写死进 `main.jsx`，本地开发、服务器部署和后续域名切换都会变麻烦。

### 密码与密钥不进入 OpenSpec

本变更不会把 Postgres 密码、DashScope key、Tavily key、OSS secret 写进 proposal/design/spec/tasks。实现阶段可以写入本地 `.env`，但 `.env` 必须被 `.gitignore` 忽略。

## Risks / Trade-offs

- [Risk] 用户以为配置了 Postgres 就已经迁移数据。→ Mitigation: UI 和 README 明确“已配置连接信息”和“当前仍使用 JSON store”。
- [Risk] 密码进入仓库。→ Mitigation: `.gitignore` 保持忽略 `.env` 和 `.env.*`，文档只写变量名。
- [Risk] 服务器端口暴露在公网存在安全风险。→ Mitigation: 文档提醒生产环境应限制安全组来源 IP、使用强密码，并优先通过后端内网连接数据库。
- [Risk] 前端构建时没有注入 `VITE_API_URL`。→ Mitigation: Settings 页面显示当前 API 地址，README 给出明确启动命令。

## Migration Plan

1. 补充 `.env` 中的 APP、Postgres、Redis 配置。
2. 新增后端配置读取模块或扩展现有配置读取逻辑。
3. 扩展 `/api/health` 或新增 `/api/config/status`，返回脱敏配置状态。
4. 前端 Settings 页面读取并展示配置状态。
5. 更新 README 和前端 README，替换本地占位说明。
6. 添加测试，确保配置状态不泄露密码且前端文案不再描述旧 mock 状态。

回滚方式：移除新增环境变量后，项目仍回到本地开发默认值和 JSON store。

## Open Questions

- 服务器上的后端是否也会通过 `http://117.72.105.142:8000` 对外暴露，还是后续会配置域名和 Nginx 反向代理？
- Postgres/Redis 是否允许公网直连，还是只允许服务器本机/内网访问？
