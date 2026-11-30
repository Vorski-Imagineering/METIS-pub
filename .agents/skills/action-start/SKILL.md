---
name: action-start
description: >-
  Start working on one Daybook action: mark it In progress in METIS with a "Started:" note, log
  the start locally for planning telemetry, show what the action is and what done means, and
  propose two or three concrete ways the agent can help. Use when the user says "start <action>",
  "let's work on <title>", "action start", "I'm starting on …", or picks an action to work on now.
---

Read and follow `.claude/skills/action-start/SKILL.md`, and the shared rules in `.claude/skills/daybook-setup/references/rules.md`. Run the CLI from the repository root: `python3 automation/daybook/daybook.py <command>`, with JSON on stdin. On Windows use `py -X utf8` if `python3` is unavailable. Leave out `session_id` (Codex has no session id substitution) and pass `"agent": "codex"`; skip the desktop-app steps (session title, archive).
