---
name: cut
description: >-
  GodotGameTemplate studio workflow: review remaining backlog against the core
  loop in design/game-brief.md, propose scope cuts and a high-ROI polish list
  in production/cut-list.md, and set a target release date upon user approval.
---

# Cut — Scope Freeze & Polish List

Protect the shipping date by cutting non-essential scope and focusing on high-impact polish.

## Steps

1. **Read design and backlog.**
   - Read `design/game-brief.md`, `production/backlog.md`, and open `production/tasks/*.md`.

2. **Propose cuts and polish.**
   - Separate remaining tasks into:
     - **Must-Keep**: strictly required for the core loop to feel complete.
     - **Cut**: defer to Post-MVP without breaking the core loop.
     - **High-ROI Polish**: small tweaks (juice, SFX, onboarding clarity, hit-stop, UI alignment) that noticeably elevate player feel.
   - Propose a concrete target release date using `ask_question` or direct options.

3. **Draft `production/cut-list.md`.**
   - Use [cut-list.template.md](./resources/cut-list.template.md) in **Simplified Chinese**.
   - Present the draft to the user and require explicit approval.

4. **Apply approved cuts (preserve history).**
   - Never delete cut task cards; update their status to `cut` with a short note in `production/backlog.md` and the task card itself.
   - Create `ready` polish task cards (`T-xxx`) if any new polish items were approved.

## Verification
- Confirm `production/cut-list.md` exists and `production/backlog.md` reflects the approved `cut` statuses. Recommend running `build-feature` on remaining polish tasks or `release` when done.
