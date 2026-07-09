## 1. 回归测试与审计基线

- [x] 1.1 增加 API contract 测试，覆盖简历删除、简历版本更新、AI 建议过滤/删除/清理、素材恢复/删除、投递详情/删除、投递事件详情/更新、PDF 导出记录删除
- [x] 1.2 增加服务层测试，确认删除简历时有关联记录会被拒绝，清理历史生成数据不会删除岗位、简历、素材和投递
- [x] 1.3 增加 AI-only 测试，确认简历建议必须产生非空 `ai_call_id`，AI 失败时不保存规则建议或假成功结果
- [x] 1.4 增加历史污染数据测试，构造 `ai_call_id = null` 的建议和 `rules/fallback` 记录，确认清理接口返回数量并移除正式展示污染项
- [x] 1.5 增加前端静态审计测试，禁止用户可见文案直接展示 `Overview`、`Jobs`、`Resume Studio`、`Profile`、`Projects`、`Experience`、`Skills`、`saved`、`fallback`、`rules`
- [x] 1.6 增加前端动作矩阵测试，确认现有页面的编辑、删除、归档、恢复、复制、重命名、回滚、下载、清理按钮都绑定真实 API 或真实文件动作
- [x] 1.7 运行新增聚焦测试并确认 RED 失败来自真实缺口

## 2. 后端 CRUD 与清理接口

- [x] 2.1 为简历增加安全删除 service 和 `DELETE /api/resumes/{resume_id}`，有关联版本、投递或导出时返回中文错误
- [x] 2.2 为简历版本增加内容更新 service 和 `PUT /api/resume-versions/{version_id}`，支持更新标题、内容、模板设置和目标岗位
- [x] 2.3 为 AI 建议增加按简历版本/目标岗位/状态过滤的列表参数
- [x] 2.4 为 AI 建议增加 `DELETE /api/suggestions/{suggestion_id}` 和批量清理不可追踪建议接口
- [x] 2.5 为素材增加恢复归档和硬删除接口，硬删除前检查引用关系并返回中文错误
- [x] 2.6 为投递增加 `GET /api/applications/{application_id}` 和 `DELETE /api/applications/{application_id}`，删除时同步清理投递事件
- [x] 2.7 为投递事件增加 `GET /api/application-events/{event_id}` 和 `PUT /api/application-events/{event_id}`
- [x] 2.8 为 PDF 导出记录增加删除接口，清理可控导出文件并保留失败原因
- [x] 2.9 为生成型 AI 记录增加清理 service，覆盖不可追踪建议和明确 `rules/fallback` 的历史正式展示污染项
- [x] 2.10 增强 `/api/config/status` 和 `/api/config/health`，返回历史不可追踪建议数量、降级输出数量和 AI strict 状态

## 3. AI-only 生成链路加固

- [x] 3.1 重构 `generate_suggestions`，移除非 production 规则建议分支，正式接口始终调用真实 AI provider
- [x] 3.2 确认简历建议 AI 成功时保存 `AiCallRecord`，每条建议写入非空 `ai_call_id`、provider、model 和证据引用
- [x] 3.3 确认简历建议 AI 失败时只保存失败调用记录，不写入任何建议
- [x] 3.4 审计 JD 分析、匹配报告、策略报告、岗位优先级、面试准备包和素材抽取，确保 strict 下失败不生成 fallback 正式结果
- [x] 3.5 调整前端展示逻辑，`rules/fallback` 或缺少 `ai_call_id` 的生成型记录不得显示为正式 AI 成功
- [x] 3.6 增加真实 DashScope smoke 命令说明或脚本入口，验证 key 可用但不把 key 写入源码或 Markdown

## 4. 前端现有页面链路补齐

- [x] 4.1 在简历工作台接入简历删除、版本更新、版本复制、重命名、回滚、删除和建议删除/清理入口
- [x] 4.2 在简历工作台只展示当前简历/当前版本相关的真实 AI 建议，并显示中文“服务商、模型、调用编号”
- [x] 4.3 在素材页接入编辑、恢复归档、删除、查看引用和中文错误反馈
- [x] 4.4 在投递页接入投递详情、删除、事件编辑、事件删除和状态中文映射
- [x] 4.5 在导出记录区接入导出下载、删除记录、失败原因展示和中文状态映射
- [x] 4.6 在岗位和匹配报告区域接入已有删除、归档、恢复、重试和清理历史降级记录入口
- [x] 4.7 在策略页对历史降级/不可追踪结果显示清理或不可用提示，不作为正式 AI 成果展示
- [x] 4.8 为所有新增和已有长耗时动作增加 loading/disabled 状态，避免重复提交
- [x] 4.9 确认前端默认 API 仍为同源 `/api`，不重新引入公网 API 地址

## 5. 中文化与桌面体验

- [x] 5.1 建立前端中文展示映射，覆盖投递状态、建议状态、候选素材状态、导出状态、AI 输出状态和内部枚举
- [x] 5.2 将导航、页头、eyebrow、按钮、空状态、错误提示和 Settings 文案统一改为中文
- [x] 5.3 将简历 A4 预览和导出模板标题改为“个人简介、项目经历、工作经历、技能”
- [x] 5.4 将 `provider`、`model`、`ai_call_id`、`fallback`、`rules` 等用户可见标签改为中文说明
- [x] 5.5 检查 1440px 和 1728px 桌面视口下无横向滚动、文本溢出、按钮遮挡或布局错乱

## 6. 数据清理与迁移安全

- [x] 6.1 增加后端清理函数的 dry-run 能力，返回将清理的不可追踪建议和降级输出数量
- [x] 6.2 增加实际清理接口，执行后返回已清理数量，并记录清理结果
- [x] 6.3 在 Settings 页面展示 dry-run 数量和清理按钮，清理前用中文提示不会删除真实简历、岗位、素材和投递
- [x] 6.4 对当前 Postgres 数据执行一次清理验证，确认 `ai_call_id = null` 的建议不再出现在简历工作台
- [x] 6.5 确认 `.env` 和真实 key 不进入 README、OpenSpec、源码、测试快照或截图

## 7. 验收验证

- [x] 7.1 运行后端全量测试 `backend/.venv/bin/pytest -q`
- [x] 7.2 运行前端静态测试 `backend/.venv/bin/pytest tests/test_frontend_static.py -q`
- [x] 7.3 运行 API contract 测试 `backend/.venv/bin/pytest tests/test_api_contract.py -q`
- [x] 7.4 运行前端构建 `npm run build`
- [x] 7.5 启动 8080 同源服务并运行 packaged smoke，覆盖所有 hash 页面
- [x] 7.6 生成并检查桌面截图，覆盖简历工作台、素材、投递、设置和策略页面
- [x] 7.7 验证真实 DashScope 调用可用，且简历建议生成后有非空 `ai_call_id`
- [x] 7.8 运行 OpenSpec apply instructions，确认任务全部完成
- [x] 7.9 清理临时截图、临时导出文件和测试数据，确认仓库没有新增真实 secret
