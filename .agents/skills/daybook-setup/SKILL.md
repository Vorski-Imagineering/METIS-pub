---
name: daybook-setup
description: >-
  Set up Daybook, the personal work agent: interview the user about their projects, the people in
  each, and the promises in both directions, then create the quests, actions and people links in
  METIS and reconcile against their notebooks. Use when the user says "set me up", "set up
  Daybook", "get me organised", "interview me about my projects", "onboard me", or when another
  Daybook skill exits with code 2 (no config).
---

Read and follow `.claude/skills/daybook-setup/SKILL.md`, and the shared rules in `.claude/skills/daybook-setup/references/rules.md`. Run the CLI from the repository root: `python3 automation/daybook/daybook.py <command>`, with JSON on stdin. On Windows use `py -X utf8` if `python3` is unavailable.
