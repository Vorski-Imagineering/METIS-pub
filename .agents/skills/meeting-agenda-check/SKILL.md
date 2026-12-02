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

Use the connected Google Calendar `search_events` tool with explicit RFC3339
`time_min` and `time_max` and the user's IANA time zone. Leave the text query unset.
Follow `next_page_token` inside the same window and use `read_event` for each candidate
whose search result omits fields the workflow needs, including attendees. Preserve
`my_response_status` from search when the detail response omits it. The connector
returns the calendar link as `url` and the colour as `color_id`. An omitted
description is not an empty description until the full record is checked.
