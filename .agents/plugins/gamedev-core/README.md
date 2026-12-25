# gamedev-core

工作室核心插件，配合 Antigravity 内置**主智能体（primary agent）**与全局规则 `rules/core.md` 工作，并提供 3 个专业子 Agent（`dev`、`asset-producer`、`verifier`）、工作流 Skills 与生命周期 Hooks。

## 包含内容

- **Rules**：`rules/core.md`（全局语言、目录边界、完成定义与提交规范）、`rules/docs.md`（设计/生产文档规范）
- **Agents**（直接使用内置主智能体协调，不再定义自定义 `mainAgent`）：
  - `dev`（代码执行者：`model: inherit`）
  - `asset-producer`（资源生产：`model: flash`，优先接入 `gflow` MCP 负责 2D 资产、角色一致性、2K 放大、旁白及经批准的视频片段，并保留 `image-generator` / `gemini-api` 降级通道）
  - `verifier`（独立验收、契约测试与回归用例：`model: inherit`，可写范围严格限定为 `production/qa/` 与 `game/tests/`，对生产代码/场景/资源保持只读）
- **Skills**：12 个工作室核心工作流 Skills：
  - 按需前置思考（只读）：`reframe`（术语对齐与盲区识别）、`sharpen`（复杂任务验收标准与非目标锐化）
  - 立项与规划：`start`、`brief`、`art-direction`、`plan-tasks`、`asset-spec`
  - 执行与导航：`build-feature`、`build-milestone`、`next-step`
  - 收尾与发版：`cut`、`release`
- **Hooks**：
  - `gamedev-session-context`（`SessionStart` -> `hooks/session_context.py`：注入 `project.yaml` 当前阶段/引擎/强度摘要）
  - 配合仓库根目录 `.githooks/commit-msg`（`commit_msg_check.py`）校验英文 Conventional Commits；`workflow` 通过 `loop_mode`（`interactive` / `autonomous`）、`execution_mode`（`serial` / `swarm`）与 `dev_backend`（`subagent` / `gemini_app`）三个正交开关组合控制执行方式。

## 运行时约束与设计依据

> 精简保留对模板结构长期有效的 Antigravity 运行时约束：

1. **使用内置主智能体与子 Agent 工具白名单隔离**：主控角色职责直接写在 `rules/core.md`（`always_on`）中，始终使用 Antigravity 内置主智能体，完整保留新版 Orchestrator 规划器/思考档位菜单与原生 `/swarm` 支持；`verifier` 启用 `edit_file` 仅限用于 `production/qa/` 与 `game/tests/`（方案 A：支持 Spec-First 契约测试与外环打回红灯回归测试，严禁改动 `game/src/`、`game/scenes/`、`game/assets/`、`game/project.godot` 及设计文档）；`swarm` 不可写入静态 `tools:`（需由用户输入 `/swarm` 动态注入协调器工具）。
2. **Skills 布局约束**：Agent Frontmatter 的 `skills:` 仅解析 `agents/` 下的私有子目录且始终继承全局 Skills，因此技能统一采用标准 `plugins/<name>/skills/` 目录布局。
3. **MCP 工具继承**：已启用的 MCP 工具（含懒加载 `call_mcp_tool`、`list_resources`、`read_resource`）会被子 Agent 自动继承，无需重复写入 `tools:`。
4. **`PreToolUse` Hook 中性放行**：不打印任何标准输出直接 `return 0` 才算中性放行；打印 `{}` 会被运行时视为空原因拒绝调用。
5. **工作区插件按项目启停**：如需在特定项目中停用某个工作区插件，可在对应 `plugin.json` 中设置 `"disabled": true` 并随仓库提交。
