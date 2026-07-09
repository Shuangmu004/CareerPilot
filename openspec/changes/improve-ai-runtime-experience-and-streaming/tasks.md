## 1. 回归测试与基线

- [x] 1.1 增加服务层测试，覆盖 AI 运行状态、耗时记录、cache_hit 记录和 Redis 不可用时继续真实 AI 调用
- [x] 1.2 增加缓存 key 测试，确认工作流类型、provider、model、prompt 版本、简历版本更新时间、岗位更新时间和素材更新时间变化都会导致缓存失效
- [x] 1.3 增加 API contract 测试，覆盖 AI runtime status、缓存状态、清空 AI 缓存和 SSE 事件格式
- [x] 1.4 增加 SSE 测试，确认成功事件顺序包含 started、calling_model、streaming、validating_output、saving_result、saved
- [x] 1.5 增加 SSE 失败测试，确认非法 JSON 或 schema 校验失败时发送 error，不保存正式业务记录
- [x] 1.6 增加前端静态测试，确认 AI 操作按钮、状态条、骨架屏、缓存命中文案、耗时文案和中文错误都存在
- [x] 1.7 运行新增聚焦测试并确认 RED 失败来自真实缺口

## 2. AI 运行状态与调用记录

- [x] 2.1 设计并实现统一 AI 运行阶段枚举，覆盖 queued、preparing_context、cache_lookup、cache_hit、calling_model、streaming、validating_output、saving_result、completed、failed
- [x] 2.2 扩展 `AiCallRecord` 或等价元信息，记录 `cache_hit`、`streaming_enabled`、`first_event_ms`、`duration_ms`、`stage` 和失败原因
- [x] 2.3 为 JD 分析、匹配报告、简历建议、策略报告、岗位优先级、面试准备包和素材抽取统一写入运行指标
- [x] 2.4 增加 AI runtime status schema 和 API，返回最近 AI 调用耗时、失败数量、缓存命中统计和流式启用状态
- [x] 2.5 确认所有 AI 失败路径都返回中文错误，且不生成 rules/fallback 或未校验正式结果

## 3. Redis 精确缓存

- [x] 3.1 增加 Redis AI cache service，封装连接、get、set、delete namespace 和健康检查
- [x] 3.2 增加精确 cache key 构造函数，包含工作流类型、provider、model、prompt 版本、schema 版本、输入记录 ID 和更新时间
- [x] 3.3 为 JD 分析和匹配报告接入第一批精确缓存，缓存值必须是已校验结构化输出
- [x] 3.4 为策略报告和面试准备包接入精确缓存，命中时仍保存当前请求的新正式记录和新调用记录
- [x] 3.5 Redis 不可用、缓存解析失败或 schema 版本不匹配时丢弃缓存并继续调用真实 AI provider
- [x] 3.6 增加清空 AI 缓存接口，只删除 Redis 中 AI cache namespace，不删除 Postgres 正式记录
- [x] 3.7 增强 `/api/config/status` 和 `/api/config/health`，展示缓存启用状态、TTL、Redis 健康和缓存命中统计

## 4. SSE 流式过程

- [x] 4.1 增加 SSE 事件 schema，包含 `run_id`、`event_type`、`stage`、`message`、`elapsed_ms` 和可选 `delta`
- [x] 4.2 为 AI provider 增加可选 stream 方法；DashScope/OpenAI-compatible provider 支持按 chunk 读取，mock provider 支持测试流
- [x] 4.3 增加策略报告流式 endpoint，发送状态事件和过程内容，结束后完整 JSON 校验并保存正式报告
- [x] 4.4 增加面试准备包流式 endpoint，发送状态事件和过程内容，结束后完整 JSON 校验并保存正式准备包
- [x] 4.5 流式校验失败时记录 failed 调用并发送 error 事件，不保存正式业务记录
- [x] 4.6 保留原同步接口作为回退路径，流式禁用或浏览器不支持时继续可用
- [x] 4.7 更新文档说明上线代理需要关闭 SSE 响应缓冲

## 5. 前端 AI 运行体验

- [x] 5.1 增加统一 `AiRunStatus` 组件，展示当前阶段、中文说明、耗时、缓存命中、服务商、模型和调用编号
- [x] 5.2 在简历工作台、岗位页、策略页、素材页接入统一 AI 状态，不再只显示简单“生成中...”
- [x] 5.3 为简历建议、匹配报告、策略报告、岗位优先级、面试准备包和素材抽取增加局部骨架屏
- [x] 5.4 策略报告和面试准备包接入 SSE 展示过程内容，并在 saved 事件后刷新正式记录
- [x] 5.5 SSE 失败或断开时显示中文错误，并提供回退同步重试按钮
- [x] 5.6 Settings 页面展示缓存启用、Redis 健康、缓存 TTL、最近 AI 耗时、缓存命中统计和清空 AI 缓存按钮
- [x] 5.7 确认前端不展示完整 prompt、Redis key、API key、Redis 密码或数据库连接串

## 6. 验收验证

- [x] 6.1 运行后端全量测试 `backend/.venv/bin/pytest -q`
- [x] 6.2 运行前端静态测试 `backend/.venv/bin/pytest tests/test_frontend_static.py -q`
- [x] 6.3 运行 API contract 测试 `backend/.venv/bin/pytest tests/test_api_contract.py -q`
- [x] 6.4 运行前端构建 `npm run build`
- [x] 6.5 启动 8080 同源服务并运行 packaged smoke，覆盖所有 hash 页面
- [x] 6.6 手工或自动验证策略报告 SSE 首个事件能快速返回，最终 saved 后正式记录带 `ai_call_id`
- [x] 6.7 验证 Redis 缓存命中能减少重复请求耗时，并且修改简历或岗位后不再命中旧缓存
- [x] 6.8 生成并检查 1440px 桌面截图，确认 AI 状态条、骨架屏和流式区域没有遮挡、横向滚动或英文内部枚举
- [x] 6.9 运行 secret 扫描，确认 `.env`、API key、Redis 密码、cache key 和 prompt 不进入源码、Markdown、测试快照或截图
- [x] 6.10 运行 OpenSpec apply instructions，确认任务全部完成
