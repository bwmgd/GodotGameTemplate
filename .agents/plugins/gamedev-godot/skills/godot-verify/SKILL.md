---
name: godot-verify
description: >-
  Runtime verification for Godot 4.x projects: headless import & auto-discovered
  unit tests, single-launch multi-state windowed screenshot capture via
  capture_runner.gd, and Android/mini-game evidence collection into
  production/qa/evidence/. Use when verifying any Godot task card.
---

# Godot Verify — Runtime & Visual Evidence

Never mark a Godot task done from syntax checks alone. Always run tests and capture visual evidence into `production/qa/evidence/<task-id>/`.

## Steps

1. **Prepare evidence directory.**
   - Create `production/qa/evidence/<task-id>/`.

2. **Run headless import, static check & unit tests.**
   - On a fresh checkout (or after adding new `class_name` scripts/assets), run:
     ```bash
     godot --headless --path game --import
     ```
   - Optional fast static syntax/type check on standalone modified scripts (note: `--check-only --script` does not load `[autoload]` singletons such as `Platform`, so verify scripts referencing autoloads via `--import` + `test_runner.gd`):
     ```bash
     godot --headless --path game --check-only --script res://path/to/standalone.gd
     ```
   - Run the auto-discovering SceneTree test runner (`res://tests/**/test_*.gd`, optional `-- --filter=<substring>`) and capture logs:
     ```bash
     godot --headless --path game --script res://tests/test_runner.gd > production/qa/evidence/<task-id>/test.log 2>&1
     ```
   - Confirm exit code is `0` AND scan `test.log` for `SCRIPT ERROR` or `^ERROR:` (Godot does not exit non-zero on runtime errors unless the runner calls `quit(1)`).

2a. **3D scene headless sanity check (for 3D projects).**
   - Catch missing current `Camera3D`, unlit black scenes, missing `Sky` resources, or culled meshes before visual capture:
     ```bash
     godot --headless --path game --script <ABS_REPO_ROOT>/.agents/plugins/gamedev-godot/skills/godot-3d-essentials/assets/check_3d_scene.gd -- res://scenes/main.tscn
     ```
   - Confirm exit code `0` (`3D scene problems: 0`). For Forward+ GI, CSM, and shadow acne/peter-panning checks during visual review, see `godot-stylized-look/references/lighting-gi-and-shadows.md`.

3. **Capture windowed visual screenshot.**
   - **Never pass `--headless` for screenshots** (headless mode has no renderer).
   - Run `capture_runner.gd` with an absolute output path:
     ```bash
     godot --path game -s res://tests/capture/capture_runner.gd -- --scene=res://scenes/main.tscn --frames=120 --out=<ABS_REPO_ROOT>/production/qa/evidence/<task-id>
     ```
   - Optionally pass a **`.json` file path** (`--inputs=<path_to_inputs.json>`, e.g., an absolute path or `res://tests/capture/inputs.json`) to replay button presses/actions before capture. **Never** pass inline JSON strings on the command line (Windows PowerShell + `godot.cmd` strips/corrupts quotes inside inline JSON).
   - Inspect the saved `screenshot.png` directly using `read_file` to verify layout, readability, safe-area margins, and absence of visual glitches.

3a. **UI multi-state capture & anchor check (for UI/HUD/overlay tasks).**
   - Capture multiple UI states in a single launch by putting `tap`/`click` (normalized `[0..1]` or pixel coordinates) and `capture` (`"title.png"`, `"hud.png"`, `"pause.png"`, `"gameover.png"`) entries inside a `.json` `--inputs=` file — or capture each state into its own subdirectory under `production/qa/evidence/<task-id>/`.
   - Inspect every captured PNG via `read_file` side-by-side with `design/art-refs/ui/.../anchor.png` (when present) and audit against `game-ux-ui-design` (`references/game-ui-tells.md`: licensed custom font rendered, frameless/anchor hierarchy intact, idle widgets hidden, no clipping or missing focus).

3b. **Deterministic dynamic video capture (`--write-movie`, optional for animation/physics/VFX/audio tasks).**
   - **Never pass `--headless` with `--write-movie`** (MovieWriter requires a renderer). Ensure `<ABS_OUT>` directory exists first.
   - Run with fixed FPS (`--fixed-fps 30`) so motion and audio (`frame.wav`) record deterministically:
     ```bash
     godot --path game --write-movie <ABS_REPO_ROOT>/production/qa/evidence/<task-id>/frame.png --fixed-fps 30 -s res://tests/capture/capture_runner.gd -- --scene=res://scenes/main.tscn --frames=90 --out=<ABS_REPO_ROOT>/production/qa/evidence/<task-id>
     ```
   - Encode emitted frames (`frame%08d.png`, plus optional `frame.wav` if present) into MP4 via `ffmpeg` (use numeric `%08d`, never `-pattern_type glob`, for Windows compatibility):
     ```bash
     ffmpeg -y -framerate 30 -i "<ABS_OUT>/frame%08d.png" -c:v libx264 -pix_fmt yuv420p -movflags +faststart "<ABS_OUT>/preview.mp4"
     ```

4. **Android device verification (when device is connected or task targets Android).**
   - Check `adb devices`. If a device/emulator is attached:
     ```bash
     adb install -r build/android/<slug>-debug.apk
     adb logcat -c
     adb shell monkey -p <package_id> -c android.intent.category.LAUNCHER 1
     adb shell screencap -p /sdcard/cap.png
     adb pull /sdcard/cap.png production/qa/evidence/<task-id>/android.png
     adb shell rm -f /sdcard/cap.png
     adb logcat -d -s godot AndroidRuntime:E > production/qa/evidence/<task-id>/logcat.txt
     ```
   - **PowerShell warning**: NEVER run `adb exec-out screencap -p > android.png` in PowerShell, as stdout redirection corrupts binary PNG bytes. Always use `adb shell screencap -p` + `adb pull`.
   - For interactive device mirroring or UI hierarchy inspection, see the `android-cli` and `android-device-hub` skills.

5. **Mini-game verification (optional, when `wechat` or `douyin` is in `platforms.planned` or targeted by the task).**
   - Follow the `godot-minigame-pipeline` skill: run `scripts/export_minigame.py` (verifying main package `<= 4 MB`), then collect Douyin simulator screenshots/console logs or WeChat `cli.bat open` / `preview` QR evidence into `production/qa/evidence/<task-id>/`. Note that WeChat `miniprogram-automator` does not support runtime `App.enableLog` / `App.captureScreenshot` for `compileType: "game"`.
