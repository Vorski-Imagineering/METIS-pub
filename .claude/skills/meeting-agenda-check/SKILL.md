---
name: meeting-agenda-check
description: >
  Check that each meeting in a date range has an agenda in its calendar description, show the
  user the list, and on a "no" create one action per meeting to prepare its agenda. It never
  writes or edits an agenda. Called by daybook-morning (today and tomorrow) and daybook-weekly
  (next week). Use on its own when the user says "check my agendas", "do my meetings have
  agendas", "agenda check for Thursday", or "which meetings need an agenda".
---

Follow the [shared workflow](../../../automation/daybook/workflows/meeting-agenda-check.md).

Find the Google Calendar connector with ToolSearch "calendar". Use its
`list_events` operation with date bounds and follow pagination. Read full event
details when the list response omits fields the workflow needs.
