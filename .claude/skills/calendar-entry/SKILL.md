---
name: calendar-entry
description: >
  Create a Google Calendar entry (a meeting with one or more people, or a block of time) with
  the user's own preferred meeting link as the location, and no automatic Google Meet link.
  Use when the user says "put in a meeting", "create a calendar entry", "schedule a call with
  …", "add this to my calendar", "invite … for tomorrow at 7", or any request to create an
  event, including from other skills (outreach, Daybook, workshops). On the first use it asks
  for the preferred meeting link and stores it.
---

Follow the [shared workflow](../../../automation/daybook/workflows/calendar-entry.md).

Find the Google Calendar connector with ToolSearch "calendar". In `create_event`
pass `addGoogleMeetUrl: false`, guest emails in `attendees`, local ISO times in
`startTime` and `endTime`, and the title as `summary`. Also pass `addGoogleMeetUrl: false`
in `update_event` when adding guests. Verify the saved location and empty `conferenceData`.
