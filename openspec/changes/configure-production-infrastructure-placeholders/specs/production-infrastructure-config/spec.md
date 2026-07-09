## ADDED Requirements

### Requirement: 系统应支持生产基础设施环境配置
系统 SHALL 支持通过环境变量配置生产服务器地址、前端 API 地址、Postgres 连接信息和 Redis 连接信息。

#### Scenario: 读取服务器 IP 配置
- **WHEN** `.env` 或运行环境提供服务器 IP 和 API 地址
- **THEN** 系统 SHALL 使用该配置生成运行时配置摘要，而不是只依赖本地 `localhost` 占位

#### Scenario: 读取 Postgres 配置
- **WHEN** `.env` 或运行环境提供 Postgres host、port、user、database 和 password
- **THEN** 系统 SHALL 将数据库标记为已配置，并 SHALL 不在 API 响应中返回密码

#### Scenario: 读取 Redis 配置
- **WHEN** `.env` 或运行环境提供 Redis URL 或 host/port
- **THEN** 系统 SHALL 将缓存标记为已配置，并返回脱敏后的主机和端口信息

### Requirement: 系统不得泄露敏感配置
系统 SHALL 防止数据库密码、AI key、云存储密钥等敏感信息进入源码、OpenSpec 文档、README 或健康检查响应。

#### Scenario: 健康检查脱敏
- **WHEN** 用户请求健康检查或配置状态接口
- **THEN** 响应 SHALL 不包含数据库密码、AI API key、OSS secret 或 Tavily key

#### Scenario: 文档不写明密码
- **WHEN** 项目文档描述生产环境配置
- **THEN** 文档 SHALL 使用变量名或占位说明敏感字段，不得写入真实密码

### Requirement: 前端应展示当前运行配置状态
系统 SHALL 在桌面 Web Settings 页面展示当前 API 地址和后端返回的基础设施配置状态。

#### Scenario: 展示 API 地址
- **WHEN** 用户打开 Settings 页面
- **THEN** 前端 SHALL 展示当前使用的 API 地址

#### Scenario: 展示数据库和缓存状态
- **WHEN** 后端返回 Postgres 或 Redis 已配置
- **THEN** 前端 SHALL 展示数据库和缓存的配置状态、主机和端口，不展示密码

#### Scenario: 移除过期 mock 描述
- **WHEN** 用户查看 Settings 页面
- **THEN** 页面 SHALL 不再宣称系统只使用确定性 AI mock

### Requirement: 项目文档应区分本地和服务器运行方式
系统 SHALL 在 README 中说明本地开发和服务器环境的不同配置方式。

#### Scenario: 本地开发说明
- **WHEN** 开发者阅读 README
- **THEN** 文档 SHALL 保留本地 `localhost` 启动方式

#### Scenario: 服务器配置说明
- **WHEN** 开发者阅读 README
- **THEN** 文档 SHALL 说明如何通过 `.env` 或环境变量设置服务器 API、Postgres 和 Redis 配置

### Requirement: 现有 JSON 存储流程应保持可用
系统 SHALL 在完成生产基础设施配置后继续保持当前 JSON store 工作流可用。

#### Scenario: 未迁移数据库
- **WHEN** Postgres 配置存在但业务存储仍使用 JSON store
- **THEN** 系统 SHALL 正常运行现有简历、岗位、匹配报告和 PDF 导出流程

#### Scenario: 配置缺失
- **WHEN** Postgres 或 Redis 配置缺失
- **THEN** 系统 SHALL 继续以本地开发模式运行，并在配置状态中明确标记未配置
