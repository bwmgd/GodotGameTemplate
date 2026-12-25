---
name: plan-tasks
description: >-
  GodotGameTemplate studio workflow: decompose the approved brief and art bible
  into production/backlog.md and concrete task cards under production/tasks/.
  Marks swarm-eligible independent tasks with disjoint file ownership and acts
  as the mandatory user approval gate before execution begins.
---

# Plan Tasks — Backlog & Task Cards (Execution Gate)

Break the approved design into executable, verifiable task cards before invoking `dev`.

## Steps

1. **Read design inputs.**
   - Read `project.yaml` (`rigor`, `workflow`, `platforms`), `design/game-brief.md`, and `design/art-bible.md`.
   - Inspect existing files in `game/` to avoid file-ownership collisions.
   - *(Optional gate)* For high-risk or complex tasks (core loop, difficulty curve, combat feel, economy/balance, 3D visuals/performance, complex UI), optionally invoke `sharpen` first to tighten observable acceptance criteria, primary evidence, and non-goals; skip for already-clear small tasks.

2. **Design milestones, DAG waves & task breakdown.**
   - Group MVP features (`F-01`, `F-02`, ...) into milestones (`M1` = first playable core loop, `M2` = content/UI/polish), and assign each task to a dependency **Wave (`Wave 1`, `Wave 2`, ...)**.
   - Keep each task card small enough for one focused `dev` run and one verifiable test/screenshot pass.
   - Explicitly partition **允许修改的文件** into production files (`dev`) and test/capture files (`verifier` / `dev` in `game/tests/`) so parallelizable tasks have **strictly disjoint file ownership**; shared engine files (`project.godot`, `export_presets.cfg`, `default_bus_layout.tres`, autoloads, input maps, top-level scene wiring) must belong to a single setup/integration task in a later wave and never to parallel swarm workers.
   - Whenever `workflow.loop_mode` is `autonomous` or `workflow.execution_mode` is `swarm`, populate `## 设计契约（接口、状态与资产约定）` on every task card (public signals, method signatures, node paths/groups, data schemas, UI states, arena bounds, asset IDs) so `dev`, `asset-producer`, and `verifier` (`SPEC_TESTS`) can work in parallel without guessing.
   - **UI / HUD / Menu task cards**: Must reference the approved UI single anchor (`design/art-refs/ui/...`), list the licensed UI font asset (`A-font-*` in `所需资源`, never engine default fallback), and define **multi-state screenshot acceptance criteria** (e.g., `title`, `hud`, `pause`, `gameover`, plus stressed states) verified against `game-ux-ui-design` (`references/game-ui-tells.md`).

3. **Write `production/backlog.md` and task cards.**
   - Use [backlog.template.md](./resources/backlog.template.md) for `production/backlog.md`.
   - Write each task card to `production/tasks/T-xxx-<slug>.md` using [task-card.template.md](./resources/task-card.template.md) in **Simplified Chinese**.
   - Mark `可并行(Swarm)` = `是` whenever **`>= 2`** tasks in the same wave have zero shared-file overlap (including `game/tests/`) and no unresolved dependencies.

4. **User approval gate.**
   - Present the milestone plan, task list, and swarm-parallel candidates to the user.
   - **Do NOT start `build-feature` or `build-milestone` until the user explicitly confirms the backlog.**
   - Upon confirmation:
     - Update `project.yaml` `project.stage: planned`.
     - Create one clean baseline commit (`chore(init): commit kickoff brief, art bible and backlog`) staging `project.yaml`, `game/` scaffold, `design/`, `production/backlog.md`, and `production/tasks/` so the first `build-feature` commit (`T-001`) contains only `T-001` changes.

## Verification
- Confirm `production/backlog.md` and all `T-xxx-*.md` task cards exist, every card lists `允许修改的文件` and testable `验收标准`, `project.yaml` shows `stage: planned`, and `git status` is clean after the baseline commit.
