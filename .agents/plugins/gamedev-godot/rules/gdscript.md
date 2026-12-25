---
trigger: glob
globs: "**/*.gd"
---

# GDScript Standards (Godot 4.x)

- **Static typing everywhere**: annotate member variables, parameters, and return types (`var hp: int = 100`, `func take_damage(amount: int) -> void:`). Use `:=` only when the right-hand side has a clear static type (avoid `:=` on Variants; use `absf`/`clampf`/`lerpf`/`maxi` so types stay explicit).
- **Fast static check**: run `godot --headless --check-only --script <file>.gd` on standalone scripts (scripts that reference `[autoload]` globals directly, such as `Platform`, must be verified via `--import` + `test_runner.gd` instead); remember runtime `SCRIPT ERROR` leaves exit code `0`, so always scan test logs.
- **Signals over polling**: communicate state changes upward/outward via typed signals; never couple gameplay nodes directly to HUD node paths.
- **Data-driven tuning**: keep speed, damage, cooldowns, and economy curves in custom `Resource` (`.tres`) or JSON data files, never hard-coded magic numbers in gameplay logic.
- **Frame-rate independence**: multiply continuous motion/timers by `delta` in `_process` / `_physics_process`; use exponential damping (`speed *= exp(-rate * delta)`) instead of per-tick `speed *= (1 - drag)`.
- **Naming & language**: `snake_case.gd` filenames, `PascalCase` `class_name`, English identifiers and code comments.
- **Input abstraction**: read input ONLY through named `InputMap` actions (never hard-coded keycodes or raw screen coordinates in gameplay code); support input schemes matching `platforms.primary` and `platforms.planned` (touch, keyboard/mouse, and/or gamepad).
- **Platform boundary**: call `Platform` autoload (`src/platform/platform.gd`) for saves (`user://`), safe area, haptics, lifecycle (`back_requested`/`app_paused`/`app_resumed`), sharing, ads, and IAP—never scatter `OS.has_feature` across gameplay scripts.
- **Silent-failure traps** (parse & run cleanly yet break output):
  - Procedural meshes (`SurfaceTool`/`ArrayMesh`) must call `generate_normals()` to receive shadows; fix triangle winding instead of disabling culling (`CULL_DISABLED`).
  - Imported 3D GLB collisions must use primitive shapes (`Box`/`Sphere`/`Capsule`) fitted to the `MeshInstance3D` AABB — never `create_trimesh_shape()`/`create_convex_shape()` on imported meshes (mobile `<1 FPS`).
  - `MultiMeshInstance3D` referencing a GLB or `material_override` on GLB-internal nodes silently drops on pack/save.
  - Raycasts do not reliably hit `ConcavePolygonShape3D` (trimesh); use shape queries or analytical height sampling.
  - Never place `.gdignore` inside `assets/` (reserve it for scratch/screenshot folders).
- **Tests**: write headless tests following `godot-gdscript-headless-testing` (`SceneTree` runner ending with `quit(1 if failed > 0 else 0)`).
