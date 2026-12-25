---
name: build-milestone
description: >-
  GodotGameTemplate studio workflow: high-efficiency Swarm execution across DAG
  waves (>= 2 disjoint ready tasks), Spec-First 3-way parallelism, look-ahead
  design pre-warming, and wave-level Product/Design acceptance. Composable with
  workflow.loop_mode: autonomous.
---

# Build Milestone — Swarm High-Efficiency Execution

Run parallel DAG waves (`workflow.execution_mode: swarm`) safely without Godot shared-file conflicts, composable with `workflow.loop_mode: autonomous` full self-looping.

## Preconditions (Check All Before Starting)
1. At least **2** `ready` task cards in the current DAG Wave have all dependencies satisfied.
2. Their `允许修改的文件` lists (both production files and `game/tests/` files) are **strictly disjoint**.
3. Shared engine files (`project.godot`, `export_presets.cfg`, `default_bus_layout.tres`, autoload/input-map configs, top-level scene wiring) are **NOT** assigned to any parallel task — they belong to a single serial integration task in a later wave.
4. Confirm with the user before starting if `workflow.loop_mode` is `interactive` (remind them swarm consumes quota faster than serial runs).
5. **When `workflow.dev_backend: gemini_app`**: because local `Gemini.exe` shares one UIA window and working directory, **serialize coding dispatches** one task at a time via `build-feature` (do not run two Gemini App coding jobs concurrently). Antigravity can still parallelize `verifier` (`SPEC_TESTS`), `asset-producer`, and look-ahead Wave N+1 design pre-warming alongside the active Gemini App coding dispatch.

## Four Parallelism Layers

1. **Horizontal DAG Wave Parallelism**
   - Group ready tasks by wave (`Wave 1`, `Wave 2`, ...). Each task runs inside its own isolated working copy (`workspace: "share"` / `Workspace: "share"`), executing its own `dev` ↔ `verifier:VERIFY` inner loop so one task's rework never blocks siblings.
2. **Vertical Spec-First 3-Way Parallelism (Per Task)**
   - Once a task card's `## 设计契约（接口、状态与资产约定）` is frozen, launch in parallel:
     - `asset-producer` — missing static/generated/CC0 assets owned by `asset-producer` + `manifest.json`
     - `dev` — production code & scenes under `game/src/` and `game/scenes/`
     - `verifier` (`SPEC_TESTS` mode) — contract-aligned tests under `game/tests/test_<slug>.gd` and/or `capture_runner.gd` JSON specs under `game/tests/capture/`
3. **Cross-Wave Look-Ahead Design Pre-Warming**
   - While **Wave N** executes `code <-> test`, the primary agent (or a temporary read-only `designer` worker inside `/swarm` — never a permanent extra agent) pre-warms **Wave N+1** (`sharpen` + `## 设计契约` + asset specs) so Wave N+1 starts with zero stall.
4. **Wave-End Serial Integration + Parallel Verification Fan-Out + Dual Acceptance**
   - Run **one serial `dev` integration task** to apply/wire shared files (`project.godot`, `main.tscn`, autoloads, input maps) and merge completed wave branches cleanly. Never edit `.tscn` wiring or GDScript in the primary agent.
   - Fan out wave verification in parallel where helpful:
     - Lane A: headless unit & integration tests (`res://tests/test_runner.gd`)
     - Lane B: windowed multi-state capture (`capture_runner.gd`) + UI anchor visual craft check
     - Lane C (`rigor: full` only): diff, architecture & performance review
   - Archive combined wave evidence under `production/qa/evidence/M<n>/` (or per-task `production/qa/evidence/T-xxx/`).
   - **Wave-level Product & Design Acceptance (primary agent)**: inspect primary screenshots and logs via `read_file` against `design/game-brief.md` and `design/art-bible.md`. Any rejection routes through `verifier` (`ADD_REGRESSION`) → `dev` fix → `verifier` (`VERIFY`) → re-accept, obeying `workflow.outer_loop_max_rejections`.

## Dual Launch Paths

Check whether the native `swarm` tool is active in the current session:

- **Path A — `swarm` tool IS active** (user started `/swarm`):
  1. Read the built-in `swarm_pane` skill first.
  2. Read `swarm.worker_model`, `swarm.verifier_model`, and `workflow.*` from `project.yaml`.
  3. Call `swarm` (`action: "title"`) to name the milestone swarm.
  4. For each task in the current wave, add workers with `workspace: "share"`:
     - `dev` worker (`name: "t-xxx"`, `model: swarm.worker_model` if set)
     - Optional `verifier` Spec-First worker (`name: "t-xxx-test"`, `model: swarm.verifier_model` if set) writing only `game/tests/` for that task
     - Optional read-only `designer` worker (`name: "design-next"`) pre-warming Wave N+1 contracts
  5. Instruct the shared/wave `@verifier` worker to read `.agents/plugins/gamedev-core/agents/verifier.md`, follow all 3 modes (`VERIFY` / `SPEC_TESTS` / `ADD_REGRESSION`) and `production/qa/` + `game/tests/` boundaries, and use `model: swarm.verifier_model` if configured.

- **Path B — `swarm` tool is NOT active** (normal primary agent turn):
  1. Do **not** attempt to call `swarm` (custom agents do not mount `swarm` statically).
  2. You have two clean options:
     - **Lightweight concurrency**: invoke 2–3 disjoint `dev` / `asset-producer` / `verifier:SPEC_TESTS` subagents directly in parallel using `invoke_subagent(..., Workspace="share")` (or `inherit` when disjoint within the same workspace for quick intra-task 3-way prep), integrate sequentially, and verify.
     - **Full cross-model Swarm handoff**: print the wave's disjoint ownership table and a **ready-to-copy `/swarm` prompt** containing each `T-xxx` card path, production vs `game/tests/` ownership, explicit shared-file exclusions, `dev.md`/`verifier.md` instructions, and `swarm.verifier_model`.

## Worker Brief Template
```text
Your role: read `.agents/plugins/gamedev-core/agents/dev.md` and follow all its rules.
Task card: production/tasks/T-xxx-<slug>.md (follow ## 设计契约 strictly)
You own ONLY (production): <exact game/src and game/scenes paths>
Do NOT touch: game/tests/ verifier-authored tests, project.godot, export_presets.cfg, default_bus_layout.tres, autoload/input-map settings, or any other task's files.
Done when: all acceptance criteria in the task card pass AND your self-check command output is posted on the board.
```

## Verifier `SPEC_TESTS` Brief Template
```text
Your role: read `.agents/plugins/gamedev-core/agents/verifier.md` and run in mode SPEC_TESTS.
Task card: production/tasks/T-xxx-<slug>.md (derive assertions strictly from ## 设计契约)
You own ONLY: <exact game/tests/ paths>
Do NOT touch: game/src/, game/scenes/, game/assets/, game/project.godot, design/, or production/backlog.md.
Done when: contract tests/capture specs are written and STATUS: SPEC_TESTS_READY is posted on the board.
```

## Post-Landing & Auto-Advance
1. Integrate shared files (if any) via one serial `dev` task and pass wave-level verification + Product/Design acceptance.
2. Update task cards and `production/backlog.md` to `done`; if `project.yaml` `project.stage` is still `planned`, set it to `production` **and** sync the top-level `- **当前阶段**：` header in `production/backlog.md` to `production`. Create **one Conventional Commit per completed task card**.
3. Kill finished swarm workers (if running as `/swarm` coordinator).
4. **If `workflow.loop_mode: autonomous`**: automatically advance to the next Wave (or `build-feature` if only 1 task remains) until hitting `workflow.auto_advance_scope` (`milestone` stops and presents milestone playtest report; `full` continues until `cut`/`release`).
5. **If `workflow.loop_mode: interactive`**: report wave/milestone results to the user in Simplified Chinese and wait for direction.
