## Context

当前项目为了快速成型保留了多类开发期机制：`backend/data/careerpilot.json` 存放示例业务数据，`seed_if_empty` 会自动写入样例岗位、简历和投递记录，JSON store 可作为 fallback，AI provider 支持 mock，部分业务流程仍可通过本地规则生成分析或建议。这些机制让本地开发顺畅，但上线后会带来两个问题：

1. 用户可能看到仓库自带的样例数据，误以为是真实业务数据。
2. 生产环境可能在 AI 或 Postgres 配置错误时继续以规则或 JSON fallback 运行，掩盖上线问题。

本变更要把生产运行和测试开发隔离：生产必须使用真实 Postgres 和真实 AI 接口，测试可以继续用可控数据和 mock，但这些能力不能被生产环境误用。

## Goals / Non-Goals

**Goals:**

- 生产环境强制 Postgres 业务存储，不允许 JSON fallback 接管生产业务。
- 生产环境不自动 seed 示例数据，空库启动时页面显示空状态。
- 生产环境禁用 mock provider 和规则业务输出。
- JD 分析、匹配报告和简历建议在生产环境必须调用真实 AI provider。
- 清理仓库中的示例 JSON 业务数据和样例导出文件。
- 保留测试专用数据构造能力，让测试不依赖真实 AI 和远程数据库。

**Non-Goals:**

- 不实现用户账号、多租户或权限系统。
- 不迁移或删除用户远程 Postgres 中已有真实数据，除非用户另行要求。
- 不重新设计提示词质量，只切换运行边界和数据来源。
- 不删除所有本地开发能力，但必须让生产无法误用。

## Decisions

### 生产运行门禁集中在配置层

新增或扩展运行配置检查，让 `APP_ENV=production` 时必须满足：

- `CAREERPILOT_STORE=postgres`
- `DATABASE_URL` 可解析且不为空
- AI provider 不是 `mock`、`mock-fail`、`mock-invalid`
- AI API key 已配置
- `AI_OUTPUT_MODE=strict`

健康检查和设置页都展示这些门禁状态。后端启动或首次请求阶段遇到严重生产配置错误时应失败得明确，而不是静默降级。

备选方案是只在 README 写说明，不加代码门禁。这个方案容易因为环境变量写错导致生产继续跑占位数据，因此不采用。

### 种子数据只允许测试和本地显式开发

`seed_if_empty` 不应在生产默认路径执行。生产空库是合法状态，前端显示“暂无岗位/暂无简历”并引导用户创建真实内容。

测试仍可以调用测试 helper 创建岗位、简历和申请记录。为了避免测试和生产耦合，建议把样例构造保留在 tests 或 `backend/app/fixtures.py` 这类明确非生产入口中。

### JSON store 仅作为非生产开发/测试存储

`JsonStore` 可以保留给测试和本地开发，但 `APP_ENV=production` 时如果不能连接 Postgres，系统必须报错。不要在生产里回退到 `backend/data/careerpilot.json`。

### 业务 AI-only 分层推进

生产环境中：

- JD 分析必须走 AI，失败则返回明确失败或错误。
- 匹配报告沿用上一变更的 strict 策略，失败生成 failed 报告，不返回规则报告。
- 简历建议必须走 AI，失败则返回失败状态或空结果加错误提示，不生成规则建议。

本地规则函数可以暂时保留为测试工具，但生产路径不能调用。后续如果确认不再需要，也可以再做代码删除。

### 仓库数据清理和远程数据不混淆

清理仓库内 `backend/data/careerpilot.json` 和 `backend/exports/*` 是代码仓库净化，不等同于清空远程 Postgres。远程 Postgres 中如果已有用户真实数据，应保留；如果里面也导入了样例数据，需要单独执行受控数据清理脚本并由用户确认。

## Risks / Trade-offs

- [Risk] 生产配置不完整会导致服务无法正常启动。→ Mitigation: 设置页和健康检查显示缺失项，README 给出必需环境变量。
- [Risk] 测试依赖被误删后会变慢且不稳定。→ Mitigation: 保留测试专用 fixtures 和 mock provider，但生产门禁禁止使用。
- [Risk] 空库上线第一屏没有内容，看起来“空”。→ Mitigation: 前端空状态提供创建真实岗位和简历的入口。
- [Risk] 本地开发没配置 AI key 时很多功能不可用。→ Mitigation: local/test 可显式使用 mock 或 fallback，但 production 不允许。
- [Risk] 清理仓库 JSON 后部分旧测试失败。→ Mitigation: 测试改为每个用例显式构造数据，不依赖仓库 JSON 文件。

## Migration Plan

1. 增加生产门禁测试，先覆盖 store、seed、AI provider 和 AI key。
2. 调整 store 选择逻辑，生产环境 Postgres 失败不回退 JSON。
3. 调整 seed 逻辑，生产环境不自动写入样例数据。
4. 调整 AI provider 选择和服务层，生产禁用 mock/规则业务输出。
5. 清理仓库示例 JSON 和 exports。
6. 更新测试 fixtures，让测试独立构造所需数据。
7. 更新 README 和设置页说明。

回滚方式：非生产可设置 `APP_ENV=local` 和 `CAREERPILOT_STORE=json` 恢复本地开发行为；生产不建议回滚到 JSON fallback。

## Open Questions

- 是否要提供一个受控脚本清理远程 Postgres 中已经导入的样例数据？建议单独做，并在执行前列出将删除的数据供确认。
