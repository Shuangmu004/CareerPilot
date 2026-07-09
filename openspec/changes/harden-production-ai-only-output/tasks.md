## 1. 测试先行

- [x] 1.1 增加 AI 输出策略配置测试，覆盖 `APP_ENV=production` 默认 strict 和显式 `AI_OUTPUT_MODE=fallback`
- [x] 1.2 增加严格模式 AI provider 失败测试，要求返回 `generation_status=failed` 且不生成规则报告内容
- [x] 1.3 增加严格模式 AI 输出结构不合法测试，要求记录失败调用并隐藏敏感信息
- [x] 1.4 增加降级模式回归测试，确认开发/测试环境仍生成 `source=rules`、`generation_status=fallback`
- [x] 1.5 增加前端静态测试，确认失败报告展示失败状态、重试入口，并禁用生成定制版简历动作

## 2. 后端 AI 输出策略

- [x] 2.1 在 AI 配置模型中加入 `output_mode`，支持 `strict` 和 `fallback`
- [x] 2.2 在配置加载中实现环境默认值：生产默认 strict，非生产默认 fallback，显式配置优先
- [x] 2.3 更新 `/api/config/status`，返回脱敏后的 AI 输出策略
- [x] 2.4 调整 AI 匹配异常路径，strict 模式创建 failed 报告和失败调用记录
- [x] 2.5 保留 fallback 模式现有规则报告行为，并确保 `fallback_reason` 与 `ai_call_id` 完整
- [x] 2.6 确保 failed 报告不会包含规则生成的 score、evidence、rewrite_plan 作为成功内容

## 3. 前端状态与动作控制

- [x] 3.1 调整匹配报告状态展示，区分 AI 成功、规则降级和生成失败
- [x] 3.2 failed 报告只显示失败说明、provider/model、重试按钮和脱敏原因
- [x] 3.3 禁用 failed 报告的“生成定制版简历”入口
- [x] 3.4 设置页展示当前 AI 输出策略，便于上线前检查是否为 strict
- [x] 3.5 保持非生产 fallback 报告的诊断展示，不把它标成 AI 成功

## 4. 文档与验证

- [x] 4.1 更新 README，说明生产环境推荐 `AI_OUTPUT_MODE=strict`
- [x] 4.2 更新前端 README 或运行说明，解释失败报告与重试行为
- [x] 4.3 运行后端测试，确认 AI 策略、报告生成和 API 合约通过
- [x] 4.4 运行前端构建，确认状态展示代码可打包
- [x] 4.5 使用本地页面检查匹配报告失败和成功状态不会混淆
