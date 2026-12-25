---
name: godot-setup
description: >-
  Scaffolds a multi-platform Godot 4.x GDScript project under game/ from
  project.yaml with Platform autoload adaptation slots, safe-area & mini-game
  capsule layout helpers, starter audio buses, customizable InputMap,
  auto-discovering headless test runner, multi-state screenshot capture runner,
  and export_presets.cfg. Use during start when initializing game/.
---

# Godot Setup — Multi-Platform Project Scaffold

Initialize `game/` as a clean, runnable Godot 4.x GDScript project driven by `project.yaml` (`engine.version`, `engine.godot.renderer`, `display.*`, and `platforms.*`).

## Steps

1. **Read `project.yaml`.**
   - Confirm `project.name`, `project.studio_id`, `engine.version` (`"auto"` or explicit `"4.x"`), `engine.godot.dimension` (`2d` or `3d`), `engine.godot.renderer` (`compatibility`, `mobile`, or `forward_plus`), `display.orientation` (`portrait` or `landscape`), and `platforms.primary`.

2. **Run the scaffold script.**
   - From the repository root, run:
     ```bash
     python .agents/plugins/gamedev-godot/skills/godot-setup/scripts/scaffold.py
     ```
     (`scaffold.py` reads `display.orientation`, `display.width`/`height`, `platforms.primary`, `engine.godot.renderer`, and auto-detects `engine.version` from `godot --version` when set to `"auto"`. Optional CLI flags `--orientation`, `--width`, `--height`, `--renderer`, `--primary-platform`, `--target`, and `--force` override YAML values.)
   - `scaffold.py` refuses to overwrite if `game/project.godot` already exists.

3. **Review generated structure under `game/`.**
   - `project.godot`: `config_version=5`, `config/version="0.1.0"`, `canvas_items` + `expand` stretch, `default_bus_layout.tres` mounted under `[audio]`, `emulate_touch_from_mouse` configured from `platforms.primary`, `Platform` autoload, starter `InputMap` actions (`move_left`, `move_right`, `move_up`, `move_down`, `primary_action`, `pause` — customize freely for your genre), and the configured renderer (`gl_compatibility`, `mobile`, or `forward_plus`).
   - `default_bus_layout.tres`: starter 3-bus audio layout (`Master`, `Music`, `SFX`).
   - `src/platform/safe_area_resolver.gd` (`class_name SafeAreaResolver`): pure static helper converting OS display safe areas and mini-game host metrics (`statusBarHeight`, `safeArea`, capsule `menuButtonRect`, `pixelRatio`) into UI canvas insets and `CapsuleMode.INLINE` / `BELOW` avoidance metrics.
   - `src/platform/minigame_platform_adapter.gd` (`class_name MiniGamePlatformAdapter`): zero-coupling runtime adapter that discovers `/root/MiniGameSDK` dynamically so non-mini-game builds never depend on `addons/godot_mini_game/`.
   - `src/platform/platform.gd`: `Platform` autoload preserving `back_requested`/`app_paused`/`app_resumed` lifecycle signals, `save_data`, `load_data`, `get_safe_area`, `vibrate`, `share_text`, `show_ad` (stub), and `purchase` (stub), plus `is_mini_game()`, `register_safe_area_provider()`, `clear_safe_area_providers()`, `get_ui_safe_layout()`, `apply_safe_area_layout()`, `get_ui_safe_insets()`, and `apply_safe_area_margins()`. Keep `godot-setup` lightweight — do **not** pre-install `addons/godot_mini_game/`; wire it on demand via `godot-minigame-pipeline` when targeting mini-games.
   - `scenes/main.tscn` + `src/core/main.gd`: minimal runnable root scene wired to `Platform.apply_safe_area_layout(safe_margin)` with `call_deferred("_apply_safe_area")`. When `engine.godot.dimension: 3d` (or `--dimension 3d`), overlays `resources/template_3d/` (`Node3D` + `WorldEnvironment` with sky/AgX tonemap + shadow-casting `DirectionalLight3D` + current `Camera3D` + `HUD/SafeArea`) and enables `3d/physics_engine="Jolt Physics"` in `project.godot`.
   - `tests/test_runner.gd`: auto-discovering headless test runner (`res://tests/**/test_*.gd`, supporting `run(runner)` or `test_*()` methods and optional `--filter=<substring>`) plus core smoke tests for persistence, lifecycle signals, safe-area/capsule resolution, audio buses, and `main.tscn`.
   - `tests/capture/capture_runner.gd`: windowed screenshot capture runner supporting `action`, `tap`/`click` (normalized or pixel coordinates with auto-release), and mid-run multi-state `capture` entries in `inputs.json`.
   - `export_presets.cfg`: presets for `Android` (`arm64-v8a`, `{{PACKAGE}}`), `Windows Desktop`, `macOS`, `iOS`, and `Web` (`variant/thread_support=false`, `exclude_filter="tests/*"`). (Open *Project > Export* once in Godot Editor if your Godot 4.x version refreshes preset keys.)

## Verification
- Run `godot --headless --path game --import` followed by `godot --headless --path game --script res://tests/test_runner.gd` and confirm exit code `0`.
- Run `godot --path game -s res://tests/capture/capture_runner.gd -- --scene=res://scenes/main.tscn --frames=15 --out=<ABS_REPO_ROOT>/production/qa/evidence/setup` (passing the absolute repo path, because `--path game` resolves relative paths under `game/`) and inspect the captured PNG.
