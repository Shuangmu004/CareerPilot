## 1. 测试先行和上线审计

- [x] 1.1 增加前端静态审计测试，扫描空 `onClick`、`href="#"`、未实现文案、demo 文案、公网 API 写死和死按钮模式
- [x] 1.2 增加页面动作矩阵测试，覆盖 Dashboard、Jobs、Resume Studio、Strategy、Evidence、Applications、Settings 的主要可见动作
- [x] 1.3 增加 API contract 测试，覆盖岗位到匹配报告、定制版本、建议、导出、策略、素材、投递和事件的完整链路
- [x] 1.4 增加生产门禁测试，覆盖 Postgres 必填、AI strict、mock provider 拒绝、静态资源缺失和 secret 脱敏
- [x] 1.5 增加 PDF 导出测试，覆盖成功下载、失败记录和下载缺失文件的稳定错误
- [x] 1.6 增加 packaged smoke 测试脚本或测试用例，访问所有 hash 页面并断言无空白、无 Internal Server Error、无未捕获错误
- [x] 1.7 增加桌面截图或 DOM 布局检查，覆盖 1440px 下关键页面无横向滚动和控件重叠
- [x] 1.8 运行新增聚焦测试并确认 RED 失败来自真实缺口

## 2. 后端上线门禁和健康检查

- [x] 2.1 增强 `/api/config/status`，返回静态资源、PDF 导出目录、AI strict、Postgres store 和生产 readiness 细项
- [x] 2.2 增强 `/api/config/health`，对 Postgres、Redis、AI 配置、导出目录给出脱敏状态和可操作错误
- [x] 2.3 确认生产环境 JSON store fallback 被拒绝，且错误信息不包含数据库连接串或密码
- [x] 2.4 确认生产环境 mock AI provider、缺失 AI key 或非 strict 输出均不能通过 readiness
- [x] 2.5 统一后端业务错误格式，确保 validation、404、insufficient-data、AI failure 都能被前端直接展示
- [x] 2.6 确认所有新增或增强状态接口不暴露 DashScope、Tavily、Amap、OSS、Postgres、Redis 等 secret

## 3. 后端核心工作流闭环

- [x] 3.1 审计并修复 Jobs 工作流：创建、分析、fit、匹配报告、重试、删除、归档、恢复都有稳定返回
- [x] 3.2 审计并修复 Resume Studio 工作流：保存、创建版本、复制、重命名、回滚、删除、建议生成、建议接受/拒绝都有持久化结果
- [x] 3.3 审计并修复 PDF 导出工作流：导出记录、文件生成、下载、失败状态、错误信息和前端打开链接一致
- [x] 3.4 审计并修复 Strategy 工作流：策略报告、岗位优先级、面试准备包在数据不足、AI 失败和成功时状态明确
- [x] 3.5 审计并修复 Evidence 工作流：创建、更新、归档、usage、候选抽取、接受、编辑后接受、拒绝都可重复使用
- [x] 3.6 审计并修复 Applications 工作流：创建投递、更新状态、跟进事件创建和删除能反映到 Dashboard
- [x] 3.7 增加幂等性或重复操作保护，避免重复点击生成明显重复或破坏性记录
- [x] 3.8 确认所有工作流在空库生产状态下返回可恢复错误，而不是 500 或空白响应

## 4. 前端可点击闭环

- [x] 4.1 梳理 `frontend/src/main.jsx` 的可见按钮和表单，建立页面动作矩阵注释或测试 fixture
- [x] 4.2 修复所有无逻辑、假成功或无反馈按钮，确保点击后调用真实 API、打开真实文件或显示明确原因
- [x] 4.3 为长耗时操作增加 loading/disabled 状态，防止重复提交并显示状态反馈
- [x] 4.4 统一 `request` 错误展示，保留后端 `detail`，避免页面静默失败或只显示 `Failed to fetch`
- [x] 4.5 补齐 Jobs 页面空状态和错误状态，引导创建真实岗位、分析 JD、生成匹配报告
- [x] 4.6 补齐 Resume Studio 页面空状态、导出失败状态和下载不可用状态
- [x] 4.7 补齐 Strategy 页面数据不足、AI 失败、生成中和生成成功状态
- [x] 4.8 补齐 Evidence 页面候选抽取失败、编辑确认、usage 查询失败和归档后刷新状态
- [x] 4.9 补齐 Applications 页面创建投递和事件管理入口，避免只允许修改已有记录
- [x] 4.10 补齐 Settings 页面生产 readiness 展示，能清楚说明未通过项和下一步

## 5. 桌面布局和打包部署验证

- [x] 5.1 确认所有页面仍只面向桌面 Web，不重新引入移动端折叠规则
- [x] 5.2 修复 1440px 和 1728px 桌面视口下的横向滚动、文本溢出和控件重叠
- [x] 5.3 确认前端默认 API 仍为同源 `/api`，Vite dev proxy 仅用于本地分离开发
- [x] 5.4 确认 FastAPI fallback 不吞掉 `/api/*` 404，不把接口错误返回成前端 index
- [x] 5.5 增加或更新 packaged smoke 命令，打包后从 `http://127.0.0.1:8080` 验证所有页面
- [x] 5.6 清理验证生成的临时截图、导出文件或测试数据，避免进入仓库业务数据

## 6. 文档和上线清单

- [x] 6.1 更新 README，增加上线前验收清单、生产环境变量、构建和启动命令
- [x] 6.2 更新 backend README，说明生产门禁、健康检查、Postgres 初始化、PDF 导出目录和故障排查
- [x] 6.3 更新 frontend README，说明同源 API、页面 smoke、无死按钮验收和桌面布局约束
- [x] 6.4 新增或更新部署检查文档，明确 secret 不进入 Markdown、OpenSpec 或源码
- [x] 6.5 记录常见故障：Failed to fetch、AI 失败、Postgres 连接失败、前端 dist 缺失、PDF 下载失败

## 7. 最终验证

- [x] 7.1 运行后端全量测试 `backend/.venv/bin/pytest -q`
- [x] 7.2 运行前端静态测试 `backend/.venv/bin/pytest tests/test_frontend_static.py -q`
- [x] 7.3 运行前端构建 `npm run build`
- [x] 7.4 运行 packaged smoke 验证所有 hash 页面
- [x] 7.5 运行关键桌面截图验证空状态和有数据状态
- [x] 7.6 运行 OpenSpec apply instructions，确认任务全部完成
- [x] 7.7 确认没有新增占位业务数据、demo 文案、secret、临时截图或临时导出文件
