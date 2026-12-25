# 《{{PROJECT_NAME}}》美术圣经（Art Bible）

- **美术方向**：`{{ART_DIRECTION}}`（在立项/美术阶段自由选择，如 `stylized` / `pixel` / `minimal-vector` / `hand-drawn` / `realistic-pbr`）
- **子风格**：
- **参考图目录**：`design/art-refs/`（列出已生成参考图文件名与用途）

## 调色板与色彩分工
- **主色调（背景/环境）**：`#______`、`#______`
- **角色/可交互物高对比色**：`#______`、`#______`
- **危险/提示/奖励强调色**：`#______`、`#______`

## 形状语言与比例规范
- **轮廓与剪影**：
- **比例基准**：（如角色身高 vs 障碍物/镜头占比，3D 默认 `1 unit = 1 m`）

## 分辨率 / 密度规范
- **2D 像素密度 / Canvas 基准分辨率**：（如 `720x1280` 竖屏或 `1280x720` 横屏，`canvas_items` + `expand`）
- **3D 面数与 Texel Density**：

## 光照与后处理基调
- **光照方案**：（依据所选渲染器填写：`compatibility` / `mobile` / `forward_plus`，如烘焙光照、渐变环境光或实时阴影）
- **后处理限制**：（按目标平台预算设定：移动端/小游戏控制 Draw Calls 与透明叠层，避免重度 TAA/DOF；桌面端按性能预算开放）

## UI 单一视觉锚点与排版规范
- **单一视觉锚点（Single Anchor）**：`design/art-refs/ui/<screen>/anchor.png`（来源：App Store / Google Play / Steam 商店页或实机截图，附出处链接；写明借鉴的结构机制与必须替换的品牌元素）
- **界面分层基调**：
  - `Operate`（局内 HUD）：极简低遮挡、无多余卡片框，条件元素（连击/增益）在空闲态隐藏
  - `Manage`（商店/设置/背包）：清晰层级与快速扫读密度
  - `Experience`（标题/结算）：按锚点优先将文字与主 CTA 叠加在活场景+轻量遮罩上，禁止无意义宣传副标题与冗余标签
- **字体家族（禁止沿用引擎默认字体）**：主展示字体（`SIL OFL` 开源字体，由 `asset-producer` 纳入 `manifest.json`）+ 表格数字（`tnum`）策略
- **表面与层级规则**：明确无框排版或特定面板语言、唯一主焦点 CTA、克制的对比/投影（禁用无理由毛玻璃卡片、暗黑切角仪表盘堆砌与糊边霓虹描边）

## 资源家族清单（Asset Families）
| 家族名 | 用途 | 产出路线（vector-code / opensource / generated / hybrid） | 归属（dev / asset-producer） | 规格文件（待写） |
|---|---|---|---|---|
| `hero` | 主角 | | | `design/assets/hero.md` |
| `fonts` | UI 展示与数字字体（SIL OFL） | `opensource` | `asset-producer` | `design/assets/fonts.md` |

## 引擎技术约束摘要
- （结合 `godot-stylized-look` 抗模糊清晰度清单及目标平台要求填入导入、抗锯齿、压缩与着色器约束）
