# GodotGameTemplate

面向 Antigravity 的 Godot 4 游戏开发工作室模板。

- **Godot 4.x（GDScript）**：多平台游戏开发模板（支持 Android / iOS / Web / Windows / macOS 及按需微信 / 抖音小游戏），画幅方向、渲染器（`compatibility` / `mobile` / `forward_plus`）与美术风格均在立项阶段自由选择，在 `Platform` 自动加载层统一隔离平台差异。

## 前置要求

- **通用**：Python 3.10+（macOS 用户请确保 `python` 命令在 `PATH` 中可用，例如为 `python3` 建立软链接/别名，以便 Git 与插件 Hooks 正常执行）、Git
- **Git 提交校验 Hook**：克隆本仓库后建议执行一次 `git config core.hooksPath .githooks`（`start` 流程也会自动配置），强制校验英文 Conventional Commits 格式。
- **Godot 路线**：Godot 4.x（推荐 **标准版，不带 `_mono_`**；导出 Web / 小游戏时必须使用标准版，`.NET` 版不包含 Web 导出模板），需安装与 `godot --version` 完全匹配的导出模板；若目标包含 Android 需配置 Android SDK 与 JDK 17；若目标包含微信/抖音小游戏，需按需接入匹配版本的 `AnranS/godot_for_minigame` 导出插件及对应开发者工具 CLI（详见 `godot-minigame-pipeline` 技能，勿将微信安装目录直接加入 `PATH`）。
- **美术/音频增强（可选）**：若已配置 `gflow` MCP，`asset-producer` 会自动优先使用它进行 2D 资产生成、角色一致性维护、2K 放大、旁白合成以及经确认后的视频预告生成（未配置时自动降级为内置 `image-generator` 与 `gemini-api-cli`）

## 使用方式

1. 在 Antigravity 中打开本模板仓库（建议先克隆或通过 **Use this template** 创建你的游戏项目仓库）。
2. 保持默认**主智能体**即可（无需切换自定义 Agent，完整保留新版 Orchestrator 规划器/思考档位与 `/swarm` 能力；工作室规则 `rules/core.md` 会自动生效）。
3. 直接说：**"开始新项目"**，按一问一答的引导完成立项（玩法想法、目标平台、画幅与渲染器、强度与工作流档位、项目元数据、Brief、美术方向、任务拆解）。
4. （可选）随时运行 `python .agents/plugins/gamedev-godot/skills/godot-android-pipeline/scripts/android_preflight.py` 自动按 `project.yaml` 体检本机 Godot 与目标平台导出环境。

## 执行模式

`project.yaml` 的 `workflow` 提供两个可自由组合的正交开关（`loop_mode` × `execution_mode`）：

- **`workflow.loop_mode`（闭环深度）**：
  - `interactive`（默认）：单任务完成后向你汇报并等待下一步指令（`build-feature`）。
  - `autonomous`（全量自循环）：每个任务依次经过 **产品定界 → 设计契约 → 编码实现（+ 并行资产/契约测试）→ `verifier` 内环测试（失败打回 `dev`）→ 产品与设计双视角审图验收（不通过则由 `verifier` 在 `game/tests/` 补红灯回归用例并打回 `dev`）**，通过后自动提交并进入下一任务/下一阶段（受 `auto_advance_scope` 与 `outer_loop_max_rejections` 熔断保护）。
- **`workflow.execution_mode`（并发效率）**：
  - `serial`（默认）：单任务串行推进。
  - `swarm`（高效并行）：按 DAG 波次调度（`>= 2` 张文件严格互斥的就绪任务即可并行），叠加单任务内「契约先行」三线并行（`asset-producer` ∥ `dev` ∥ `verifier:SPEC_TESTS`）与跨波次设计预热；可与 `autonomous` 组合使用（配合 `/swarm` 或轻量并发 `invoke_subagent`）。
- **`workflow.dev_backend`（编码执行后端，可选）**：
  - `subagent`（默认）：由 Antigravity 内置 `dev` 子 Agent 完成编码与修复。
  - `gemini_app`（利用本地 Gemini App 额度）：反重力负责任务拆解、设计契约与独立复查测试，通过解耦桥接脚本 `tools/gemini_app_bridge.py` 将编码与修复轮派发至本地 `Gemini.exe`「任务」模式（默认适配器为 `tools/gemini_app_uia_win_1_29_3_zh_cn.py`，可用环境变量 `GEMINI_APP_DISPATCH_SCRIPT` 或 `project.yaml` 覆盖）；以哨兵文件 `done.json` 为主、只读 UIA 探测为超时兜底，连续失败达 `escalation.pro_after_rejections` 时自动降级回内置 `dev`（`pro`）兜底修复。
- **疑难 Bug / 时序与物理难题**：主 Agent 建议时由你手动触发 `/boost`。
- **跨天大型重构或引擎迁移**：主 Agent 建议时由你手动触发 `/teamwork`。

## 同步上游知识库

`gamedev-knowledge` 与 `gamedev-godot` 中的上游领域知识裁剪同步自 `awesome-gamedev-agent-skills`：

```bash
python tools/sync_gamedev_skills.py            # 按 tools/gamedev-skills.lock.json 锁定的版本同步
python tools/sync_gamedev_skills.py --dry-run  # 仅下载校验，不修改工作区
python tools/sync_gamedev_skills.py --ref v3.0.1
```

## 致谢与许可

- 工作流与分工思路参考 [Claude-Code-Game-Studios](https://github.com/donchitos/claude-code-game-studios)（MIT）。
- 引擎与游戏开发领域知识 Skills 裁剪自 [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)（Apache-2.0）。
- 发行级游戏 UI 单锚点视觉设计与去“AI 味”规范适配自 [game-ux-ui-skill](https://github.com/SillyToolValley/game-ux-ui-skill)（MIT）。
- 微信 / 抖音小游戏按需导出工具链对接 [godot_for_minigame](https://github.com/AnranS/godot_for_minigame)（MIT，未内嵌源码或二进制模板）。
- 按需前置思考技能 `reframe` / `sharpen` 思路参考 [mintuz/skills](https://github.com/mintuz/skills)（MIT）、[chrisbanes/skills](https://github.com/chrisbanes/skills)（Apache-2.0）与 [oh-my-claudecode](https://github.com/Yeachan-Heo/oh-my-claudecode)（MIT）。
- 详见 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。
