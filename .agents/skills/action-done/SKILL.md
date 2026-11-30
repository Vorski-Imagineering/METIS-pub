---
name: action-done
description: >-
  End a work session on one Daybook action: write what was done on the action in METIS, record
  where it stands (done, paused, waiting, dropped) with the minutes spent, save every document
  made and commit and push each repo touched, capture the session's learnings, re-plan the rest
  of the day, and close the session. Use when the user says "action done", "done", "I'm
  stopping", "wrap this action", "finish this session", or after `action-start` when the work ends.
---

Read and follow `.claude/skills/action-done/SKILL.md`, and the shared rules in `.claude/skills/daybook-setup/references/rules.md`. Run the CLI from the repository root: `python3 automation/daybook/daybook.py <command>`, with JSON on stdin. On Windows use `py -X utf8` if `python3` is unavailable. Leave out `session_id` (Codex has no session id substitution) and pass `"agent": "codex"`; skip the desktop-app steps (session title, archive).
