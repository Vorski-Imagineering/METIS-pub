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

Discover the connected Google Calendar tools by their names. Use `create_event` with
`add_google_meet: false`, the guest emails in `attendees`, and `notify: true` for invitations.
For a block with no guests pass `attendees: []` and `self_attendance: "omit"`. For a timed
event pass `start_time` and `end_time` as RFC3339 timestamps and `timezone_str` as the
IANA zone. Use `read_event` to verify the location and absence of `hangout_link`.
