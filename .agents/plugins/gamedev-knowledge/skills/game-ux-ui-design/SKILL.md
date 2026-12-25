---
name: game-ux-ui-design
description: >-
  Shipped-grade visual game UI/UX design and critique: single-anchor reference
  workflow, screen classification (Operate/Manage/Experience), anti-generic
  game-ui-tells checklist, and screenshot-vs-anchor visual iteration for HUDs,
  menus, shops, inventories, and overlays. Pair with `game-ui-ux` and
  `godot-ui-control`. Not for non-game web/SaaS product UI.
---

# Game UX/UI Visual Design

A screen built from one strong shipped reference beats a screen built from blended
references or abstract wireframes. One shipped screenshot preserves tuned coupling across
proportion, density, typography rhythm, material, and eye flow.

Pair this skill with `game-ui-ux` (layout/scaling/focus engineering floors) and
`godot-ui-control` (Godot `Control`/`Theme`/`StyleBox` implementation).

## Pick the path that fits

| Need | Action |
|---|---|
| Design or build a new HUD / menu / overlay | Run the 5-step anchor loop below |
| Review or upgrade an existing screen | Critique against `references/game-ui-tells.md` + run Step 5 comparison |

## The single-anchor loop

### 1. Brief (five lines max)

Lock: game & world tone (1 line), screen purpose & primary player action, target platform /
input / viewing distance (`project.yaml`), engine implementation medium, and user-locked
decisions. Classify the screen to set visual restraint:

- **Operate** (in-play HUD, combat overlays): maximum restraint; gameplay owns the center.
- **Manage** (inventory, shop, skills, settings): scan speed, hierarchy, and clean density.
- **Experience** (title, rewards, results, level-up): commit fully to the game's fantasy.

### 2. Anchor (one hero per screen)

Select **one** shipped game's screenshot (`design/art-refs/ui/<screen>/anchor.png`) that
does the same job at the quality bar you want. Allow at most two support images, each naming
the exact single detail borrowed (e.g., rarity badge frame); if you need a third, change the
hero anchor instead.

> **Why an actual image is mandatory:** Applying anti-AI checklists from memory *without* an
> actual shipped screenshot fails — it merely swaps AI glass cards for AI dark/sci-fi
> dashboard cards. When no local game capture is available, capturing a real shipped **Apple
> App Store / Google Play / Steam** product screenshot (matching screen job and orientation, via
> the `browser` subagent or user upload) into `design/art-refs/ui/<screen>/anchor.png` is the
> fastest compliant path.

See `references/finding-anchors.md` for capture tips and site terms.

### 3. Measure & Translate (`ANATOMY.md`)

Inspect the anchor image via `read_file` and record measurements before writing UI code:
region proportions, distinct type sizes, accent area share, corner treatment, border weights,
and visual hierarchy mechanisms.

Then translate:
- **Keep** structural mechanisms (proportion, hierarchy, density, rhythm, state visibility).
- **Change** identity to match `design/art-bible.md` (palette roles, typeface, materials,
  motifs, real game copy — never copy another game's art/logos/fonts).
- **Drop** elements only the anchor's game needs.

### 4. Build at full fidelity

Build directly in the engine (`Control` / `Theme` / `StyleBox` / `.gdshader` for Godot, or
UMG / CommonUI for Unreal) using realistic game names, worst-case long labels, and stressed
states (low HP, empty/full list, cannot afford, disabled).

Before finalizing:
- Check `references/game-ui-tells.md` to strip generic AI dashboard habits (unmotivated
  navy+cyan glow, rounded translucent boxes on every stat, dark chamfered sci-fi cards, pill CTA
  buttons, 300ms CSS fades, four corners equally weighted, missing focus/input glyphs).
- **Never ship the engine's default fallback font** (Godot default sans / Unreal default Roboto);
  install a licensed display + tabular-numeral (`tnum`) font (e.g., `SIL OFL` via
  `asset-producer` recorded in `production/assets/manifest.json`) before declaring full fidelity.
- Keep `Operate` HUDs frameless and quiet at idle (hide conditional widgets such as `×1` combo
  badges, empty decay bars, or inactive buffs until triggered), and avoid enclosing live-world
  `Experience` screens (Title/Game Over) in opaque modal cards when the anchor floats typography
  over a tuned scrim.
- Hold minimum typography, contrast, safe-area, and touch/gamepad floors from
  `references/platform-numbers.md` and `references/feel-and-states.md`.

### 5. Compare & iterate (up to 3 rounds)

Capture **multi-state sweeps** of the live rendered screens (e.g., `title`, `hud`, `pause`,
`gameover`, plus stressed states) using the project's verification workflow (`capture_runner.gd`
/ `godot-verify` / `unreal-verify`) into `production/qa/evidence/<task-id>/` and inspect every
rendered screenshot **side-by-side** against `anchor.png` via `read_file` (let `verifier`
review independently whenever possible):

- Pick the **top 3 visual/hierarchy gaps** per round, fix them together, and re-capture.
- After 3 rounds, if the screen still falls short of the anchor's clarity and finish, revisit
  the anchor or anatomy plan instead of micro-polishing.
- Confirm technical UI floors (`game-ui-ux` safe area, multi-resolution aspect check, initial
  focus owner) separately — passing floor checks alone does not guarantee visual craft.

## Ground rules

- Never ship or redistribute another game's assets, logos, fonts, or copyrighted art.
- Respect reference site `robots.txt` rules: **Game UI Database disallows AI agents** — never
  fetch or scrape it from tools; the user may browse and capture screens themselves.
- User choices in `design/game-brief.md` and `design/art-bible.md` override defaults here.

## References

- `references/anchor-workflow.md` — selecting, reading, and translating a hero anchor.
- `references/finding-anchors.md` — where to find anchors, capture rules, site terms.
- `references/game-ui-tells.md` — generic AI UI habits vs shipped game alternatives.
- `references/platform-numbers.md` — readable font size, contrast, safe area, and localization floors.
- `references/feel-and-states.md` — UI motion timing, focus/navigation, and stressed layout states.
