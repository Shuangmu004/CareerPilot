## 1. 配置与测试准备

- [x] 1.1 增加后端配置状态测试，覆盖 APP、Postgres、Redis 已配置场景
- [x] 1.2 增加敏感信息脱敏测试，确认健康检查响应不包含数据库密码或 API key
- [x] 1.3 增加前端静态测试，确认 Settings 页面展示基础设施状态并移除旧 mock 文案

## 2. 环境变量与本地配置

- [x] 2.1 在本地 `.env` 中补充 `APP_HOST`、`VITE_API_URL`、Postgres 和 Redis 配置
- [x] 2.2 保持 `.env` 和 `.env.*` 在 `.gitignore` 中被忽略
- [x] 2.3 不将 Postgres 密码、AI key、OSS secret 或 Tavily key 写入仓库文件

## 3. 后端配置状态

- [x] 3.1 新增或扩展配置读取逻辑，解析 APP、Postgres、Redis 和 AI 运行时配置
- [x] 3.2 扩展 `/api/health` 或新增 `/api/config/status`，返回脱敏后的配置状态
- [x] 3.3 确保 Postgres/Redis 缺失时仍返回本地开发模式状态，不影响现有 JSON store
- [x] 3.4 确保配置状态响应不暴露密码、token、secret 或完整 DSN

## 4. 前端 Settings 页面

- [x] 4.1 Settings 页面读取后端配置状态接口
- [x] 4.2 展示当前 API 地址、AI provider/model、Postgres 状态和 Redis 状态
- [x] 4.3 移除“确定性 AI mock”这类过期占位文案
- [x] 4.4 保持桌面布局稳定，不引入页面级横向滚动

## 5. 文档

- [x] 5.1 更新根 README，区分本地开发和服务器环境变量配置
- [x] 5.2 更新前端 README，说明 `VITE_API_URL` 如何指向服务器 API
- [x] 5.3 文档中只使用变量名和占位说明，不写入真实密码

## 6. 验证

- [x] 6.1 运行后端测试，确认配置状态和现有 API 流程通过
- [x] 6.2 运行前端构建，确认 Settings 页面改动可构建
- [x] 6.3 手动打开 Settings 页面，确认显示服务器 API、Postgres/Redis 配置状态且不泄露密码
