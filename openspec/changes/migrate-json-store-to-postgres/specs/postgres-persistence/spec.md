## ADDED Requirements

### Requirement: 系统应支持 Postgres 业务存储
系统 SHALL 支持使用 Postgres 作为岗位、简历、匹配报告、投递记录等业务数据的持久化存储。

#### Scenario: 使用 Postgres store 启动
- **WHEN** 环境变量配置 `CAREERPILOT_STORE=postgres` 且数据库连接可用
- **THEN** 系统 SHALL 使用 Postgres store 作为业务数据存储

#### Scenario: 保持 API 合同
- **WHEN** 系统使用 Postgres store
- **THEN** 现有岗位、简历、匹配报告、投递记录、AI 建议和 PDF 导出 API SHALL 保持响应结构兼容

### Requirement: 系统应保留 JSON fallback
系统 SHALL 在未配置 Postgres 或开发者明确选择 JSON 时继续使用现有 JSON store。

#### Scenario: 未配置数据库
- **WHEN** 没有设置 `DATABASE_URL` 或 `CAREERPILOT_STORE` 不是 `postgres`
- **THEN** 系统 SHALL 使用 JSON store，并保持现有本地开发流程可用

#### Scenario: 回滚到 JSON store
- **WHEN** 开发者将 `CAREERPILOT_STORE` 设置为 `json`
- **THEN** 系统 SHALL 不尝试连接 Postgres，并使用本地 JSON 文件

### Requirement: Store 接口应保持一致
系统 SHALL 通过统一 store 接口访问业务数据，使服务层不依赖具体存储实现。

#### Scenario: JsonStore 和 PostgresStore 接口一致
- **WHEN** 服务层调用 `load`、`save`、`get_item`、`upsert_item`、`delete_item` 或 `update_item`
- **THEN** JSON store 和 Postgres store SHALL 提供一致语义

#### Scenario: 更新单条记录
- **WHEN** 服务层通过 store 更新一个集合中的记录
- **THEN** 系统 SHALL 只更新目标记录，并保留集合中其他记录

### Requirement: 系统应提供数据库初始化脚本
系统 SHALL 提供可重复执行的数据库初始化脚本，用于创建 Postgres 持久化所需表结构。

#### Scenario: 初始化空数据库
- **WHEN** 开发者执行初始化脚本
- **THEN** 系统 SHALL 创建所需表和索引

#### Scenario: 重复执行初始化
- **WHEN** 开发者重复执行初始化脚本
- **THEN** 脚本 SHALL 不破坏已有数据

### Requirement: 系统应支持 JSON 数据导入 Postgres
系统 SHALL 提供脚本把现有 JSON store 数据导入 Postgres。

#### Scenario: 导入现有 JSON 数据
- **WHEN** 开发者执行导入脚本并指定 JSON 文件与数据库连接
- **THEN** 系统 SHALL 将所有 `ApiState` 集合导入 Postgres

#### Scenario: 避免重复导入
- **WHEN** 导入脚本遇到相同 collection 和 id 的记录
- **THEN** 系统 SHALL 使用 upsert 更新目标记录，而不是创建重复数据

### Requirement: 配置状态应展示当前业务存储模式
系统 SHALL 在配置状态接口中展示当前业务 store 模式和 Postgres 是否作为业务存储启用。

#### Scenario: Postgres 作为业务存储
- **WHEN** 系统使用 Postgres store
- **THEN** `/api/config/status` SHALL 返回存储模式为 `postgres`

#### Scenario: JSON 作为业务存储
- **WHEN** 系统使用 JSON store
- **THEN** `/api/config/status` SHALL 返回存储模式为 `json`

### Requirement: 系统不得泄露数据库凭证
系统 SHALL 防止数据库密码或完整 DSN 出现在 API 响应、日志、README 或 OpenSpec 文档中。

#### Scenario: 配置状态脱敏
- **WHEN** 用户请求配置状态接口
- **THEN** 响应 SHALL 不包含数据库密码或完整 `DATABASE_URL`

#### Scenario: 文档脱敏
- **WHEN** 文档描述 Postgres 配置
- **THEN** 文档 SHALL 使用变量名或 `<password>` 占位，不得写入真实密码
