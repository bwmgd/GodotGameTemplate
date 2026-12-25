---
name: godot-android-pipeline
description: >-
  Multi-platform export preflight checks (auto-detected from project.yaml) plus
  CLI Android APK/AAB export, adb installation, launch, and logcat inspection
  for Godot 4.x projects. Use when verifying export readiness or
  building/deploying an Android APK.
---

# Godot Android Pipeline

Run preflight checks, export debug/release APKs from the CLI, and deploy to a connected Android device via `adb`.

## Steps

1. **Run export preflight.**
   ```bash
   python .agents/plugins/gamedev-godot/skills/godot-android-pipeline/scripts/android_preflight.py
   ```
   - Defaults to `--target auto` (reads `platforms.primary` + `platforms.planned` from `project.yaml`). Explicit values: `--target android|windows|web|minigame|all`.
   - Checks `GODOT_CONSOLE_BIN` / `GODOT_BIN` / `godot`, export templates matching `godot --version` (standard non-`_mono_` edition required for `web` and `minigame`), Android SDK / JDK 17 / debug keystore / editor settings (for `android`), and mini-game template store / DevTools CLI / Windows `PATH` hygiene (for `minigame`).
   - Do **not** auto-edit Godot editor settings; report missing items and ask the user if anything needs fixing.

2. **Prepare output directory and export APK.**
   - Ensure `build/android/` exists (`mkdir -p build/android`).
   - Run CLI export (set `GODOT_BIN` or use `godot`):
     ```bash
     godot --headless --path game --export-debug "Android" ../build/android/<slug>-debug.apk
     ```

3. **Release build & signing (Release APK / AAB, when publishing).**
   - Generate or configure the release keystore in Godot *Project > Export > Android* (or store credentials in `game/.godot/export_credentials.cfg`, which **must stay gitignored** — never commit keystore passwords or `.keystore` files).
   - For Google Play `.aab`, set `gradle_build/use_gradle_build=true` and `gradle_build/export_format=1` (`export_aab`), ensure Android SDK build-tools/Gradle dependencies are available, and run:
     ```bash
     godot --headless --path game --export-release "Android" ../build/android/<slug>-release.aab
     ```

4. **Install, launch, and inspect logs on device.**
   ```bash
   adb install -r build/android/<slug>-debug.apk
   adb logcat -c
   adb shell monkey -p <package_id> -c android.intent.category.LAUNCHER 1
   adb logcat -d -s godot AndroidRuntime:E
   ```

## Verification
- Confirm the export command exits `0`, the `.apk` / `.aab` file is non-empty, `adb install -r` prints `Success`, and `adb logcat -d -s godot AndroidRuntime:E` shows no fatal startup errors.
