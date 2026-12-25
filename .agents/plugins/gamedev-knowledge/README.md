# gamedev-knowledge

跨引擎游戏开发领域知识与路由器插件，核心部分同步自 `awesome-gamedev-agent-skills`（`v3.0.1`），并精选整合了 `game-ux-ui-skill`。

## 包含内容

- **Router**：`router`（针对本模板裁剪，仅路由至已安装的 Godot GDScript、Disciplines、Genres 与发布 Workflows）
- **Disciplines（17 个）**：AI、游戏手感、**视觉气氛与光照渲染（`game-visuals`）**、着色器、存档、音频、物理调优、UI/UX 工程底线（`game-ui-ux`）、**发行级游戏 UI 视觉设计与单锚点迭代（`game-ux-ui-design`）**、镜头、关卡、输入、对话、程序化生成、性能优化、资产制作等
- **Genres（9 个）**：平台跳跃、Roguelike、RPG、FPS、塔防、卡牌、视觉小说、生存建造、解谜
- **Workflows（3 个）**：`game-jam`、`itch-publish`、`steam-publish`

## 更新同步

在仓库根目录执行：
```bash
python tools/sync_gamedev_skills.py
```
（注：`game-ux-ui-design` 由模板独立维护，不在 `tools/gamedev-skills.lock.json` 托管列表中，不会被上游同步覆盖。）
上游许可与署名见 `vendor-licenses/awesome-gamedev-agent-skills/` 与 `vendor-licenses/game-ux-ui-skill/`。
