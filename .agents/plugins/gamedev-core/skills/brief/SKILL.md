---
name: brief
description: >-
  GodotGameTemplate studio workflow: create and approve the one-page game brief
  at design/game-brief.md. Loads the matching genre skill for one round of
  genre-shaping questions, keeps the user's original pitch verbatim, drafts
  using the template, requires explicit approval, and advances stage to art.
---

# Brief — One-Page Game Brief

Produce a sharp, single-page `design/game-brief.md` before any gameplay code is written.

## Steps

1. **Check prerequisites.**
   - Read `project.yaml` (`engine.name`, `platforms`, `project.name`, `project.stage`).
   - If `project.stage` is `concept` or `project.name` is empty, stop and run `start` first.
   - *(Optional gate)* If the user's game pitch is still vague or cross-genre, optionally invoke `reframe` first to align domain vocabulary and surface blind spots; skip when the concept is already crisp.

2. **Load genre context.**
   - Identify the closest genre from the user's idea and load the matching genre skill from `gamedev-knowledge` (e.g., `platformer`, `roguelike`, `rpg`, `tower-defense`, `card-game`, `puzzle`, `fps-shooter`, `survival-crafting`, `visual-novel`) if available.

3. **Ask one focused round of genre-shaping questions.**
   - Use `ask_question` (1–3 key questions that genuinely shape gameplay feel, core loop, difficulty, or session length; put the recommended default first).
   - Confirm primary controls matching `platforms.primary` and `platforms.planned` (touch/tap/swipe/virtual stick for mobile and mini-games; keyboard+mouse and/or gamepad for desktop and web).

4. **Draft `design/game-brief.md`.**
   - Read [game-brief.template.md](./resources/game-brief.template.md) and fill every section in **Simplified Chinese**.
   - Keep the **一句话卖点** verbatim in the user's original words.
   - Keep the document strictly within **one page** (concise bullets, MVP features numbered `F-01`, `F-02`, ...).

5. **Review & Approve.**
   - Present the draft to the user and ask for explicit approval or edits.
   - Once approved, write `design/game-brief.md` and update `project.yaml` `project.stage: art`.

## Verification
- Confirm `design/game-brief.md` exists, contains `F-01` MVP features, and `project.yaml` shows `stage: art`. Recommend running `art-direction` next.
