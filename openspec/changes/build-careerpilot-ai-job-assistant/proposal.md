## Why

求职者需要的不是一次性的 AI 简历生成器，而是一套能贯通目标岗位、简历定制、可视化 PDF 编辑和投递追踪的工作流。CareerPilot 将提供一个面向求职者的 AI Web 工作台，把基础简历和目标岗位 JD 转换为可控、可编辑、可导出的岗位定制申请材料。

## What Changes

- 新增 CareerPilot Web MVP，用于管理目标岗位、结构化简历、AI 优化建议、PDF 简历导出和投递状态。
- 支持录入岗位描述，并提取岗位要求、技能关键词、职责内容和简历差距。
- 支持结构化简历编辑器，提供 A4 实时预览、模板选择和 PDF 导出。
- 支持 AI 生成简历优化建议，用户可以逐条查看并决定是否应用，不自动覆盖原内容。
- 支持为不同目标岗位保存定制简历版本。
- 支持轻量级投递流程追踪，包括收藏、待投递、已投递、面试、Offer、拒绝和归档。

## Capabilities

### New Capabilities

- `job-opportunity-analysis`: 覆盖目标岗位创建、岗位描述存储、岗位要求提取和简历匹配分析。
- `resume-studio`: 覆盖结构化简历编辑、A4 可视化预览、模板、岗位定制简历版本和 PDF 导出。
- `ai-resume-optimization`: 覆盖 AI 对摘要、经历 bullet、项目描述、关键词匹配和一页简历压缩的优化建议。
- `application-tracking`: 覆盖岗位投递状态追踪、定制简历版本关联和后续跟进记录。

### Modified Capabilities

- 无。

## Impact

- 新增 Dashboard、Jobs、Resume Studio 和 Applications 等前端页面。
- 新增岗位记录、简历数据、简历版本、AI 分析、AI 建议、PDF 导出和投递状态相关后端 API。
- 新增结构化简历 JSON、岗位描述、分析结果、生成建议、导出记录和投递记录的持久化。
- 新增 LLM 服务和服务端 PDF 渲染的集成点。
- 新增围绕 AI 生成内容的校验和审计记录，确保用户可以检查并显式接受建议。
