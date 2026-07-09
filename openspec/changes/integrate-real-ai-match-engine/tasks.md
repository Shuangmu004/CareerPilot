## 1. 测试与现状保护

- [x] 1.1 为现有匹配报告 API 增加回归测试，确认主体字段、定制简历生成和 PDF 导出入口不被破坏
- [x] 1.2 增加 AI 成功、AI 失败、AI 输出不合法、缺少配置降级的后端测试用例
- [x] 1.3 增加前端静态测试或构建检查，覆盖 AI 状态、降级提示和重试入口文案

## 2. 数据模型与配置

- [x] 2.1 扩展 `MatchReport`，新增来源、生成状态、provider、model、降级原因和 AI 调用记录 ID 字段
- [x] 2.2 新增 `AiCallRecord` schema，并将 `ai_call_records` 加入本地 JSON state
- [x] 2.3 新增 AI 配置读取，支持 provider、model、API key、base URL、超时、重试次数和 fallback 开关
- [x] 2.4 保证旧 JSON 数据加载兼容，缺失新字段时使用默认值

## 3. AI 引擎服务

- [x] 3.1 抽取现有确定性匹配逻辑为规则 fallback 引擎
- [x] 3.2 新增 Prompt 构建模块，组合岗位 JD、岗位分析、简历内容、输出 schema 和约束规则
- [x] 3.3 新增 AI provider 抽象和 mock provider，mock 输出应稳定且可测试
- [x] 3.4 实现真实 AI provider，支持 OpenAI 兼容接口并处理超时、网络错误和返回错误
- [x] 3.5 新增 AI 输出解析与 Pydantic 校验，拒绝不合法 JSON、越界分数和无效改写目标
- [x] 3.6 新增 AI 调用记录写入，记录状态、耗时、错误摘要、输入摘要和输出摘要

## 4. 匹配报告集成

- [x] 4.1 改造 `create_match_report`，按 AI 优先、规则兜底的流程生成报告
- [x] 4.2 AI 成功时保存 AI 来源、provider、model 和调用记录引用
- [x] 4.3 AI 失败或输出不合法时生成规则降级报告，并保存明确降级原因
- [x] 4.4 确认降级报告仍可创建岗位定制 `ResumeVersion`
- [x] 4.5 保持 `/api/match-reports`、`/api/match-reports/{id}` 和定制版本接口的主体响应兼容

## 5. 前端桌面体验

- [x] 5.1 在匹配报告面板展示“AI 生成”“规则降级”“生成失败”等状态
- [x] 5.2 展示 provider、model、调用耗时或调用记录摘要
- [x] 5.3 降级报告展示降级原因，文案说明报告仍可使用
- [x] 5.4 增加基于同一岗位和简历重新生成报告的入口
- [x] 5.5 保持桌面 1280px 可用，不引入页面级横向滚动和移动端布局

## 6. 验证

- [x] 6.1 运行后端测试，确认 AI 成功、降级和现有工作流均通过
- [x] 6.2 运行前端构建，确认 React JavaScript 项目可构建
- [x] 6.3 手动验证生成匹配报告、降级提示、重试、生成定制简历版本和 PDF 导出流程
- [x] 6.4 如本地配置了真实 API key，额外验证真实 provider 可生成结构化报告；未配置时确认 mock/rules 路径可用
