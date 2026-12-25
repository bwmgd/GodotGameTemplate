---
name: godot-minigame-pipeline
description: >-
  Export, package-budget audit, and verify Godot 4.x GDScript games for WeChat
  and Douyin Mini Games using AnranS/godot_for_minigame, decoupled
  SafeAreaResolver/Platform capsule alignment, and DevTools CLIs. Use when
  platforms.planned or primary includes wechat or douyin, or when setting up,
  exporting, or verifying mini-game builds.
---

# Godot Mini-Game Pipeline (WeChat & Douyin)

End-to-end on-demand workflow for exporting and verifying Godot 4.x GDScript projects on WeChat and Douyin Mini Games via `AnranS/godot_for_minigame` (MIT). Keep `godot-setup` lightweight — do **not** vendor the plugin or engine templates into this repository.

## 1. Prerequisites & Hard Constraints

- **Godot edition**: Standard edition only (never `_mono_` / C#). GDScript only, **no GDExtension**.
- **Renderer & threading**: `gl_compatibility` (`compatibility`) renderer and single-threaded Web export (`variant/thread_support=false`).
- **Exact engine match**: `AnranS/godot_for_minigame` templates must match the exact version string and commit hash reported by `godot --version`. Run `android_preflight.py --target minigame` (or `--target auto`) to verify the local toolchain before exporting.
- **Main-package budget**: WeChat main package must stay `<= 4 MB` (engine runtime is split into the `engine/` subpackage automatically).
- **Cache path**: Store downloaded plugin and template ZIPs (plus `.sha256` files) under `$GAMEDEV_CACHE_DIR/godot_mini_game/` instead of system `%TEMP%`.
- **Windows `PATH` isolation**: Never add the WeChat DevTools install directory directly to `PATH` because its bundled `node.exe` shadows system Node.js. Call DevTools via dedicated wrapper scripts or env vars (`WECHAT_DEVTOOLS_CLI`, `DOUYIN_IDE_CLI`).

## 2. On-Demand Plugin & Template Setup

1. Download the `AnranS/godot_for_minigame` release ZIP into `$GAMEDEV_CACHE_DIR/godot_mini_game/` and verify its SHA-256 checksum.
2. Extract `addons/godot_mini_game/` into `game/addons/godot_mini_game/`, enable the plugin and `MiniGameSDK` autoload in `game/project.godot`.
3. Import the matching engine template ZIP via the plugin's Export Dock in Godot Editor, or headlessly via `exporter.import_template_zip(zip_path)`.
4. Trim `export_presets.cfg` `[preset.2]` (`Web`) `exclude_filter` to drop tests and editor-only plugin scripts while keeping `MiniGameSDK.gd`:
   ```ini
   exclude_filter="tests/*,addons/godot_mini_game/exporter.gd,addons/godot_mini_game/export_dock.*,addons/godot_mini_game/plugin.gd,addons/godot_mini_game/core/*"
   ```
   (Verify `MiniGameSDK.gd` remains included in the exported PCK.)

## 3. Export & Package-Budget Audit (`scripts/export_minigame.py`)

Always use the helper script so headless export invokes the real Godot console binary directly (e.g., `Godot_*_console.exe` on Windows, never a `.cmd` wrapper, because `OS.get_executable_path()` spawns `--export-pack` internally) and cleans stale output directories safely before export:

```bash
# Export + audit Douyin Mini Game
python .agents/plugins/gamedev-godot/skills/godot-minigame-pipeline/scripts/export_minigame.py \
  --platform douyin --appid <DOUYIN_APPID> --orientation portrait --out build/douyin

# Export + audit WeChat Mini Game
python .agents/plugins/gamedev-godot/skills/godot-minigame-pipeline/scripts/export_minigame.py \
  --platform wechat --appid <WECHAT_APPID> --orientation portrait --out build/wechat

# Audit an existing export directory without invoking Godot
python .agents/plugins/gamedev-godot/skills/godot-minigame-pipeline/scripts/export_minigame.py \
  --audit-dir build/wechat --json
```

Notes:
- By default, `export_minigame.py` removes `--out` only if it is empty or contains a mini-game marker file (`game.json`, `project.config.json`, `.godot-mini-game-manifest.json`), and refuses repo/game/drive roots. Pass `--no-clean` to preserve the directory or `--force-clean` to override the marker check.
- Exits non-zero if `EXPORT_ERR != 0`, `SCRIPT ERROR` occurs, or main package exceeds `--max-main-mb` (default `4.0`).

## 4. Core Mini-Game Pitfalls (Version-Agnostic Checklist)

1. **Native Capsule Avoidance**: The host capsule button cannot be moved or intercepted as a custom game menu. Use `Platform.apply_safe_area_layout(safe_margin)` (`CapsuleMode.INLINE` by default) so the top safe margin aligns with `menuButton.top`, and forward `top_right_cutout` + `top_bar_height` to top-bar UI controls to shift utility/pause icons left or reserve right-side clearance (`CapsuleMode.BELOW` is available as an opt-in fallback).
2. **Zero System Fallback Fonts**: Mini-game runtimes expose NO OS fallback fonts. Glyphs missing from project fonts render as hex tofu boxes even when desktop OSes silently substitute them. Stick to font-covered glyphs, use vector/icon textures for symbols, and for CJK configure `gui/theme/custom_font` with a subsetted font to stay within the 4 MB main package budget.
3. **Full-Bleed Backdrop & Background Over Tall Screens**: Fullscreen dim overlays inside `HUD/SafeArea` must use bleed offsets or sit outside `SafeArea`, otherwise tall safe insets expose an un-dimmed strip. Under `stretch/aspect="expand"`, background elements must bleed beyond design dimensions so non-standard aspect ratios never show cut-off edges.
4. **`OutputGuard` Re-Export Conflict**: Opening an exported folder in DevTools reformats `project.config.json`, causing `godot_for_minigame`'s `OutputGuard` hash check to fail on repeat exports to the same directory. Always export via `export_minigame.py` (clean dir) or export into a fresh folder.
5. **Real/Test AppIDs Required**: Placeholder IDs fail simulator/preview validation. Ask the user for real test AppIDs and never commit private credentials or keys.

## 5. Verification Workflows & Known Platform Limits

### Douyin Mini Game (`douyinide.cmd`, automated)
1. Check login status (`douyinide`) and launch the IDE (on Windows launch the GUI executable detached via `Start-Process` so inherited stdout does not block the shell).
2. Open the exported folder, start the microgame simulator, and capture console logs — assert zero runtime/shader errors.
3. Convert screenshot/game coordinates to tap the start/HUD flows, save runtime screenshots into `production/qa/evidence/<task-id>/`, and inspect them via `read_file` to verify inline capsule alignment, glyph rendering, and full-bleed backgrounds.
4. Generate a preview QR code (`create-preview-qrcode`) for real-device testing when needed.

### WeChat Mini Game (`cli.bat`, semi-automated)
1. Prerequisite: user signs into WeChat DevTools and enables **Service Port** (`Settings -> Security Settings`).
2. Run CLI checks using `%WECHAT_DEVTOOLS_CLI%`:
   ```bash
   cli.bat islogin
   cli.bat open --project <ABS_EXPORT_DIR>
   cli.bat preview --project <ABS_EXPORT_DIR> --qr-format image --qr-output <ABS_QR_PNG> --info-output <ABS_INFO_JSON>
   ```
3. Verify compilation succeeds, check `<ABS_INFO_JSON>` / `export_minigame.py --audit-dir` confirms main package `<= 4 MB`, and record the preview QR path in QA evidence.
4. **Known platform limit**: `miniprogram-automator` times out (`timeout waiting for automator response`) on `App.enableLog` and `App.captureScreenshot` for `compileType: "game"`. Runtime visual verification on WeChat therefore requires manual inspection in the WeChat DevTools simulator or scanning the generated preview QR code on a physical device.
