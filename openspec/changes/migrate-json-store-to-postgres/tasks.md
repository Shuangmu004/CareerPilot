## 1. 测试准备

- [x] 1.1 新增 store 合同测试，覆盖 `load`、`save`、`get_item`、`upsert_item`、`delete_item`、`update_item`
- [x] 1.2 新增 JSON fallback 测试，确认未配置 Postgres 时继续使用 `JsonStore`
- [x] 1.3 新增配置状态测试，确认当前业务存储模式可显示为 `json` 或 `postgres`
- [x] 1.4 新增 Postgres 集成测试入口，只有存在 `TEST_DATABASE_URL` 时运行
- [x] 1.5 新增迁移脚本测试，确认 JSON 数据可导入 store 且不会重复

## 2. Store 抽象

- [x] 2.1 新增 `BaseStore` 协议或抽象类，定义现有 store 方法
- [x] 2.2 调整 `JsonStore` 实现 `BaseStore`，保持现有行为不变
- [x] 2.3 调整 `CareerPilotService` 类型依赖为 store 抽象
- [x] 2.4 确认现有 API 测试在 JSON store 下全部通过

## 3. Postgres Store

- [x] 3.1 添加 Postgres 依赖，优先使用轻量 `psycopg[binary]`
- [x] 3.2 新增 `PostgresStore`，使用 `careerpilot_records(collection, id, payload)` 存储 JSONB
- [x] 3.3 实现 `load` 和 `save`，能在 `ApiState` 与 Postgres 记录之间转换
- [x] 3.4 实现 `get_item`、`upsert_item`、`delete_item`、`update_item`
- [x] 3.5 确保数据库错误不在异常信息中泄露完整 DSN 或密码

## 4. 初始化与迁移脚本

- [x] 4.1 新增数据库初始化脚本，创建 `careerpilot_records` 表和索引
- [x] 4.2 新增 JSON 导入 Postgres 脚本，支持指定 JSON 路径和数据库连接
- [x] 4.3 导入脚本使用 upsert，重复执行不得产生重复记录
- [x] 4.4 脚本输出导入统计，不输出数据库密码或完整 DSN

## 5. 启动配置与状态展示

- [x] 5.1 新增 store 选择逻辑，支持 `CAREERPILOT_STORE=json|postgres`
- [x] 5.2 当选择 `postgres` 且 `DATABASE_URL` 可用时使用 `PostgresStore`
- [x] 5.3 当选择 `json` 或数据库未配置时使用 `JsonStore`
- [x] 5.4 更新 `/api/config/status`，展示当前业务存储模式和 Postgres 是否启用为业务存储
- [x] 5.5 更新 Settings 页面文案，区分“Postgres 已配置”和“Postgres 正在作为业务存储使用”

## 6. 文档

- [x] 6.1 更新 README，说明 `CAREERPILOT_STORE`、`DATABASE_URL` 和 JSON fallback
- [x] 6.2 添加初始化数据库和导入 JSON 数据的命令说明
- [x] 6.3 文档中只使用 `<password>` 占位，不写入真实数据库密码

## 7. 验证

- [x] 7.1 运行后端测试，确认 JSON fallback 与现有 API 合同通过
- [x] 7.2 运行前端构建，确认 Settings 文案改动可构建
- [x] 7.3 如提供 `TEST_DATABASE_URL`，运行 Postgres 集成测试和 JSON 导入验证
- [x] 7.4 手动验证 `/api/config/status` 不包含密码或完整 DSN
