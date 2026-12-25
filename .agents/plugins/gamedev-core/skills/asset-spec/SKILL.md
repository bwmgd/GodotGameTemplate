---
name: asset-spec
description: >-
  GodotGameTemplate studio workflow: write an asset family specification under
  design/assets/<family>.md and maintain the asset manifest schema at
  production/assets/manifest.json before delegating production to asset-producer.
---

# Asset Spec & Manifest Schema

Define exact technical and visual specifications for an asset family so `asset-producer` can deliver engine-ready assets without guessing.

## Steps

1. **Read context.**
   - Read `project.yaml`, `design/art-bible.md`, and [channel-decision.md](./references/channel-decision.md).

2. **Write `design/assets/<family>.md`.**
   - Use [asset-spec.template.md](./resources/asset-spec.template.md) in **Simplified Chinese**.
   - Explicitly specify `产出路线` (`vector-code` | `opensource` | `cc0` | `generated` | `hybrid`), `选择理由`, and `负责角色` (`dev` for runtime procedural/code/shaders/synth; `asset-producer` for static `.svg`, open-source/CC0 sourcing, or AI generation).
   - Specify exact asset IDs (`A-<family>-01`, ...), quantity, pixel dimensions or polycount/texture budget, animation frames/states, target engine format, and exact target path (`game/assets/...`).

3. **Ensure `production/assets/manifest.json` follows the schema.**
   - If `production/assets/manifest.json` does not exist, initialize it as `[]`.
   - Every entry must follow this JSON object schema:
     ```json
     [
       {
         "id": "A-hero-01",
         "family": "hero",
         "path": "res://assets/sprites/hero.png",
         "source": "generated",
         "license": "generated-project-owned",
         "url": "",
         "spec": "design/assets/hero.md",
         "status": "approved"
       }
     ]
     ```
   - Allowed `source` values: `"vector-code"` | `"opensource"` | `"cc0"` | `"generated"` | `"handmade"`.
   - Allowed `status` values: `"draft"` | `"approved"` | `"cut"`.
   - Record `"url"` whenever `source` is `"opensource"` or `"cc0"`.
   - `path` must use Godot `res://...` (including `res://src/...` for `vector-code` scenes/shaders).

## Verification
- Confirm `design/assets/<family>.md` exists and `production/assets/manifest.json` parses as valid JSON (`python -m json.tool production/assets/manifest.json`).
