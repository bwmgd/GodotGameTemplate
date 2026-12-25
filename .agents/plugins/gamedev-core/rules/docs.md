---
trigger: glob
globs: "**/design/**, **/production/**"
---

# Design & Production Document Standards

## Language & Style
- Write prose in **Simplified Chinese**; keep technical identifiers, file paths, and asset/task IDs in English.
- Keep documents concise and scannable. Do not pad with boilerplate.

## ID Conventions
- Brief features: `F-01`, `F-02`, ...
- Milestones: `M1`, `M2`, ...
- Task cards: `T-001`, `T-002`, ... (filenames: `production/tasks/T-001-<slug>.md`)
- Assets: `A-<family>-01`, `A-<family>-02`, ... (recorded in `production/assets/manifest.json`)

## Brief & Task Card Rules
- `design/game-brief.md` must stay within **one page** (concise bullet sections, no sprawling lore).
- Every task card under `production/tasks/` must include: 目标, 关联功能 (`F-xx`), 验收标准 (observable and testable), 允许修改的文件, 所需资源, 不在范围内, 验证步骤, 依赖, 状态 (`ready` | `in-progress` | `review` | `done` | `cut`), and 尝试次数.

## History Preservation
- Never delete historical items from `design/game-brief.md`, `production/backlog.md`, or task cards. Mark deprecated or descoped items as `cut` or `done` with a brief reason.
