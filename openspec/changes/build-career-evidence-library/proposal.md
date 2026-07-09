## Why

CareerPilot 已经能生成简历改写、求职策略和面试准备，但 AI 输出如果没有明确证据来源，容易变成泛泛表达甚至编造经历。新增求职素材知识库可以把用户真实项目、技能证据、STAR 故事和量化成果沉淀为可复用资产，让后续 AI 输出更可信、更可解释。

## What Changes

- 新增求职素材库：用户可以维护项目证据、技能证据、STAR 故事、量化成果和个人亮点。
- 新增素材标签与来源：每条素材记录可关联技能、岗位方向、项目、简历版本或投递场景。
- 新增 AI 素材抽取：从已有简历、项目经历、匹配报告和面试准备包中提取候选素材，但必须由用户确认后才进入正式素材库。
- 新增素材引用能力：策略报告、岗位优先级、面试准备包和简历建议可以引用素材库中的真实证据，输出时返回 `evidence_item_ids` 或引用摘要。
- 新增前端 Evidence 页面：以桌面 Web 方式管理素材、筛选标签、确认 AI 抽取结果，并查看素材被哪些 AI 输出引用。
- 保持生产 AI-only：生产环境 AI 抽取和素材引用必须走真实 AI provider，失败时返回明确错误，不生成占位素材。
- 本次不实现文件上传、OCR、外部证书验证、账号权限或多用户隔离。

## Capabilities

### New Capabilities

- `career-evidence-library`: 管理真实求职素材，包括项目证据、技能证据、STAR 故事、量化成果和个人亮点。
- `ai-evidence-extraction`: 从已有求职数据中生成待确认素材候选，并要求用户确认后入库。
- `evidence-grounded-ai-output`: 让 AI 简历建议、策略报告和面试准备包引用素材库证据，减少编造。

### Modified Capabilities

无。

## Impact

- 后端 schema：新增素材记录、素材候选、引用关系和状态字段。
- 后端服务层：新增素材 CRUD、AI 抽取、确认入库、引用统计和素材检索逻辑。
- AI provider：新增素材抽取和基于素材的输出辅助方法。
- API：新增 `/api/evidence-items`、`/api/evidence-candidates`、`/api/evidence-usage` 等接口。
- 前端：新增 Evidence 页面，支持素材管理、候选确认、标签筛选和引用查看。
- 现有 AI 输出：策略报告、岗位优先级、面试准备包和简历建议增加可选证据引用字段。
- 测试：增加服务层、API contract、生产 AI-only、前端静态和 store contract 测试。
- 文档：更新 README，说明素材库如何提升 AI 输出可信度。
