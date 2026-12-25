---
name: next-step
description: >-
  GodotGameTemplate studio workflow: inspect project.yaml, design/, and
  production/backlog.md to recommend the single best next action and skill.
  Use whenever the user asks what to do next or resumes work on the project.
---

# Next Step — Studio Navigator

Determine the exact current state of the project and propose **one** clear next action.

## Steps

1. **Inspect project state.**
   - Read `project.yaml` (`project.stage`, `engine.name`, `rigor`, `workflow.loop_mode`, `workflow.execution_mode`, `workflow.dev_backend`, `workflow.auto_advance_scope`).
   - Check existence/status of `design/game-brief.md`, `design/art-bible.md`, `production/backlog.md`, `production/tasks/*.md`, and `production/cut-list.md`.

2. **Match state to the single next action.**
   - `stage == concept` or `game/project.godot` missing -> Run `start` to configure platforms, metadata, renderer, workflow mode, and scaffold `game/`.
   - `stage == brief` or `design/game-brief.md` missing -> Run `brief` (optionally `reframe` first if the concept is vague/cross-genre).
   - `stage == art` or `design/art-bible.md` missing -> Run `art-direction`.
   - `production/backlog.md` missing -> Run `plan-tasks` (optionally `sharpen` high-risk tasks first).
   - `>= 2` independent `ready` tasks in the current wave -> Suggest `build-milestone` (parallel `/swarm` or lightweight concurrent `invoke_subagent`; note that with `workflow.loop_mode: autonomous` it will auto-advance through the wave/milestone up to `auto_advance_scope`) or `build-feature` (serial).
   - `1` `ready` task or sequential dependencies -> Run `build-feature` on the highest-priority ready task (`T-xxx`) (auto-advances through the milestone when `workflow.loop_mode: autonomous`).
   - Small ad-hoc bugfix or numeric tweak during `production` -> Use `build-feature`'s Fast-Track lane (no task-card paperwork, keep lightweight verification).
   - All MVP tasks `done` and `production/cut-list.md` missing -> Run `cut` to lock scope and polish list.
   - `cut-list.md` approved and polish tasks done -> Run `release`.

3. **Respond concisely in Simplified Chinese.**
   - State: (1) current stage & `workflow` mode summary (`loop_mode` × `execution_mode` × `dev_backend`), (2) **the one recommended action** and why, and (3) which skill (or command) to run next.
