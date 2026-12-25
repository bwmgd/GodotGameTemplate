# Godot 4.x Forward+, Global Illumination, Shadows & 3D Production Reference

Version-agnostic reference for configuring 3D rendering, global illumination (GI), shadows, post-processing, and 3D production workflows in Godot 4.x. Put this file under locally owned `godot-stylized-look/references/` so upstream skill syncs never overwrite it.

---

## 1. Renderer Capability & Cost Matrix

| Feature | `gl_compatibility` (Web / Mini-Game / Low-End) | `mobile` (Android / iOS 3D) | `forward_plus` (Desktop PC 3D) |
|---|---|---|---|
| `LightmapGI` display | Yes | Yes | Yes |
| `LightmapGI` baking | Requires Vulkan/RD editor GPU | Yes | Yes |
| `VoxelGI` | No | No | Yes |
| `SDFGI` | No | No | Yes |
| `SSIL` / `SSR` / `VolumetricFog` | No | No | Yes |
| `SSAO` | Yes | No | Yes |
| `Decal` | No | Yes | Yes |
| `AreaLight3D` shadows | No (no shadows) | Yes | Yes (high per-object cost) |
| GPU Resident Drawer | No | No | Yes (compute-capable APIs) |
| Soft shadow filter quality | Basic PCF | Medium / hardware | Full PCF / PCSS penumbra |

Always inspect `rendering/renderer/rendering_method` in `game/project.godot` before building the look. Never author a Mobile or Web game assuming Forward+-only features.

---

## 2. Global Illumination (GI) Selection & Troubleshooting

| Method | Best For | Renderer | Key Properties & Setup | Common Pitfalls & Fixes |
|---|---|---|---|---|
| **`LightmapGI`** | Static shipping levels (best perf/quality ratio) | All 3 (display) | Static meshes need `gi_mode = GI_MODE_STATIC` and UV2 (`Meshes > Light Baking = Static Lightmaps` on import). Tune texel scale / `lightmap_size_hint` and `generate_probes_subdiv` so dynamic characters receive indirect light. | **Dark seams / black islands**: overlapping or missing UV2, or insufficient texel margin. **Light leaks**: thin single-sided walls — add solid thickness or shadow-casting blocker boxes. |
| **`VoxelGI`** | Medium indoor arenas with dynamic lights/emissives | `forward_plus` | Wrap scene in `VoxelGI`, assign `VoxelGIData`, and bake. Use `subdiv` (`64` / `128` / `256`) balancing VRAM and bounce crispness. | **Muddy bounce / VRAM spike**: oversized volume stretches voxel cells; split into tighter overlapping volumes or drop `subdiv`. Keep moving actors out of `GI_MODE_STATIC`. |
| **`SDFGI`** | Large open worlds with zero bake step | `forward_plus` | Enable `Environment.sdfgi_enabled`. Tune `sdfgi_cascades`, `sdfgi_min_cell_size`, `sdfgi_max_distance`, and `sdfgi_y_scale`. Enable `sdfgi_use_occlusion = true` for interiors. | **Interior light bleeding**: walls thinner than `~1` minimum cascade cell leak sky light; thicken exterior walls or switch tight interiors to `VoxelGI`/`LightmapGI`. **Camera teleport pop**: fade or allow warmup frames after abrupt jumps. |
| **`ReflectionProbe` + Sky Ambient** | Universal baseline & specular grounding | All 3 | Place `ReflectionProbe` matching room bounds. Set `box_projection = true` for accurate parallax and `interior = true` so outdoor sky light never leaks into indoor rooms. | **Floating/plastic look**: `ambient_light_source` set to flat color instead of `AMBIENT_SOURCE_SKY` or missing `ReflectionProbe` on metallic/rough surfaces. |

---

## 3. Shadows: CSM, Acne / Peter-Panning, Atlas & Soft Shadows

### 3.1 `DirectionalLight3D` Cascaded Shadow Maps (CSM)
- Choose `directional_shadow_mode`:
  - `SHADOW_ORTHOGONAL`: cheapest, best for isometric / fixed-distance top-down views.
  - `SHADOW_PARALLEL_2_SPLITS`: solid balance for mobile 3D or compact arenas.
  - `SHADOW_PARALLEL_4_SPLITS`: best for open 3D desktop (`forward_plus`).
- Keep `directional_shadow_max_distance` tight to the playable frustum — doubling max distance quadruples texel area lost near the camera.
- Tune `directional_shadow_split_1`, `directional_shadow_split_2`, and `directional_shadow_split_3` to pack detail into the foreground, and enable `directional_shadow_blend_splits = true` to hide cascade seams.
- Set `directional_shadow_fade_start` (e.g., `0.8`–`0.9`) so shadows dissolve cleanly at the far boundary.

### 3.2 Shadow Acne vs Peter-Panning Tuning Table

| Symptom | Root Cause | Exact Property Fix |
|---|---|---|
| Striped / grainy moiré bands across lit walls and floors | **Shadow acne** (depth self-intersection) | Slightly raise `shadow_normal_bias` first (e.g. `1.0` -> `1.5`–`2.5`), then nudge `shadow_bias` minimally (`0.05`–`0.1`). |
| Shadows detached / floating below feet or walls | **Peter-panning** (bias too high) | Lower `shadow_bias` toward `0.02`–`0.05`; rely on `shadow_normal_bias` instead of large depth bias. |
| Light leaking through thin walls/ceilings | Single-sided mesh backfaces excluded from shadow pass | Set `cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED` on thin shells, or give architecture real thickness. |
| Jagged / crawling shadow edges on motion | Low shadow resolution or wide `max_distance` | Tighten `directional_shadow_max_distance`, raise shadow atlas size in Project Settings, and avoid oversized `shadow_blur`. |
| Thin foliage / cloth glows or turns pitch black | Subsurface / alpha-scissor depth mismatch | Tune `shadow_transmittance_bias` and use `TRANSPARENCY_ALPHA_SCISSOR` on cutout foliage cards. |

### 3.3 Positional Shadow Atlas (`OmniLight3D` / `SpotLight3D`)
- Configure Project Settings under `rendering/lights_and_shadows/`:
  - `positional_shadow/atlas_size` (e.g., `2048` mobile, `4096` desktop) and `quadrant_0..3_subdiv` to control how many local shadow-casting lights share each atlas quadrant without thrashing resolution.
- Cap simultaneous shadow-casting local lights in view; prefer unshadowed fill lights or baked `LightmapGI` for static fixtures.
- Enable `distance_fade_enabled` and `distance_fade_shadow` on non-critical local lights so distant shadows fade smoothly rather than popping off.

### 3.4 Soft Shadow Filter & Contact-Hardening Penumbra (PCSS)
- Set Project Settings `directional_shadow/soft_shadow_filter_quality` and `positional_shadow/soft_shadow_filter_quality` (`Hard`, `Soft Very Low`, `Soft Low`, `Soft Medium`, `Soft High`, `Soft Ultra`) per platform tier.
- Pair `light_angular_distance` (on `DirectionalLight3D`) or `light_size` (on `OmniLight3D` / `SpotLight3D`) with a soft filter quality to get physically grounded contact-hardening shadows (crisp near contact, softer far away). Higher blur/size increases GPU cost quickly on mobile.

---

## 4. Forward+ Post-Processing & Tuning Order

1. **Lock tonemapper first**: pick `Environment.tonemap_mode` (`TONE_MAPPER_AGX`, `TONE_MAPPER_ACES`, or `TONE_MAPPER_FILMIC`) **before** tuning `light_energy`, `ambient_light_energy`, or `glow_intensity`.
2. **Keep screen-space passes budgeted**: toggle Project Settings half-size options (`ssao_half_size`, `ssil_half_size`, `ssr_half_size`) when GPU-bound on high-resolution monitors.
3. **Clamp volumetric fog**: keep `volumetric_fog_length` tight to the visible horizon and enable temporal reprojection to suppress banding/shimmer without inflating draw cost.
4. **Use `CameraAttributes`**: attach `CameraAttributesPractical` / `CameraAttributesPhysical` to `Camera3D.attributes` or `WorldEnvironment.camera_attributes` (never to the `Environment` resource itself).

---

## 5. 3D Production Checklist (Beyond Basic Scene Setup)

- **Physics engine (`Jolt Physics`)**: set `[physics]` `3d/physics_engine="Jolt Physics"` in `project.godot` for 3D projects (automatically written by `scaffold.py` when `engine.godot.dimension: 3d`).
- **DCC / Blender glTF import suffixes**: name collision helper meshes with `-col` (static trimesh + visible), `-colonly` (invisible static collision), `-convcol` / `-convcolonly` (convex hull), or `-noimp` (skip import) so collision proxies are authored cleanly without calling expensive runtime `create_trimesh_shape()` on detailed render meshes.
- **LOD & Occlusion Culling**: enable mesh auto-LOD (`meshes/generate_lods`) on imported 3D assets, apply `GeometryInstance3D.visibility_range_begin`/`end` for HLOD fading on props, and place baked `OccluderInstance3D` meshes in dense indoor/urban scenes.
- **3D Navigation**: bake `NavigationMesh` inside `NavigationRegion3D`; drive `NavigationAgent3D` movement from `get_next_path_position()` and apply velocity inside the `velocity_computed` signal handler whenever `avoidance_enabled = true`.
- **3D Character Controller Basics**: orient movement relative to the camera's flattened `-Z` forward basis (`transform.basis.z` projected onto XZ plane), set `floor_snap_length` so descending slopes/stairs stays grounded, and keep **uniform scale** on physics bodies (scale mesh resources instead).
- **Headless Scene Sanity Check**: run `godot-3d-essentials/assets/check_3d_scene.gd` via `godot-verify` to catch missing current `Camera3D`, unlit black scenes, missing `Sky`, or culled meshes before visual screenshot review.
