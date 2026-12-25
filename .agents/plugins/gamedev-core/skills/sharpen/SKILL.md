---
name: sharpen
description: >-
  Optional, read-only GodotGameTemplate thinking skill for the primary agent.
  Use before `plan-tasks` or on high-risk/complex tasks (core loop, difficulty
  curve, combat feel, economy/balance, 3D visuals/performance, complex UI) to
  make a task deeper rather than bigger: define observable player change, real
  verification instruments, objective `verifier`-ready done-checks, and explicit
  non-goals. Skip unchanged for bounded bug fixes or already-clear small tasks.
---

# Sharpen — Aim a Complex Game Task Deeper, Not Bigger

Turn a vague or soft-criteria game task into an executable, objectively verifiable brief before locking `production/tasks/T-xxx-*.md` or dispatching `dev`.

**Read-only contract**: Do NOT edit `project.yaml`, `design/`, `production/`, or `game/`, and do NOT start implementation. Communicate with the user in **Simplified Chinese**, keeping technical identifiers and commands in English.

## Steps

1. **Decide whether sharpening applies (fast-skip gate).**
   - Read the target task/feature description along with `project.yaml` (`rigor`, `platforms`, `workflow`) and the smallest relevant primary files (`design/game-brief.md`, `design/art-bible.md`, or existing scripts/scenes under `game/`).
   - **Skip unchanged** if the task is already a bounded bug fix with a clear reproducer or a small, well-scoped implementation task with unambiguous acceptance criteria. State briefly why it is already sharp and stop.

2. **Name the player/consumer & observable change.**
   - State concretely who feels the result (player in a specific game state, or a downstream developer/verifier) and what **observable** behavior changes—never leave soft adjectives like "手感更好", "更平衡", or "画面更精致" ungrounded.

3. **Run the expert lens (Depth, Altitude, Range — only where applicable).**
   - **Depth (Practitioner gap & instruments)**:
     - What would a senior Godot / game designer verify here that the draft omits (e.g., edge-case frame timing, wave difficulty pacing, economy dead-ends, memory/draw-call spikes, multi-resolution UI overflow)?
     - What primary material should `dev` and `verifier` inspect instead of prose assumptions (actual `.tscn`/`.gd`/`.tres` files, simulation CSVs, profiler metrics, headless test output)?
     - Which concrete instrument replaces guesswork? Calibrate to `project.yaml` `rigor`:
       - `light`: prefer lightweight GDScript headless tests (`res://tests/test_runner.gd`) and windowed multi-state screenshot capture via `godot-verify` (`res://tests/capture/capture_runner.gd`).
       - `full`: add deterministic/Monte Carlo balance scripts, FPS/frame-time logs, and performance baselines.
       - For dynamic motion/VFX/physics tasks using Godot `--write-movie`, **never pass `--headless` with `--write-movie`** (MovieWriter requires a renderer).
     - What is the **independent outside judge** that `verifier` can check and archive under `production/qa/evidence/<task-id>/`?
   - **Altitude (Goal behind the goal — skip if scope is already fixed)**:
     - Check whether a small, reusable data-driven or test-harness lever (e.g., parameterizing a difficulty curve in `.tres`/`.json` plus a quick validation script) beats one-off hardcoding.
   - **Range (Adversarial / cross-discipline check — for high-risk systems)**:
     - Name 1–2 concrete failure modes from adjacent disciplines (e.g., player-exploit check for dominant strategies, mobile touch-target ergonomics, renderer/platform fallback check) with exact falsification checks.

4. **Lock explicit Non-goals and keep experiments executable.**
   - List **不在范围内** explicitly to prevent scope creep and protect disjoint file ownership for `plan-tasks` / Swarm.
   - For choices that a quick prototype or headless simulation can settle within scope, instruct `dev` to test and report observed numbers rather than guessing in prose.
   - Only ask the user **at most 1 concise question** (with concrete options and trade-offs) when a genuine product/taste fork cannot be settled by an experiment.

5. **Deliver a `task-card.template.md`-aligned sharpened brief and pause.**
   - Output the sharpened result mapped directly to `plan-tasks` task card fields so it can be pasted straight into `production/tasks/T-xxx-*.md`:
     - **目标**：1–2 句可观察的玩家能力或体验变化
     - **设计契约（接口、状态与资产约定）**：公开信号/方法/节点路径/数据字段/资产 ID（供 Swarm 并行与 `verifier` 编写契约测试）
     - **验收标准（可观察、可测试）**：可被 `verifier` 独立复核的客观条目（含 `production/qa/evidence/T-xxx/` 证据要求；若为 UI/HUD/菜单任务，须写明单一视觉锚点 `design/art-refs/ui/...`、`manifest.json` 中的授权字体、以及对照 `game-ui-tells.md` 的多状态截图）
     - **允许修改的文件**：区分生产文件（`dev`）与测试文件（`verifier` / `dev` in `game/tests/`），保护 Swarm 互斥文件边界
     - **不在范围内**：明确排除项与文件边界保护
     - **验证步骤**：具体的无头测试/模拟命令与 `capture_runner.gd` 窗口化截图/日志检查要点
   - Pause and ask the user to confirm before proceeding to `plan-tasks` or updating the task card.
