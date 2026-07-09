## Why

当前 CareerPilot 的 AI 功能已经接入真实 DashScope strict 链路，但用户点击 AI 操作后只能看到简单的“生成中”，缺少明确的思考过程、首字反馈和耗时可观测性。真实 AI 调用在简历建议、策略报告、岗位优先级和面试准备包等场景下可能较慢，如果不增强运行体验和缓存策略，用户容易误判为页面卡住或接口失败。

本次变更目标是提升现有 AI 工作流的体感速度和上线可用性：让用户立即看到 AI 正在处理什么，长输出可以流式展示过程，重复输入可以通过 Redis 精确缓存减少等待，同时继续保持 AI-only、可追踪、结构化校验和不生成假结果的上线约束。

## What Changes

- 为现有 AI 操作增加统一运行状态：开始、排队/准备上下文、调用模型、校验结果、保存结果、完成或失败。
- 前端增加 AI 思考状态组件、步骤提示、骨架屏和耗时展示，覆盖简历建议、JD 分析、匹配报告、策略报告、岗位优先级、面试准备包和素材抽取。
- 为长文本 AI 工作流增加 SSE 流式过程接口，优先覆盖策略报告和面试准备包；流式内容只作为过程展示，最终正式记录仍必须通过完整 JSON 校验后保存。
- 引入 Redis 精确缓存能力，基于工作流类型、模型、prompt 版本、输入数据版本和用户真实数据更新时间计算 cache key；缓存命中结果仍需关联新的 AI 调用记录或缓存命中记录。
- 设置页和 AI 结果区域展示调用耗时、缓存命中状态、流式状态、服务商、模型和调用编号，敏感 key 不展示。
- 保留 strict AI-only 约束：缓存和流式不得绕过结构化校验，不得把 fallback、rules 或未校验文本保存为正式 AI 成果。

## Capabilities

### New Capabilities

- `ai-runtime-observability`: 约束 AI 调用状态、耗时、步骤、错误和缓存命中信息必须可追踪并可被前端中文展示。
- `ai-streaming-experience`: 约束长耗时 AI 工作流通过 SSE 提供过程流式反馈，最终结果仍以校验后的正式记录为准。
- `ai-exact-cache`: 约束 Redis 只用于输入完全一致且版本一致的 AI 精确缓存，禁止将相似问题缓存作为正式求职材料结果。

### Modified Capabilities

- 无。

## Impact

- 后端：`backend/app/main.py`、`backend/app/services.py`、`backend/app/ai_engine.py`、`backend/app/runtime_config.py`，新增或扩展 AI 运行状态、SSE 流式响应和 Redis 缓存 service。
- 前端：`frontend/src/main.jsx`、`frontend/src/styles.css`，新增统一 AI 运行状态组件、流式展示区域、耗时和缓存命中展示。
- 数据：Postgres 中的 `ai_call_records` 需要扩展或复用字段记录 cache hit、stream status、first token latency 和 total duration；Redis 作为可选加速层，不作为唯一事实来源。
- 配置：使用现有 Redis 配置；新增缓存 TTL、是否启用 AI cache、是否启用 streaming 的环境变量，默认不泄露敏感配置。
- 测试：补充服务层、API contract、前端静态和打包 smoke 测试，覆盖缓存命中、缓存失效、SSE 事件顺序、流式失败、中文状态和 strict 校验。
