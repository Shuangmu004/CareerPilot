# CareerPilot 前端

这是 CareerPilot 的 React JavaScript 前端。它提供 Dashboard、岗位分析、Resume Studio、Strategy 求职策略驾驶舱、Evidence 求职素材库、投递管道和设置页面。

## 本地运行

```bash
cd frontend
npm install
npm run dev
```

默认 API 地址是同源 `/api`，适合前后端一起由 `http://localhost:8080` 对外提供服务。如果本地开发时前后端分开跑，可以临时设置：

```bash
VITE_API_URL=http://localhost:8000/api npm run dev
```

本地打包运行示例：

```env
VITE_API_URL=/api
```

可以把上面的变量写入 `frontend/.env`，或在生产构建环境注入。Settings 页面会显示当前 API 地址，并从后端 `/api/config/status` 读取 Postgres、Redis 和 AI 配置状态。

生产环境空库是正常状态，页面会显示岗位、简历和投递记录的空状态，引导用户创建真实内容，不依赖内置演示数据。

## 上线前前端验收

前端上线默认使用同源 `/api`，不要在源码或 `.env` 中写公网服务器 IP。打包前运行：

```bash
backend/.venv/bin/pytest tests/test_frontend_static.py -q
npm run build
```

静态测试会检查核心页面、无 demo 文案、无死链接模式、无移动端折叠规则、同源 API 默认值和无明显死按钮。打包后再运行后端 packaged smoke：

```bash
python -m backend.scripts.packaged_smoke --base-url http://127.0.0.1:8080
```

桌面布局以 1440px 及以上为主要目标，页面不应出现横向拖动、控件重叠或空白主内容。

## Strategy 页面

Strategy 页面基于真实简历、目标岗位、匹配报告和投递记录展示：

- AI 求职策略报告
- 岗位优先级：`优先投递`、`改简历后投递`、`暂不建议投递`
- 面试准备包：技术题、项目深挖、行为题、自我介绍、反问问题和弱点防守

页面不会自动触发 AI 调用，用户需要点击生成或刷新。空状态会引导先创建真实简历、岗位和投递记录。

## Evidence 页面

Evidence 页面是桌面素材管理工作台，用来创建、筛选、归档真实求职素材，并查看素材被哪些 AI 输出引用。AI 候选素材区只展示待确认内容，用户可以确认、编辑后确认或拒绝；未确认候选不会进入正式素材库，也不会被后续 AI 输出当成事实引用。

空状态只引导创建或抽取真实素材，不展示内置示例项目、示例故事或 demo 候选。

## AI 结果状态

匹配报告会区分 `AI 生成`、`规则降级` 和 `生成失败`。生产环境后端必须使用 `AI_OUTPUT_MODE=strict`，此时 JD 分析、匹配报告、简历建议、策略报告、岗位优先级或面试准备包的 AI 失败会展示失败说明，不会生成规则占位结果。开发环境使用 fallback 时，规则降级报告会明确标记为“规则降级”，不会显示成 AI 成功结果。

## 常见页面问题

- `Failed to fetch`：后端不可访问或 API 地址不一致；打包部署应确认同源 `/api`。
- Settings 显示上线检查未通过：根据未通过项检查 Postgres、AI key、strict 输出、前端构建和 PDF 导出目录。
- 导出失败：查看导出记录错误说明，确认 `backend/exports` 可写且服务器具备 Chromium。
- 空状态：空库不会显示示例数据，需要先创建真实岗位、简历、素材或投递记录。
