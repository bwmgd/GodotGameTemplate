---
name: build-feature
description: >-
  GodotGameTemplate studio workflow: implement and verify one ready task card
  end-to-end (supporting both interactive and autonomous dual-loop modes).
  Orchestrates Product scope, Design contract, asset-producer, dev, verifier
  (VERIFY / SPEC_TESTS / ADD_REGRESSION), and Product/Design acceptance with
  automatic model escalation and circuit breakers.
---

# Build Feature — Dual-Loop Task Execution

Execute one `ready` task card from `production/tasks/` through a clean dual-loop pipeline (`workflow.loop_mode`: `interactive` | `autonomous`), then commit upon passing.

## Steps

1. **Select a ready task card & confirm Product scope.**
   - Read `project.yaml` (`rigor`, `workflow.loop_mode`, `workflow.execution_mode`, `workflow.dev_backend`, `workflow.auto_advance_scope`, `workflow.outer_loop_max_rejections`, `workflow.gemini_app.*`, `escalation.pro_after_rejections`, `escalation.boost_after_rejections`, `project.stage`).
   - Pick the next `ready` task card (`production/tasks/T-xxx-*.md`) whose dependencies are `done`.
   - Confirm Product scope against `design/game-brief.md` (`F-xx`, player goal, and explicit `不在范围内`).
   - Set task status to `in-progress` (and update `production/backlog.md`).

2. **Freeze Design Contract & start parallel prep (if needed).**
   - Ensure `## 设计契约（接口、状态与资产约定）` is concrete and unambiguous (signals, method signatures, node paths/groups, data schemas, UI states, asset IDs, and disjoint `允许修改的文件`).
   - Check `所需资源` against `production/assets/manifest.json`. Invoke `asset-producer` ONLY for missing assets owned by `asset-producer` (`generated`, `opensource`/`cc0`, or static `.svg`). Runtime `vector-code` visuals/audio belong to `dev`.
   - *(Optional Spec-First parallelism when `workflow.execution_mode: swarm` or contract tests are beneficial)*: invoke `verifier` with mode `SPEC_TESTS` to author contract tests under `game/tests/` in parallel with `asset-producer` and/or `dev`.

3. **Delegate implementation (`dev` subagent OR `gemini_app` backend).**
   - **If `workflow.dev_backend` is `subagent` (default)**:
     - Invoke `dev` (`TypeName: "dev"`, `Model: "inherit"`) with the task-card path and clear instruction to implement only the task card's scope (never weakening `verifier`-authored tests in `game/tests/`) and run its self-check.
     - If `dev` returns `STATUS: NEEDS_DECISION`, check `design/game-brief.md` and `design/art-bible.md`. Answer `dev` via `send_message` using its `conversationId`; only ask the user if the choice affects player experience or scope.
     - If `dev` returns `STATUS: BLOCKED`, resolve the missing dependency or inform the user.
   - **If `workflow.dev_backend` is `gemini_app`**:
     - Dispatch round `r<n>` to local `Gemini.exe` Task mode via `run_command` (`WaitMsBeforeAsync: 5000`, `NotificationTimeoutSeconds: 600`):
       `python tools/gemini_app_bridge.py dispatch --task <T-xxx> --round <n> --wait`
     - End the turn / wait reactively (0-token background wakeup; never poll in a loop).
     - On wakeup, inspect the bridge stdout JSON:
       - `NEEDS_ATTENTION` or `TIMEOUT`: notify the user in Simplified Chinese (e.g. `Gemini.exe` is waiting for manual approval or timed out) and stop for guidance.
       - `report.status == "NEEDS_DECISION"` or `"BLOCKED"`: resolve against `design/game-brief.md` / `design/art-bible.md` and re-dispatch `r(n+1)` with `--extra-notes`, or ask the user if it impacts player experience/scope.
       - `DONE` or `DONE_NO_SENTINEL`: run `python tools/gemini_app_bridge.py check-boundaries --task <T-xxx>` **before** calling `verifier`. (`DONE` with `self_check: "NOT_RUN: ..."` is valid when the external environment restricts shell execution — proceed directly to Step 4 so `verifier` executes the Godot test suite.) If `violations` is non-empty, revert unauthorized edits or re-dispatch a fix round to Gemini App; otherwise proceed to Step 4.

4. **Inner Loop — Independent verification (`dev` / `gemini_app` ↔ `verifier:VERIFY`).**
   - Once implementation returns `STATUS: DONE` (or `DONE_NO_SENTINEL` passing boundary audit), update the task card status to `review`.
   - Invoke `verifier` (`TypeName: "verifier"`, `Model: "inherit"`, mode `VERIFY`) passing: task-card path, implementation report (`CHANGED`, `HOW_TO_RUN`, `SELF_CHECK`), `rigor`, and review round `r<n>`.
   - For UI/HUD/menu/overlay tasks, also pass the UI single-anchor path (`design/art-refs/ui/...`).
   - **If `VERDICT: FAIL`**:
     - Increment `尝试次数（内环）` on the task card.
     - If `attempts < escalation.pro_after_rejections`:
       - Under `subagent`: send `REPORT` and `FINDINGS` to the **same** `dev` conversation via `send_message`.
       - Under `gemini_app`: re-dispatch round `r(n+1)` to Gemini App via `python tools/gemini_app_bridge.py dispatch --task <T-xxx> --round <n+1> --qa-report <REPORT> --wait` (background task, reactive wakeup, run `check-boundaries` upon return).
       - Then re-verify with `verifier`.
     - If `attempts == escalation.pro_after_rejections`: spawn a **fresh** Antigravity built-in `dev` subagent with `Model: "pro"` (even when `dev_backend` is `gemini_app`, automatically falling back to built-in `dev(pro)`) and pass the task card + verifier report, then re-verify with `verifier`.
     - If `attempts >= escalation.boost_after_rejections`: stop the loop, report blockers to the user in Simplified Chinese, and recommend `/boost`.
   - **If `VERDICT: ESCALATE`**:
     - Review the issue with the user before retrying.

5. **Outer Loop — Product & Design Dual-Perspective Acceptance (primary agent).**
   - After `verifier` returns `VERDICT: PASS`, verify screenshot/log evidence files exist under `production/qa/evidence/<task-id>/` and `production/qa/<task-id>-r<n>.md` exists.
   - **Inspect primary evidence directly via `read_file`** (screenshots, logs, QA report) — never accept solely on `verifier`'s text verdict:
     - **产品视角**：对照 `design/game-brief.md`，检查核心循环体验、第一分钟可读性、操作反馈与失败归因，无偏离 MVP。
     - **设计/美术视角**：对照 `design/art-bible.md`（及 UI 单一锚点与 `game-ui-tells.md`），检查轮廓辨识度、配色层级、信息密度与节奏。
   - **If `REJECT` (autonomous outer loop or user-flagged issue)**:
     - Increment `外环打回次数` on the task card.
     - If `outer_rejections > workflow.outer_loop_max_rejections`: halt the loop, report the evidence and Product/Design trade-off to the user in Simplified Chinese, and wait for a decision.
     - Otherwise: invoke `verifier` in **`ADD_REGRESSION`** mode with the concrete defect findings so `verifier` writes a failing (red-light) regression test or new capture state under `game/tests/` and logs `production/qa/<task-id>-r<n>-regression.md`.
     - Send the regression report to fix production code (turning the regression test green without weakening it): under `subagent` (or if already escalated to `dev(pro)`) send to `dev`; under `gemini_app` run `python tools/gemini_app_bridge.py dispatch --task <T-xxx> --round <n+1> --regression-report production/qa/<task-id>-r<n>-regression.md --wait` and run `check-boundaries` upon wakeup. Then loop back to Step 4 (`verifier:VERIFY`) and re-run Step 5.
   - **If `PASS`**:
     - Update task status to `done`, update `production/backlog.md`, and if `project.yaml` `project.stage` is still `planned`, set it to `production` **and** sync the top-level `- **当前阶段**：` header in `production/backlog.md` to `production`.
     - Stage and commit with English Conventional Commits (`type(scope): subject`, one task card per commit).

6. **Report or Auto-Advance.**
   - **`workflow.loop_mode: interactive`**: summarize in Simplified Chinese (task ID, commit hash, summary, QA report & evidence paths, manual playtest checklist) and stop for user direction.
   - **`workflow.loop_mode: autonomous`**: automatically proceed to the next ready task (or invoke `build-milestone` when `workflow.execution_mode: swarm` and `>= 2` disjoint ready tasks exist in the next wave):
     - If `workflow.auto_advance_scope: milestone`: stop once the current milestone's tasks are `done`, and deliver a milestone summary + playtest checklist.
     - If `workflow.auto_advance_scope: full`: continue through subsequent milestones until hitting the `cut` or `release` human approval gate.

## Fast-Track: Ad-Hoc Quick Fixes (No Task Card Required)

When the user asks for a small mid-project adjustment, route it by change radius (skipping task-card paperwork without skipping verification):

- **Tier 0 — Pure numeric / config tuning** (`.json` / `.csv` / `.tres` values only): the primary agent edits directly, runs a quick check, and commits `chore(balance): <subject>` or `fix(tuning): <subject>`.
- **Tier 1 — Small bugfix / UI micro-tweak** (no new feature, `<= 3` files, no architecture or state-machine change):
  - Skip creating `production/tasks/T-xxx-*.md` and editing `production/backlog.md`.
  - The primary agent sends a concise inline fix brief (`SCOPE`, `ALLOWED_FILES`, `EXPECTED_BEHAVIOR`, `CHECK`) directly to `dev` (preserving the primary agent's no-gameplay-code boundary).
  - Verify lightly via `verifier` (`VERIFY` mode, affected `test_runner.gd` / `--filter=` + screenshot/log saved under `production/qa/evidence/fix-<slug>/`), unless the user explicitly inspects a minor visual tweak live and waives screenshot capture.
  - Commit as `fix(<scope>): <subject>`.
- **Tier 2 — New feature, `> 3` files, or core gameplay/architecture change**: do **not** use Fast-Track. Add a normal `T-xxx` task card to `production/backlog.md` (or defer to Post-MVP) and follow the full dual-loop `build-feature` workflow above.
