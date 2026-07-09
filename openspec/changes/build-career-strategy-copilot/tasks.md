## 1. 测试先行

- [x] 1.1 增加策略报告服务测试，覆盖成功生成、数据不足、AI 失败三种路径
- [x] 1.2 增加岗位优先级服务测试，覆盖优先级桶、归因原因、归档岗位过滤
- [x] 1.3 增加面试准备包服务测试，覆盖有效目标、无效 job/version、AI 失败
- [x] 1.4 增加生产 AI-only 测试，确认三类新能力在 production 中不返回规则占位成功结果
- [x] 1.5 增加 API contract 测试，覆盖策略报告、岗位优先级、面试准备包接口
- [x] 1.6 增加 store contract 测试，确认新集合可在 JSON store 和 Postgres store 中保存读取
- [x] 1.7 增加前端静态测试，覆盖 Strategy 页面、空状态、生成按钮和无 demo 文案

## 2. 数据模型和存储

- [x] 2.1 在 schemas 中新增 `CareerStrategyReport`、`JobPriorityScore`、`InterviewPrepPack` 及输入模型
- [x] 2.2 扩展 `ApiState`，加入 `strategy_reports`、`job_priority_scores`、`interview_prep_packs`
- [x] 2.3 更新 JSON store / Postgres store contract 相关测试 fixture
- [x] 2.4 确认仓库空 JSON state 包含新集合且不包含示例业务数据
- [x] 2.5 为三类记录补充状态字段、`source`、`generation_status`、`ai_call_id`、时间字段

## 3. AI Provider 和结构化输出

- [x] 3.1 在 `AiProvider` 抽象中增加策略报告、岗位评分、面试准备包生成方法
- [x] 3.2 在 OpenAI-compatible provider 中实现三类 JSON 结构化输出调用
- [x] 3.3 在 mock provider 中实现测试专用输出和失败路径
- [x] 3.4 增加三类输出解析和结构校验，非法结构必须走失败状态
- [x] 3.5 确认 production 继续拒绝 mock provider 并要求 strict 输出策略

## 4. 服务层实现

- [x] 4.1 实现策略报告输入摘要构建，裁剪岗位、简历、匹配报告、投递记录和事件
- [x] 4.2 实现策略报告生成、保存、列表和详情服务
- [x] 4.3 实现数据不足判断，空库或缺少关键数据时不调用 AI 生成占位报告
- [x] 4.4 实现岗位优先级评分生成、保存和最新分数查询
- [x] 4.5 实现归档岗位默认过滤，主动请求时才纳入归档岗位
- [x] 4.6 实现面试准备包生成、保存、列表和详情服务
- [x] 4.7 实现 AI 失败记录，保存脱敏错误到 AI call record 或返回明确失败响应
- [x] 4.8 局部整理服务层 helper，避免把 prompt payload 和解析逻辑全部堆进单个大函数

## 5. API 接口

- [x] 5.1 新增 `POST /api/strategy-reports` 生成策略报告
- [x] 5.2 新增 `GET /api/strategy-reports` 和 `GET /api/strategy-reports/{id}` 查询策略报告
- [x] 5.3 新增 `POST /api/job-priority-scores` 生成岗位优先级评分
- [x] 5.4 新增 `GET /api/job-priority-scores` 查询最新岗位优先级评分
- [x] 5.5 新增 `POST /api/interview-prep-packs` 生成面试准备包
- [x] 5.6 新增 `GET /api/interview-prep-packs` 和 `GET /api/interview-prep-packs/{id}` 查询面试准备包
- [x] 5.7 为无效 job、resume version、report id 返回稳定 404 或 validation error
- [x] 5.8 确认所有新接口响应不暴露 secret、数据库凭据或原始 AI key

## 6. 前端 Strategy 驾驶舱

- [x] 6.1 新增桌面导航项 `Strategy`，保持无移动端折叠布局
- [x] 6.2 新增策略驾驶舱页面，展示核心指标、最新策略报告、风险和下一步行动
- [x] 6.3 增加策略报告生成/刷新按钮和失败重试状态
- [x] 6.4 增加岗位优先级列表，展示 `优先投递`、`改简历后投递`、`暂不建议投递`
- [x] 6.5 增加面试准备包区域，展示技术题、项目深挖、行为题、自我介绍、反问问题
- [x] 6.6 增加空状态，引导用户先创建真实简历、岗位和投递记录
- [x] 6.7 确认页面不出现内置 demo 策略、demo 面试题或示例候选人数据

## 7. 文档与验证

- [x] 7.1 更新 README，说明 AI 求职策略驾驶舱的使用流程和生产 AI-only 行为
- [x] 7.2 更新 backend README，说明新增 API 和三类持久化记录
- [x] 7.3 更新 frontend README，说明 Strategy 页面和空状态
- [x] 7.4 运行后端全量测试
- [x] 7.5 运行前端构建
- [x] 7.6 运行前端静态测试
- [x] 7.7 本地验证策略页面在空库和有数据两种状态下均无横向滚动和 demo 内容
