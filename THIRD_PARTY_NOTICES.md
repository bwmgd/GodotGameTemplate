# Third-Party Notices

This repository incorporates or takes inspiration from the following open-source projects:

1. **awesome-gamedev-agent-skills**
   - Source: https://github.com/gamedev-skills/awesome-gamedev-agent-skills
   - License: Apache-2.0
   - Usage: Selected skills (router, disciplines, genres, selected workflows, and Godot GDScript skills) are vendored into `.agents/plugins/gamedev-knowledge/` and `.agents/plugins/gamedev-godot/`, with upstream `LICENSE` and `NOTICE` preserved under `vendor-licenses/awesome-gamedev-agent-skills/` in each plugin.

2. **Claude-Code-Game-Studios**
   - Source: https://github.com/donchitos/claude-code-game-studios
   - License: MIT
   - Usage: Studio workflow concepts (brief-first light path, playable-with-screenshot definition of done, role boundaries) adapted cleanly for Antigravity; no source files copied directly.

3. **Godogen**
   - Source: https://github.com/htdt/godogen
   - License: MIT
   - Usage: Conceptual inspiration for Godot silent-failure trap checklists, build-time scene builder serialization guards, deterministic `--write-movie` video capture, and clean-room sprite-grid slicing / seamless audio-loop helper scripts; no source files copied directly.

4. **game-ux-ui-skill**
   - Source: https://github.com/SillyToolValley/game-ux-ui-skill
   - License: MIT
   - Usage: Visual game UI single-anchor workflow and reference guides (`anchor-workflow.md`, `finding-anchors.md`, `game-ui-tells.md`, `platform-numbers.md`, `feel-and-states.md`) adapted into `.agents/plugins/gamedev-knowledge/skills/game-ux-ui-design/`, with upstream `LICENSE` preserved under `.agents/plugins/gamedev-knowledge/vendor-licenses/game-ux-ui-skill/LICENSE`.

5. **godot_for_minigame**
   - Source: https://github.com/AnranS/godot_for_minigame
   - License: MIT
   - Usage: Documented as an optional on-demand external export toolchain for WeChat/Douyin/TikTok Mini Games in `.agents/plugins/gamedev-godot/skills/godot-minigame-pipeline/`, paired with a decoupled runtime-only adapter in `.agents/plugins/gamedev-godot/skills/godot-setup/`. No source files or binary templates are vendored into this repository.

6. **mintuz/skills**
   - Source: https://github.com/mintuz/skills
   - License: MIT
   - Usage: Conceptual inspiration for `.agents/plugins/gamedev-core/skills/reframe/SKILL.md` (read-only 6-step domain vocabulary alignment, cross-domain analogies with boundaries, and blind-spot surfacing, based on the `@poteto` pstack `reframe` flow). Clean-room adapted for Godot game development; no source files copied directly.

7. **chrisbanes/skills**
   - Source: https://github.com/chrisbanes/skills
   - License: Apache-2.0
   - Usage: Conceptual inspiration for `.agents/plugins/gamedev-core/skills/sharpen/SKILL.md` (read-only contract, fast-skip gate for clear small tasks, Depth/Altitude/Range lenses, and independent outside judge). Clean-room adapted for Godot game development; no source files copied directly.

8. **oh-my-claudecode**
   - Source: https://github.com/Yeachan-Heo/oh-my-claudecode
   - License: MIT
   - Usage: Additional conceptual inspiration fused into `.agents/plugins/gamedev-core/skills/sharpen/SKILL.md` (explicit consumer and observable change, explicit non-goals, at most one key fork question, and keeping experiment-resolvable choices executable). No source files copied directly.
