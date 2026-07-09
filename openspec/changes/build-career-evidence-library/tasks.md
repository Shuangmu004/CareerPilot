## 1. 测试先行

- [x] 1.1 增加素材库 schema/store 测试，覆盖 `EvidenceItem`、`EvidenceCandidate`、`EvidenceUsage`
- [x] 1.2 增加素材 CRUD 服务测试，覆盖创建、筛选、更新、归档和 usage 查询
- [x] 1.3 增加 AI 候选抽取服务测试，覆盖成功、数据不足、AI 失败和非法结构
- [x] 1.4 增加候选确认/编辑确认/拒绝测试，确认正式素材必须来自用户确认
- [x] 1.5 增加 evidence-grounded AI 输出测试，覆盖简历建议、策略报告、面试准备包引用素材
- [x] 1.6 增加生产 AI-only 测试，确认 production 中不生成占位候选和假引用
- [x] 1.7 增加 API contract 测试，覆盖素材、候选、usage 和错误状态
- [x] 1.8 增加前端静态测试，覆盖 Evidence 页面、空状态、候选确认、无 demo 文案

## 2. 数据模型和存储

- [x] 2.1 新增 `EvidenceType`、`EvidenceStatus`、`EvidenceCandidateStatus` 枚举
- [x] 2.2 新增 `EvidenceItem`、`EvidenceItemIn`、`EvidenceCandidate`、`EvidenceCandidateAction`、`EvidenceUsage` 模型
- [x] 2.3 扩展 `ApiState`，加入 `evidence_items`、`evidence_candidates`、`evidence_usages`
- [x] 2.4 更新仓库空 JSON state，加入新集合且不包含示例素材
- [x] 2.5 更新 store contract fixture，确认 JSON/Postgres 可保存读取新集合
- [x] 2.6 为 AI 输出相关模型增加可选 `evidence_item_ids` 或通过 usage 记录建立引用

## 3. AI Provider 和抽取解析

- [x] 3.1 在 `AiProvider` 中新增 `extract_evidence_candidates` 和 `select_evidence_for_context`
- [x] 3.2 在 OpenAI-compatible provider 中实现素材候选抽取和素材选择 JSON 调用
- [x] 3.3 在 mock provider 中实现测试专用候选抽取和素材选择
- [x] 3.4 在 failing/invalid mock provider 中覆盖失败和非法结构路径
- [x] 3.5 增加候选输出解析校验，非法类型、缺少标题、缺少内容时失败
- [x] 3.6 确认 production 继续拒绝 mock provider 且 strict 失败不降级生成占位素材

## 4. 素材库服务层

- [x] 4.1 实现素材创建、列表、详情、更新和归档服务
- [x] 4.2 实现素材筛选：类型、标签、技能、归档状态
- [x] 4.3 实现素材 usage 查询和 usage count 计算
- [x] 4.4 实现 AI 抽取输入摘要，裁剪简历、版本、匹配报告、策略报告、面试准备包
- [x] 4.5 实现 AI 候选抽取并保存候选，关联 `ai_call_id`
- [x] 4.6 实现数据不足判断，缺少真实数据时不调用 AI、不生成候选
- [x] 4.7 实现候选接受、编辑后接受和拒绝
- [x] 4.8 实现素材选择 helper，按标签、技能、岗位角色和简历上下文找相关正式素材

## 5. AI 输出引用素材

- [x] 5.1 简历建议生成时纳入相关素材摘要
- [x] 5.2 策略报告生成时纳入相关素材摘要
- [x] 5.3 面试准备包生成时纳入相关素材摘要
- [x] 5.4 保存 AI 输出后创建 `EvidenceUsage` 记录
- [x] 5.5 输出无素材可用时不编造 `evidence_item_ids`
- [x] 5.6 重新生成输出时保留历史 usage，新 usage 指向新输出 id

## 6. API 接口

- [x] 6.1 新增 `POST /api/evidence-items` 创建素材
- [x] 6.2 新增 `GET /api/evidence-items` 查询素材列表和筛选
- [x] 6.3 新增 `GET /api/evidence-items/{id}`、`PUT /api/evidence-items/{id}`、`POST /api/evidence-items/{id}/archive`
- [x] 6.4 新增 `GET /api/evidence-items/{id}/usage` 查询引用记录
- [x] 6.5 新增 `POST /api/evidence-candidates/extract` 生成候选素材
- [x] 6.6 新增 `GET /api/evidence-candidates` 查询候选列表
- [x] 6.7 新增 `POST /api/evidence-candidates/{id}/accept` 和 `POST /api/evidence-candidates/{id}/reject`
- [x] 6.8 为无效素材 id、候选 id 返回稳定 404 或 validation error
- [x] 6.9 确认所有新接口不暴露 secret、数据库凭据或原始 AI key

## 7. 前端 Evidence 页面

- [x] 7.1 新增桌面导航项 `Evidence`，保持无移动端折叠布局
- [x] 7.2 新增 Evidence 页面，展示素材列表、筛选器和新增素材入口
- [x] 7.3 增加素材编辑和归档交互
- [x] 7.4 增加 AI 候选素材区，支持抽取、接受、编辑后接受和拒绝
- [x] 7.5 增加素材 usage 区，显示素材被策略、面试准备、简历建议引用的位置
- [x] 7.6 增加空状态，引导用户创建或抽取真实素材
- [x] 7.7 确认页面不出现 demo 素材、示例故事或示例项目

## 8. 文档与验证

- [x] 8.1 更新 README，说明素材库如何提升 AI 输出可信度
- [x] 8.2 更新 backend README，说明新增素材 API 和三类持久化集合
- [x] 8.3 更新 frontend README，说明 Evidence 页面和用户确认流程
- [x] 8.4 运行后端全量测试
- [x] 8.5 运行前端静态测试
- [x] 8.6 运行前端构建
- [x] 8.7 本地验证 Evidence 页面空状态和有数据状态均无横向滚动和 demo 内容
