# T-xxx：{{任务标题}}

- **关联功能**：`F-xx`
- **所属里程碑**：`M1`
- **所属波次**：`Wave 1`
- **状态**：`ready`（`ready` | `in-progress` | `review` | `done` | `cut`）
- **尝试次数（内环）**：`0`
- **外环打回次数**：`0`
- **依赖**：无

## 目标
用 1–2 句话说明本任务交付给玩家的可观察能力。

## 设计契约（接口、状态与资产约定）
- 冻结公开信号、方法签名、节点路径/Group、数据 Schema、UI 状态与资产 ID，供 `dev`、`asset-producer` 与 `verifier`（`SPEC_TESTS`）并行对齐。

## 验收标准（可观察、可测试）
1. 
2. 
3. 游戏实际运行无报错，并在 `production/qa/evidence/T-xxx/` 留下截图与日志证据。
4. （仅 UI/HUD/菜单任务）已加载项目授权字体（非引擎默认字体），并在 `production/qa/evidence/T-xxx/` 留存多状态截图（如 `title`/`hud`/`pause`/`gameover` 及极限态），与 `design/art-refs/ui/` 锚点及 `game-ui-tells.md` 对照无明显“AI 味”回退。

## 允许修改的文件
- 生产代码/场景（`dev`）：`game/src/...`、`game/scenes/...`
- 测试/采集脚本（`verifier` / `dev`）：`game/tests/...`

## 所需资源（Asset Specs）
- 无（或列出 `design/assets/<family>.md` 及期望资产 ID）

## 不在范围内
- 

## 验证步骤
1. 自动化/无头测试命令：
2. 窗口化运行与截图/日志检查要点：（UI 任务需按状态分别截图并与单一视觉锚点并排审阅）
