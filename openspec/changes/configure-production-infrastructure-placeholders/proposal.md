## Why

当前 CareerPilot 仍保留多处本地开发占位，例如前端默认 `localhost` API、Settings 页面中的 mock 描述，以及后端以本地 JSON 为主要存储。用户已经提供服务器 IP 和容器化 Redis/Postgres 部署信息，下一步需要把项目的环境配置从本地占位推进到可部署配置，但不能把数据库密码等敏感信息写入仓库。

## What Changes

- 新增生产基础设施配置能力，统一管理前端 API 地址、后端公开地址、Postgres DSN、Redis URL 等运行时配置。
- 将项目中面向用户或文档层面的本地占位描述改为可配置的生产环境说明。
- 在 `.env` 中补充服务器 IP、Postgres、Redis 相关环境变量；敏感密码只保存在本地 `.env`，不进入 OpenSpec、README 或源码。
- 后端新增配置读取和基础健康检查输出，能显示数据库/缓存配置是否存在，但不泄露密码。
- 前端 Settings 页面展示当前 API 地址和基础设施配置状态，不再写死“确定性 AI mock”这类过期描述。
- 保持当前 JSON 存储主流程不被破坏；本变更先完成配置与占位替换，不强制迁移业务数据到 Postgres。

## Capabilities

### New Capabilities

- `production-infrastructure-config`: 覆盖生产环境 IP、API 地址、Postgres/Redis 配置、敏感信息处理、健康检查和前端配置展示。

### Modified Capabilities

- 无。

## Impact

- 影响 `.env` 本地配置、后端配置读取、健康检查 API、前端 Settings 页面、README/运行说明和相关测试。
- 不把数据库密码、云密钥或 AI key 写入仓库文件。
- 不在本变更中实现完整 Postgres ORM、迁移系统、Redis 缓存业务逻辑或 Docker 部署自动化。
