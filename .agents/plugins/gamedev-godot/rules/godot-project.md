---
trigger: glob
globs: "**/*.tscn, **/*.tres, **/project.godot, **/export_presets.cfg"
---

# Godot Scene & Project File Rules

- **Safe hand-editing**: preserve existing `uid://`, `ext_resource`, and `sub_resource` IDs in `.tscn` / `.tres` files. Never renumber existing IDs; prefer editor/script modifications for complex node hierarchies.
- **Single-owner shared configs**: `project.godot`, `export_presets.cfg`, and shared `.tscn` root scenes must NEVER be edited by parallel `/swarm` workers. Only a serial `dev` integration task updates shared `.tscn` scene hookups, autoloads, input maps, or export presets (the primary agent may only adjust numeric tuning values in `.json`/`.csv`/`.tres` data files per `core.md`).
- **Renderer policy**:
  - 2D projects default to `gl_compatibility` (`compatibility`) for widest Android device compatibility and direct Web export.
  - 3D projects default to `mobile` (note: exporting to Web later requires switching/downgrading to `gl_compatibility`).
- **Secrets guard**: never commit `.godot/export_credentials.cfg` or `.keystore` files.
- **Build-time `.tscn` scene builders (optional for complex 3D / deep UI)**: for complex 3D levels or deep node trees, prefer an `extends SceneTree` builder script (`godot --headless --script scenes/build_x.gd`) generating leaf scenes first (`load()` instead of `preload()`), obeying 4 silent-failure serialization rules:
  1. Set `child.owner = root` recursively, **skipping subtrees with non-empty `scene_file_path`** (recursing into an instantiated `.glb`/`.tscn` inlines all mesh data as text -> 100 MB+ `.tscn`).
  2. Validate `PackedScene.pack(root)` by calling `instantiate()` and comparing node counts before `ResourceSaver.save()`.
  3. Call `set_script()` **before** assigning `@export` properties (properties assigned beforehand are silently dropped).
  4. Builder nodes are outside the tree: never call `look_at()` or set `global_position`; use local transforms or `Transform3D.looking_at()`.
- **macOS CLI caveat**: wrap headless `godot` runs under `timeout` in macOS CI/shells because fatal errors can block indefinitely on an `NSAlert` modal.
- **Mini-game export constraints (`wechat` / `douyin`)**: keep `gl_compatibility`, `variant/thread_support=false`, and GDScript-only code (no `_mono_` / GDExtension); avoid Unicode glyphs not covered by project fonts (no OS fallback fonts); keep fullscreen scrims and backgrounds full-bleed across `SafeArea`; and route top-bar capsule avoidance through `Platform.apply_safe_area_layout(...)`.
