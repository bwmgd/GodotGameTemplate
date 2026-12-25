# gamedev-godot

Godot 4.x（GDScript，多平台：Android / 桌面 / Web / iOS / 按需微信与抖音小游戏）引擎工具包插件。

## 包含内容

- **Rules**：
  - `rules/gdscript.md`（`*.gd`：静态类型、信号、数据驱动、`InputMap`、`Platform` 抽象层、无头测试）
  - `rules/godot-project.md`（`*.tscn`、`*.tres`、`project.godot`、`export_presets.cfg`：安全编辑、单写者约束、渲染器策略）
- **自研 Skills（5 个）**：
  - `godot-setup`：依据 `project.yaml` 生成多平台 Godot 4.x 项目骨架、音频三总线（`Master / Music / SFX`）、`Platform` 跨平台适配层（支持安全区与小游戏胶囊同行对齐）、自动发现 `test_runner.gd` 与多状态 `capture_runner.gd`
  - `godot-android-pipeline`：多端环境自动体检（`android_preflight.py --target auto`）、命令行导出 APK/AAB 与 `adb` 真机部署
  - `godot-minigame-pipeline`：微信/抖音小游戏按需导出、主包 `<= 4 MB` 审计（`export_minigame.py`）与无版本绑定的避坑验证规范
  - `godot-verify`：无头测试、单次多状态截图证据与 `adb` 安全截图规范
  - `godot-stylized-look`：通用抗模糊与渲染清晰度清单、Forward+ / GI / Shadow 与 3D 生产参考（`references/lighting-gi-and-shadows.md`），以及可选风格化着色配方
- **同步自上游的 Godot Skills（15 个）**：除 `godot-csharp` 外的全部 Godot 4.x Skills。
