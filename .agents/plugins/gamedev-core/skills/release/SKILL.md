---
name: release
description: >-
  GodotGameTemplate studio workflow: bump version, export/package Godot builds via
  godot-android-pipeline, godot-minigame-pipeline, or godot-export, generate
  Simplified Chinese player patch notes in production/releases/, and tag the
  release after approval.
---

# Release — Package & Patch Notes

Build a distributable package, verify it, and publish player-facing Chinese release notes.

## Steps

1. **Determine version and pre-checks.**
   - Read `project.yaml`, `production/backlog.md`, and existing git tags (`git tag --sort=-v:refname`).
   - Propose the next semantic version (`vX.Y.Z`) and confirm with the user.
   - Sync version metadata before exporting: `game/project.godot` (`config/version`) and `game/export_presets.cfg` (e.g., Android `version/name` and incremented `version/code`).
   - Ensure working tree is clean (`git status`) and all targeted tasks are `done` with QA evidence.

2. **Build / Export package.**
   - **Android**: load `godot-android-pipeline` to run preflight checks and export the Android APK/AAB.
   - **WeChat / Douyin Mini Games**: load `godot-minigame-pipeline` to export via `scripts/export_minigame.py` and verify main package `<= 4 MB`.
   - **Windows / Web / macOS / iOS**: load `godot-export` to export the requested target preset.
   - Record the build output path and smoke-launch verification result.

3. **Generate Simplified Chinese release notes.**
   - Inspect commits since the previous tag via `git log <last-tag>..HEAD --oneline` (or `git log --oneline` if no tag exists).
   - Summarize `feat` / `fix` / `perf` commits into player-facing **Simplified Chinese** patch notes using [release-notes.template.md](./resources/release-notes.template.md) and write to `production/releases/vX.Y.Z.md`.

4. **Stage update & Git Tag (approval required).**
   - Update `project.yaml` `project.stage: release` and commit `chore(release): prepare vX.Y.Z`.
   - Ask explicit user confirmation before creating git tag `vX.Y.Z` (never push to remote unless explicitly requested).

5. **Store publishing (optional, explicit request only).**
   - Only if the user explicitly asks to publish to itch.io or Steam, load `itch-publish` or `steam-publish` from `gamedev-knowledge`.

## Verification
- Confirm build artifact exists, `production/releases/vX.Y.Z.md` is written in Chinese, and git status is clean.
