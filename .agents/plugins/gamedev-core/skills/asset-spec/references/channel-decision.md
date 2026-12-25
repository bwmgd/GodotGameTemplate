# Asset Channel Decision Matrix

Choose the production channel deliberately for every asset family in `design/art-bible.md` and `design/assets/<family>.md`. Never default to raster AI image generation when vector code or a vetted open-source pack is cleaner, sharper, cheaper, or more consistent.

## 1. Decision Table

| Channel (`source`) | Best Fit (When to Pick) | Typical Outputs | Anti-Patterns (When NOT to Pick) | Primary Owner |
|---|---|---|---|---|
| `vector-code` | Minimalist/geometric shapes, neon trails, dynamic UI bars, shaders, crisp static vector emblems, procedural synth SFX | `.svg`, Godot `Polygon2D` / `Line2D` / `StyleBoxFlat` / `.gdshader`, procedural audio | Do **not** use for organic characters, painterly backgrounds, or complex realistic textures | `dev` (runtime code/shaders/synth); `asset-producer` (static `.svg` files) |
| `opensource` / `cc0` | Standardized UI icons, fonts, tile/prop kits, PBR materials & low-poly environments, common foley SFX | SIL OFL fonts, Lucide / Kenney UI icons, Kenney / Quaternius CC0 packs, AmbientCG / Poly Haven, CC0 SFX | Do **not** accept GPL/AGPL, `CC-BY-NC`, `CC-BY-SA` (unless approved), or unverified scrapes; never leave out source URL & license | `asset-producer` |
| `generated` | Unique art-directed key art, original character portraits/sheets (`@Name` consistency), custom card/item illustrations, hand-painted backgrounds, mood boards, VO (`gflow_narrate`), approved trailers | PNG sprites/illustrations (`gflow` / `image-generator`), 2K upscales, synthesized VO/SFX/music (`gflow_narrate` / `gemini-api-cli`) | Do **not** AI-generate simple geometric shapes, neon lines, flat HUD boxes, or monochrome UI icons | `asset-producer` |
| `hybrid` | Cohesive base + hero focal polish (e.g., AI mood/hero illustration over `vector-code` gameplay, or CC0 kit + shader/AI decals) | Mixed manifest entries per sub-asset | Do **not** mix clashing visual styles without palette/shader unification | `asset-producer` + `dev` |

## 2. Genre Examples

- **Minimalist Geometric / Neon Arcade** (e.g., *Neon Pulse*):
  - Player ship/orb, obstacles, trails, particles, glow -> `vector-code` (`dev` via `Polygon2D`/`Line2D`/canvas shaders — zero raster blur, infinite resolution).
  - Minimalist synth SFX (pulse ticks, chimes, frequency sweeps, shield break) -> `vector-code` (synthesized deterministically into `.wav` via a small Python stdlib `wave`+`math` script with millisecond-accurate pitch/duration and zero API cost; organic foley/ambient SFX use `cc0` or `gemini-api-cli`).
  - UI icons (pause, sound, trophy) & fonts -> `opensource` (Kenney/Lucide SVG + SIL OFL font, handled by `asset-producer`).
  - App store icon / splash key art -> `generated` (`gflow` / `image-generator`, handled by `asset-producer`).
- **Stylized 2D / Low-Poly 3D** (Godot):
  - Environment tiles/props -> `cc0` base kit (Kenney/Quaternius) or cohesive `generated` family anchored to `design/art-refs/`.
  - Hero character & key UI art -> `generated` (`gflow` `@Name` consistency).

## 3. Open-Source License Allowlist

- **Allowed without extra escalation**: `CC0`, `MIT`, `Apache-2.0`, `BSD-2-Clause` / `BSD-3-Clause`, `SIL OFL-1.1` (fonts).
- **Reject by default**: `GPL`, `AGPL`, `CC-BY-NC`, `CC-BY-SA` (copyleft/non-commercial), or assets with missing/unclear license terms.
- Always record `"source"`, `"license"`, and `"url"` in `production/assets/manifest.json`.
