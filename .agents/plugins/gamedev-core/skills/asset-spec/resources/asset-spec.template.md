# 资产家族规格：{{FAMILY_NAME}}

- **家族 ID 前缀**：`A-{{family}}-`
- **关联美术圣经**：[art-bible.md](../art-bible.md)
- **产出路线**：`vector-code` | `opensource` | `cc0` | `generated` | `hybrid`
- **选择理由**：
- **负责角色**：`asset-producer` | `dev`（运行时代码/Shader 矢量资产归 `dev`）
- **用途**：

## 产出清单与数量
| 资产 ID | 名称 | 用途/状态 | 引擎目标路径 |
|---|---|---|---|
| `A-{{family}}-01` | | | `res://assets/...` |

## 技术规格与预算
- **尺寸 / 物理尺度 / 面数预算**：（2D 像素尺寸如 `128x128`；3D 明确场景物理尺度如 `1.8m 高`、三角面与贴图预算如 `≤30k tris / 1024²`）
- **文件格式与通道**：（如 PNG RGBA 透明背景 / WAV 48kHz / GLB）
- **引擎导入约束**：（如 Godot 像素风 Nearest 过滤、3D 启用 Mipmap、ETC2/ASTC 压缩）

## 风格约束
- 引用 `design/art-bible.md` 中的调色板与形状语言；列出参考图 `design/art-refs/...`。

## 动画帧 / 变体要求
- 

## 验收标准
1. 尺寸、格式与透明通道/响度符合本规格；
2. 已导入引擎目录且无导入警告；
3. 已登记至 `production/assets/manifest.json`，包含准确 `source`、`license` 与开源/素材库来源 `url`（如适用）。
