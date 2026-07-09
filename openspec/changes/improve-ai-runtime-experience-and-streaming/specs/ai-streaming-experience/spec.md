## ADDED Requirements

### Requirement: 长耗时 AI 工作流支持 SSE 过程流
系统 SHALL 为长耗时 AI 工作流提供 SSE 过程流，让用户在模型完整返回前看到进度和部分内容。

#### Scenario: 策略报告流式生成
- **WHEN** 用户点击生成策略报告并启用流式
- **THEN** 后端 MUST 通过 SSE 依次发送状态事件、过程内容事件、校验事件和保存事件

#### Scenario: 面试准备包流式生成
- **WHEN** 用户点击生成面试准备包并启用流式
- **THEN** 前端 MUST 在页面中逐步展示过程内容，并在保存完成后刷新正式面试准备包记录

#### Scenario: 浏览器不支持流式时回退同步接口
- **WHEN** 浏览器、代理或配置不支持 SSE
- **THEN** 前端 MUST 回退到现有同步接口，并继续展示统一 AI 运行状态

### Requirement: 流式过程不得绕过正式结果校验
系统 SHALL 将流式内容视为过程草稿，只有完整输出通过结构化校验并保存后才能成为正式 AI 成果。

#### Scenario: 流式输出校验成功
- **WHEN** AI 流式输出结束且完整内容通过 JSON schema 校验
- **THEN** 后端 MUST 保存正式业务记录并发送 saved 事件，前端随后刷新正式列表

#### Scenario: 流式输出校验失败
- **WHEN** AI 流式输出结束但完整内容不是合法 JSON 或缺少必需字段
- **THEN** 后端 MUST 记录失败调用并发送 error 事件，不得保存正式业务记录

#### Scenario: 用户看到过程内容和正式结果的区别
- **WHEN** 前端正在接收 delta 过程事件
- **THEN** 页面 MUST 用中文标识内容仍在生成中，不能把过程内容标记为已保存或正式结果

### Requirement: SSE 事件格式稳定可测试
系统 SHALL 使用稳定事件格式，便于前端解析和自动化测试。

#### Scenario: SSE 事件包含必要字段
- **WHEN** 后端发送任一 SSE 事件
- **THEN** 事件数据 MUST 包含 run_id、stage、message、elapsed_ms 和 event_type

#### Scenario: SSE 事件顺序可预测
- **WHEN** 一次流式 AI 工作流成功完成
- **THEN** 事件顺序 MUST 至少包含 started、calling_model、streaming、validating_output、saving_result、saved
