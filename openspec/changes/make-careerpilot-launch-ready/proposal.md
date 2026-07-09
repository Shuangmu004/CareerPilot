## Why

CareerPilot 已经具备岗位、简历、策略、素材、投递和配置页面，但上线前还需要把“看起来有功能”推进到“用户每个入口都能完成真实闭环”。当前风险是部分页面只做到局部接口可用，缺少全链路验收、失败恢复、生产门禁和可操作空状态，上线后容易出现按钮无反馈、页面空白、导出不可下载或配置错误难排查。

## What Changes

- 对所有桌面页面做上线可用性收敛：Dashboard、Jobs、Resume Studio、Strategy、Evidence、Applications、Settings 的主要按钮和状态入口都必须可点击、可反馈、可恢复。
- 增加“无死按钮/无空占位”验收：所有按钮、表单、筛选、生成、导出、下载、归档、恢复、复制、回滚、确认、拒绝等入口必须有真实处理逻辑或明确禁用原因。
- 补齐生产部署门禁：启动前检查 Postgres、AI provider、strict 输出策略、前端同源 API、静态资源、PDF 导出目录和必要环境变量。
- 补齐端到端用户流程：从创建岗位和简历，到 AI 分析、生成定制版本、导出 PDF、生成策略、维护素材、创建投递记录和跟进事件。
- 增加前端错误处理和空状态动作：网络失败、AI 失败、数据不足、404、validation error 都要展示可理解信息，并提供下一步动作。
- 增加上线验收测试：API contract、服务层、前端静态、构建、打包同源页面、关键页面截图和无横向滚动检查。
- 更新文档，形成本地打包、生产部署、验收命令和故障排查说明。

## Capabilities

### New Capabilities

- `launch-readiness-gates`: 上线前配置、依赖、构建产物、健康检查和生产模式门禁。
- `end-to-end-workflow-completeness`: 所有核心求职工作流从前端操作到后端数据持久化都形成真实闭环。
- `actionable-ui-states`: 页面空状态、错误状态、加载状态、禁用状态和成功状态都可理解且可继续操作。
- `production-acceptance-verification`: 用自动化测试和本地打包验证确认上线质量，不依赖人工猜测。

### Modified Capabilities

无。

## Impact

- 前端：`frontend/src/main.jsx`、`frontend/src/styles.css`、前端静态测试、构建配置和同源 API 行为。
- 后端：FastAPI 路由、服务层错误处理、配置健康检查、PDF 导出、静态资源服务、生产启动门禁。
- 数据：不引入演示业务数据；继续使用 Postgres JSONB 作为生产业务存储，本地/测试可用 JSON store。
- AI：生产继续 strict AI-only，失败时返回明确错误，不生成占位成功结果。
- 测试：增加端到端 API contract、页面静态扫描、打包页面 smoke、关键工作流数据持久化测试。
- 文档：README、backend README、frontend README、部署检查清单和上线验收步骤。
