## 1. 测试先行

- [x] 1.1 增加生产存储门禁测试，确认 production 缺少 Postgres 时不会回退 JSON
- [x] 1.2 增加生产禁用 seed 测试，确认空库不会自动生成样例岗位和简历
- [x] 1.3 增加生产禁用 mock provider 测试，覆盖 `mock`、`mock-fail`、`mock-invalid`
- [x] 1.4 增加生产配置状态测试，确认返回生产 readiness 且不暴露 secret
- [x] 1.5 增加 AI-only JD 分析测试，确认生产不会生成规则 JD 分析
- [x] 1.6 增加 AI-only 简历建议测试，确认生产不会生成确定性占位建议
- [x] 1.7 更新测试 fixtures，确保测试不依赖仓库 `backend/data/careerpilot.json`

## 2. 生产运行门禁

- [x] 2.1 在运行配置中增加 production 判断和 production readiness 结构
- [x] 2.2 修改 store 选择逻辑，production 中 Postgres 不可用时抛出脱敏错误
- [x] 2.3 修改 seed 逻辑，production 中不自动写入示例数据
- [x] 2.4 在 AI provider 选择或配置校验中禁止 production 使用 mock provider
- [x] 2.5 要求 production AI key 已配置且 `AI_OUTPUT_MODE=strict`
- [x] 2.6 更新 `/api/config/status` 和 `/api/config/health` 展示生产门禁状态

## 3. AI-only 业务流程

- [x] 3.1 抽象 AI JD 分析 provider 调用和结构化输出解析
- [x] 3.2 将 production JD 分析改为 AI-only，AI 失败时返回明确错误或失败状态
- [x] 3.3 保持 local/test 可使用规则 JD 分析或测试 fixture
- [x] 3.4 抽象 AI 简历建议 provider 调用和结构化输出解析
- [x] 3.5 将 production 简历建议改为 AI-only，AI 失败时不生成确定性占位建议
- [x] 3.6 确认匹配报告沿用 strict AI-only 行为，不返回规则成功结果

## 4. 数据和导出清理

- [x] 4.1 将仓库 `backend/data/careerpilot.json` 清理为空 API state 或从生产路径移除
- [x] 4.2 清理 `backend/exports` 下的样例 HTML/PDF 导出文件
- [x] 4.3 更新导入脚本说明，明确只导入用户确认的数据文件
- [x] 4.4 清理 README 中“JSON fallback 可用于生产”的表达

## 5. 前端空状态和配置展示

- [x] 5.1 确认岗位空状态引导用户创建真实岗位，不依赖内置 demo
- [x] 5.2 确认简历空状态引导用户创建或填写真实简历，不依赖内置 demo
- [x] 5.3 设置页展示生产 readiness，包括 Postgres、AI key、AI provider、AI 输出策略
- [x] 5.4 前端静态测试覆盖 production readiness 文案

## 6. 文档与验证

- [x] 6.1 更新 README，说明上线必需的 Postgres、AI key、AI provider 和 strict 策略
- [x] 6.2 更新 backend README，删除确定性 mock 作为当前后端能力的描述
- [x] 6.3 更新 frontend README，说明空库上线和 AI-only 失败体验
- [x] 6.4 运行后端全量测试
- [x] 6.5 运行前端构建
- [x] 6.6 本地验证 production-like 配置不会显示样例数据且配置状态可见
