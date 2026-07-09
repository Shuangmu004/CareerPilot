## Why

当前前端仍存在折叠布局错乱，根因是桌面 Web 产品里混入了移动端折叠规则、硬断点缩放和 `transform: scale()`，导致 Resume Studio、A4 预览和看板在桌面宽度变化时出现跳变、挤压或错位。现在产品范围明确为桌面网页版，应按桌面工作台重新定义布局边界和验收标准。

## What Changes

- 将 CareerPilot 前端布局目标收敛为桌面 Web，不再为手机折叠体验做本次验收。
- 定义桌面最小工作宽度，低于该宽度时使用页面级横向滚动或局部滚动，而不是强行折叠所有面板。
- 移除会导致桌面错乱的移动端断点策略，尤其是 Resume Studio 中的 A4 预览缩放和三栏折叠规则。
- 重构 Resume Studio 桌面布局，使编辑区、A4 预览区、建议/记录区在桌面宽度下稳定并可滚动。
- 重构 Dashboard、Jobs 和 Applications 的桌面网格，使列宽、卡片宽度和长文本处理可预测。
- 增加桌面布局验证，覆盖 1280px、1440px、1728px 等常见桌面宽度。
- 不修改后端 API、数据模型、AI 服务或 PDF 服务。

## Capabilities

### New Capabilities

- `careerpilot-desktop-layout-stability`: 覆盖 CareerPilot 桌面 Web 的布局边界、宽度策略、A4 预览稳定性、看板稳定性和桌面验收规则。

### Modified Capabilities

- 无。

## Impact

- 主要影响 `frontend/src/styles.css` 和必要的 `frontend/src/main.jsx` 结构调整。
- 更新前端静态测试，加入桌面布局约束检查。
- 可增加桌面截图验证脚本或说明，用于检查关键桌面宽度。
- 不影响后端 API、数据库文件或 OpenSpec 主功能规格。
