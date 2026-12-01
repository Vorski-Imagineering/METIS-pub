---
name: metis-create-work
description: Use when the user asks to add a mission or action (or several) to a METIS quest, mission or holon. Two steps: ask for everything missing, show the full plan, create only after a yes.
---

Follow `.claude/skills/metis-create-work/SKILL.md`. Never call `POST /holons` before the user has approved the shown plan.
After creating, propose an update email to each responsible person with the full text, and never send it unasked. Note every sent update on the mission or quest.
