## ADDED Requirements

### Requirement: 岗位到简历建议链路端到端可执行
系统 SHALL 支持用户从岗位录入、JD 分析、匹配报告、定制版本、AI 建议审查到 PDF 导出的完整链路，并确保每一步都使用真实持久化数据。

#### Scenario: 完整求职材料链路成功
- **WHEN** 用户创建岗位、分析 JD、生成匹配报告、生成定制版简历、生成 AI 建议、接受建议并导出 PDF
- **THEN** 每一步 MUST 返回持久化记录，页面刷新后仍能看到对应结果

#### Scenario: 任一步失败不破坏已有数据
- **WHEN** AI 或 PDF 步骤失败
- **THEN** 系统 MUST 保留此前成功创建的岗位、简历版本和投递记录，并显示中文失败原因

### Requirement: 素材到策略链路端到端可执行
系统 SHALL 支持用户维护真实素材，并让策略报告、岗位优先级、面试准备包引用已确认素材或明确提示素材不足。

#### Scenario: 素材被 AI 工作流引用
- **WHEN** 用户创建或确认素材后生成策略报告、岗位优先级或面试准备包
- **THEN** 生成结果 MUST 记录使用的素材引用或明确说明没有可用素材

#### Scenario: 素材归档后不再作为事实引用
- **WHEN** 用户归档素材
- **THEN** 后续 AI 工作流 MUST 不再把该素材作为有效事实使用

### Requirement: 投递管道链路端到端可执行
系统 SHALL 支持用户基于岗位和简历版本创建投递记录、更新状态、维护跟进事件，并在 Dashboard 反映最新状态。

#### Scenario: 投递状态更新反映到总览
- **WHEN** 用户创建投递记录并将状态更新为面试或 offer
- **THEN** Dashboard MUST 更新投递数量、待处理事项和面试转化指标

#### Scenario: 跟进事件创建和删除反映到管道
- **WHEN** 用户创建、更新或删除投递事件
- **THEN** 投递页面和 Dashboard MUST 展示最新事件状态

### Requirement: 打包同源部署下所有页面可用
系统 SHALL 在 `http://localhost:8080` 同源打包服务下提供所有现有页面和 API，不依赖公网前端 API 地址。

#### Scenario: 所有 hash 页面 smoke 通过
- **WHEN** 打包后访问 `#dashboard`、`#jobs`、`#resume-studio`、`#strategy`、`#evidence`、`#applications`、`#settings`
- **THEN** 页面 MUST 非空、无未捕获错误、无横向滚动阻断，并展示对应中文主标题

#### Scenario: API 错误不返回前端 index
- **WHEN** 浏览器请求不存在的 `/api/*` 路径
- **THEN** 后端 MUST 返回 API 404 JSON 错误，不得返回前端 `index.html`
