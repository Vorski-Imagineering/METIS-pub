---
name: meeting-agenda-check
description: >-
  Check that each meeting in a date range has an agenda in its calendar description, show the
  user the list, and on a "no" create one action per meeting to prepare its agenda. It never
  writes or edits an agenda. Called by daybook-morning (today and tomorrow) and daybook-weekly
  (next week). Use on its own when the user says "check my agendas", "do my meetings have
  agendas", "agenda check for Thursday", or "which meetings need an agenda".
---

Read and follow `.claude/skills/meeting-agenda-check/SKILL.md`, and the shared rules in `.claude/skills/daybook-setup/references/rules.md`. Run the CLI from the repository root: `python3 automation/daybook/daybook.py <command>`, with JSON on stdin. On Windows use `py -X utf8` if `python3` is unavailable.
