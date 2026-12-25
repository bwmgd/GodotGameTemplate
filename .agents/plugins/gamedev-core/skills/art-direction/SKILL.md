---
name: art-direction
description: >-
  GodotGameTemplate studio workflow: define the project's visual target in
  design/art-bible.md and generate 2-4 style reference images into
  design/art-refs/. Lets each project choose its own art direction freely,
  requires explicit approval, and updates art.direction.
---

# Art Direction — Art Bible & References

Lock a cohesive visual target before producing individual assets or building scenes.

## Steps

1. **Read context and rendering clarity guide.**
   - Read `project.yaml` and `design/game-brief.md`.
   - Load `godot-stylized-look` for its universal anti-blur & clarity checklist (and stylized recipes if applicable).

2. **Align on visual choices (one decision at a time).**
   - Use `ask_question` to confirm:
     1. **Direction & sub-style**: choose the art direction fitting the brief and renderer (`compatibility` / `mobile` / `forward_plus`), e.g. `stylized` (Cel/Toon, Low-Poly), `pixel` (Crisp Pixel Art), `minimal-vector` (Geometric/Neon), `hand-drawn` (2D Illustrated), or `realistic-pbr`.
     2. **Color palette & mood**: 2–3 key tone options matching the brief.
     3. **Camera & readability scale**: silhouette clarity on target screens (`platforms.primary` and `platforms.planned`).
     4. **Asset production channels**: consult `.agents/plugins/gamedev-core/skills/asset-spec/references/channel-decision.md` and decide per asset family whether it uses `vector-code` (procedural/SVG/shader), `opensource` (`cc0`), `generated` (`gflow`/`image-generator`), or `hybrid`. Never default to raster AI images for minimalist geometric/neon visuals or standard flat UI.
     5. **UI single anchor & typography**:
        - Load `game-ux-ui-design`.
        - Lock **one shipped UI single anchor** per primary screen role (`design/art-refs/ui/<screen>/anchor.png` — user capture or official App Store / Google Play / Steam screenshot matching screen job and orientation, fetched via the `browser` subagent when appropriate) instead of designing UI from abstract checklists alone.
        - Lock the **UI font family** (`SIL OFL` display font + tabular numerals `tnum`, sourced via `opensource` by `asset-producer` and recorded in `production/assets/manifest.json`; never leave the engine default fallback font) and **surface language** (`Operate` frameless HUD / `Manage` structured scan / `Experience` live-world overlay vs framed panels).

3. **Generate reference images (when visual alignment needs them).**
   - For painted, illustrated, character-driven, or rich textured styles: generate **2–4** cohesive style reference images saved under `design/art-refs/` (either via `asset-producer` or `image-generator`) and inspect them with `read_file`.
   - For purely minimalist geometric / `vector-code` styles: reference images are **optional** (0–2 mood boards max, or skip image generation and lock exact hex palette, line weights, and shader/shape rules directly in `design/art-bible.md`).

4. **Draft `design/art-bible.md`.**
   - Fill [art-bible.template.md](./resources/art-bible.template.md) in **Simplified Chinese**, listing concrete palette hex codes, shape rules, pixel/texel density, lighting/post-processing baseline, the UI single-anchor path (or explicitly marked recalled anatomy if none exists), UI font family (`opensource` / `SIL OFL`), UI surface/panel language, and each asset family's channel + owner (`dev` vs `asset-producer`).

5. **Review & Approve.**
   - Present the art bible and reference image paths (if any) to the user for explicit approval.
   - Update `project.yaml` `art.direction` (and keep `project.stage: art` ready for `plan-tasks`).

## Verification
- Confirm `design/art-bible.md` exists with explicit per-family production channels (`vector-code` / `opensource` / `generated` / `hybrid`), records the UI single anchor path (or explicitly marked recalled anatomy), UI font asset family (`opensource` / `SIL OFL`), and UI surface/panel language, and that `design/art-refs/` contains 2–4 images whenever non-vector visual styles were chosen. Recommend running `plan-tasks` next.
