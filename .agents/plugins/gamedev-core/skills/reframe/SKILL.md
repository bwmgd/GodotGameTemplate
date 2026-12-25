---
name: reframe
description: >-
  Optional, read-only GodotGameTemplate thinking skill for the primary agent.
  Use before `brief` (or whenever a game idea, mechanic, or problem is vague or
  cross-genre) to translate informal descriptions into ranked game-design and
  Godot engineering terms, map them to existing `gamedev-knowledge` and
  `gamedev-godot` skills, surface game-specific blind spots, and rewrite the
  description cleanly without modifying project files or writing code.
---

# Reframe — Game Design & Engineering Vocabulary Alignment

Translate a vague or informal game idea into precise game-design and Godot 4 vocabulary before locking `design/game-brief.md` or starting a new system.

**Read-only contract**: Do NOT edit `project.yaml`, `design/`, `production/`, or `game/`, and do NOT dispatch `dev` or `asset-producer`. Communicate with the user in **Simplified Chinese**, formatting domain terms as `English Term（中文释义）`.

## Steps

1. **Read local context first.**
   - Read `project.yaml` (if present) to ground advice in `engine.godot.dimension` (`2d` / `3d`), `renderer`, `display.orientation`, `platforms.primary`, `platforms.planned`, and `rigor`. If these fields are still empty (e.g., invoked before `start`), skip platform constraint checks and list them as open decisions to settle in `start`.
   - If the user references an existing draft (`design/game-brief.md`, `design/art-bible.md`, or a scene/script), read the primary file directly rather than relying on summaries.

2. **Disambiguate the problem shape (if ambiguous).**
   - If the user's pitch could describe 2–3 distinct design or engineering problems, briefly name each candidate problem, the single term that defines it, and the concrete sign that distinguishes them.
   - Pick the most likely framing, explain why in 1 sentence, and continue with it.

3. **Provide 5–10 ranked domain terms (up to 12 for complex cross-genre systems; prioritize high-impact terms over padding).**
   - Rank terms by how much each will materially change what gets built in Godot.
   - For each term, include:
     - **Term & plain meaning**: `English Term（中文释义）` + one plain sentence.
     - **Mapped part**: Which part of the user's pitch or existing design it names.
     - **Repo skill mapping**: Matching skill in `.agents/plugins/gamedev-knowledge/` or `.agents/plugins/gamedev-godot/` if one exists (e.g., `game-feel`, `roguelike`, `level-design`, `godot-shaders`, `godot-physics`, `game-ux-ui-design`).
     - **Actionable prompt**: What this term lets the user ask the primary agent or `dev` for next.

4. **Borrow 2–3 cross-genre or neighboring-discipline patterns.**
   - Pick 2–3 neighboring genres or fields that solved the same structural problem under different names (e.g., fighting-game frame data for action timing, tabletop deckbuilders for economy pacing, cinematography staging for 3D readability).
   - For each, state what carries over, where the analogy breaks, and which useful terms carry back.

5. **Surface game-specific blind spots.**
   - Explicitly flag critical aspects the user did not mention yet, checking:
     - 30-second micro-loop vs. 5-minute session loop
     - Wave-shaped difficulty curve (introduce → pressure → release → test) and fair failure attribution
     - Input forgiveness & game feel (`Input Buffer`, `Coyote Time`, `Hitstop`, visual/audio confirmation)
     - Visual readability (foreground/hazard vs. background contrast, UI restraint)
     - Target platform constraints from `project.yaml` (touch ergonomics, portrait/landscape safe areas, Web/minigame package budget, shader/renderer compatibility)

6. **Rewrite the description & hand off.**
   - Produce one crisp **术语对齐后的需求描述** (in Simplified Chinese with key English terms preserved) that can feed directly into `brief` (noting that `brief` will still preserve the user's original verbatim **一句话卖点**).
   - Recommend the natural next step:
     - Run `brief` if the vocabulary is now clear and ready for a one-page game brief.
     - Run `sharpen` if the user wants to tighten acceptance criteria, primary evidence, and non-goals before `plan-tasks`.
