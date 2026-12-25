---
name: godot-stylized-look
description: >-
  Universal rendering clarity / anti-blur checklist, Forward+ GI/shadow tuning
  reference (LightmapGI, VoxelGI, SDFGI, CSM, shadow atlas, 3D production), and
  optional stylized shading recipes for Godot 4.x games.
---

# Godot Rendering Clarity & Optional Stylized Look

Use the **Anti-Blur & Clarity Checklist** below for any Godot 4.x art direction (`stylized`, `pixel`, `minimal-vector`, `hand-drawn`, or `realistic-pbr`). Apply the **Stylized Recipes** section when the project chooses a stylized direction.

## Stylized Recipes (Mobile-Friendly)

- **Shading**: prefer cel/toon ramp `spatial` or `canvas_item` shaders with crisp 2–3 tone shadow bands instead of noisy high-frequency normal maps.
- **Outlines**: use lightweight inverted-hull outlines (back-face cull front, push along smoothed vertex normals) for hero props/characters, or 2D screen-space/sprite outlines.
- **Lighting**: use flat/gradient `Environment` ambient light + 1 shadow-casting `DirectionalLight3D`; bake static shadows with `LightmapGI` instead of expensive real-time GI.
- **Post-processing budget**: keep mobile post-processing minimal (subtle glow/tonemap only); avoid heavy SSAO/SSR/Volumetrics on mid/low-tier Android devices.
- **Asset sourcing**: prefer consistent CC0 stylized packs (e.g., Kenney, Quaternius) or AI-generated 3D meshes passed through Blender decimation + shared color-palette atlas textures.

## Anti-Blur & Clarity Checklist (Fix "Blurry / Muddy" Renders)

When a Godot 2D or 3D scene looks blurry or muddy, check these 5 settings in order:

1. **Anti-aliasing method**:
   - Prefer **MSAA 2x/4x** (`rendering/anti_aliasing/quality/msaa_3d` or `msaa_2d`) on mobile instead of **TAA** or **FXAA**. TAA smears thin edges and stylized silhouettes in motion.
2. **3D Render Scaling**:
   - Check `rendering/scaling_3d/scale` == `1.0` and `rendering/scaling_3d/mode` (disable unintended FSR 1.0/2.2 or bilinear sub-native downscaling during look-dev).
3. **Texture import & filtering**:
   - **Pixel art / crisp 2D**: set `rendering/textures/canvas_textures/default_texture_filter` to **Nearest** (`0`) in Project Settings (or per `CanvasItem.texture_filter`), and reimport UI/pixel sprites with **Lossless** compression instead of lossy VRAM S3TC/ETC2.
   - **3D textures**: ensure mipmaps are generated and anisotropic filtering is enabled so angled floors do not turn muddy; verify `size_limit` isn't downscaling textures on import.
4. **Stretch mode & high-DPI**:
   - Keep `display/window/stretch/mode="canvas_items"` and `aspect="expand"`, and enable `display/window/dpi/allow_hidpi=true` (default in 4.x) so 2D vector/text stays sharp on high-PPI Android screens.
5. **Depth of Field & Bloom**:
   - Turn **DOF** off in `CameraAttributes` unless explicitly art-directed for closeups; clamp `WorldEnvironment` glow intensity so bright surfaces do not wash out shapes.

## References

- [lighting-gi-and-shadows.md](./references/lighting-gi-and-shadows.md): Forward+ / Mobile / Compatibility capability matrix, `LightmapGI` / `VoxelGI` / `SDFGI` / `ReflectionProbe` selection & leak fixes, CSM & positional shadow atlas tuning, shadow acne vs peter-panning table, PCSS soft shadows, and 3D production checklist (`Jolt Physics`, glTF suffixes, LOD, occlusion culling, navigation).
