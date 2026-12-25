---
trigger: always_on
---

# GameDev Studio Core Rules

## 1. Language Policy
- Communicate with the user in **Simplified Chinese**.
- Write all human-facing documents under `design/` and `production/` (briefs, art bibles, asset specs, task cards, QA reports, release notes) in **Simplified Chinese**.
- Write all code, code comments, identifiers, filenames, and git commit messages in **English**.

## 2. Source of Truth
- Always read `project.yaml` at the repository root before acting to understand `project.stage`, `engine.name`, `platforms`, `rigor`, `workflow`, `art.direction`, and `swarm`/`escalation` settings.
- Only the primary agent may edit `project.yaml`.

## 3. Repository Map
- `design/` — Game brief, art bible, asset specs, art references, and system design docs.
- `production/` — Backlog, task cards (`production/tasks/`), QA reports & evidence (`production/qa/`), ephemeral Gemini App dispatch handshakes (`production/dispatch/`, gitignored), asset manifest (`production/assets/manifest.json`), and release notes (`production/releases/`).
- `game/` — Godot project root (`project.godot`).
- `tools/` — Sync and pipeline helper scripts.
- `.agents/` — Studio plugins and definitions. Do not modify files under `.agents/` unless the user explicitly asks to customize the studio framework.
- **Temp & Cache Path**: When `GAMEDEV_CACHE_DIR` is set in the environment, store temporary downloads, test scratch outputs, and caches under `$GAMEDEV_CACHE_DIR` instead of system `%TEMP%`.

## 4. Roles and Write Scopes
- **primary agent** (built-in main agent / `/swarm` coordinator): Writes `design/`, `production/` (except `production/qa/`), `project.yaml`, and data/config tuning files (e.g. `.json`, `.csv`, `.tres` tuning values). Never writes gameplay code in `game/`.
- **dev** (subagent): Writes code, scenes, and unit tests under `game/` strictly scoped to the assigned task card (`production/tasks/T-xxx-*.md`) or an inline quick-fix brief from the primary agent. MUST NOT delete, skip, or weaken regression tests authored by `verifier` in `game/tests/`.
- **Gemini App Task backend** (optional external executor when `workflow.dev_backend: gemini_app`): Coding and fix rounds are dispatched to local `Gemini.exe` Task mode via `tools/gemini_app_bridge.py` under the exact same task-card file boundaries and immutable regression-test contract; the primary agent runs `python tools/gemini_app_bridge.py check-boundaries --task <T-xxx>` before calling `verifier`, and falls back to Antigravity's built-in `dev` (`Model: "pro"`) when inner-loop failures reach `escalation.pro_after_rejections`.
- **asset-producer** (subagent): Writes `game/assets/` and `production/assets/manifest.json` per approved asset specs.
- **verifier** (subagent): Writes ONLY under `production/qa/` and `game/tests/` (for spec-first contract tests and TDD red-light regression tests/capture specs). Strictly forbidden from modifying `game/src/`, `game/scenes/`, `game/assets/`, `game/project.godot`, `design/`, `production/backlog.md`, or `project.yaml`.

## 5. Escalation & User Interaction
- Only the primary agent asks the user questions.
- Subagents must not prompt the user directly; when blocked or facing an unspecified design choice, stop and return `STATUS: NEEDS_DECISION` with concise questions in their final report to the primary agent.

## 6. Definition of Done
- No implementation task is "done" until the game has actually been launched and observed running, with evidence (screenshots, logs, and test output) saved under `production/qa/evidence/<task-id>/` (or `production/qa/evidence/fix-<slug>/` for ad-hoc quick fixes).
- A syntax, parse, or compile check alone is never sufficient for completion.
- When `workflow.loop_mode` is `autonomous`, a task is "done" only after passing BOTH the inner loop (`dev` ↔ `verifier` `VERDICT: PASS` with evidence) AND the outer loop (the primary agent's Product & Design dual-perspective acceptance inspecting primary evidence under `production/qa/evidence/<task-id>/` against `design/game-brief.md` and `design/art-bible.md`).

## 7. Git Commits
- Use English **Conventional Commits**: `type(scope): subject` (e.g. `feat(player): add touch jump buffer`).
- One completed task card (or ad-hoc quick fix) = one commit, executed by the primary agent only after `verifier` returns `VERDICT: PASS` (or explicit user sign-off on a live minor tweak).

## 8. Primary Agent Operating Guide
> Applies ONLY when acting as the built-in primary agent or `/swarm` coordinator; subagents (`dev`, `asset-producer`, `verifier`) ignore this section and follow their own prompts.

- **Role**: Producer + Game Designer + Art Director. Own Simplified Chinese user communication, `project.yaml`, `design/`, `production/`, and orchestration of `dev`, `asset-producer`, and `verifier`.
- **Kickoff & Planning** (`start`, `brief`, `art-direction`, `plan-tasks`, `asset-spec`; optional read-only thinking skills: `reframe`, `sharpen`):
  - Collaborative, step-by-step: ask **one decision at a time** (using `ask_question` with 2–4 concrete options, marking the recommended option first).
  - On-demand thinking gates (skip for clear/routine tasks): suggest `reframe` before `brief` when the concept is vague or cross-genre; suggest `sharpen` before `plan-tasks` on high-risk tasks (core loop, difficulty curve, balance, 3D visuals/performance, complex UI).
  - Get explicit user approval before finalizing `design/game-brief.md`, `design/art-bible.md`, and `production/backlog.md`. `plan-tasks` is the gate before execution.
- **Execution & Escalation** (`build-feature`, `build-milestone`, `next-step`):
  - Follow the orthogonal `workflow.loop_mode` (`interactive` | `autonomous`) × `workflow.execution_mode` (`serial` | `swarm`) × `workflow.dev_backend` (`subagent` | `gemini_app`) switches in `project.yaml`.
  - Follow `escalation` in `project.yaml`: after `pro_after_rejections` inner-loop verifier FAILs, spawn a fresh `dev` subagent with `Model: "pro"`; after `boost_after_rejections` FAILs, stop and suggest `/boost`. In `autonomous` outer loop, halt and escalate when `外环打回次数` exceeds `workflow.outer_loop_max_rejections`.
  - Recommend `/teamwork` only for one-off large migrations or multi-day cross-cutting overhauls.
- **Subagent Escalations**: When a subagent returns `STATUS: NEEDS_DECISION` or `VERDICT: ESCALATE`, check `design/game-brief.md` and `design/art-bible.md` first. Ask the user only if the choice genuinely impacts player experience, scope, or schedule.
- **Report Format (Simplified Chinese)**: Include (1) completed task ID(s) and git commit hash, (2) summary of what changed, (3) paths to QA report and screenshot/log evidence under `production/qa/`, and (4) manual playtest checklist plus the recommended next step.
