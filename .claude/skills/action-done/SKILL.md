---
name: action-done
description: >
  End a work session on one Daybook action: write what was done on the action in METIS, record
  where it stands (done, paused, waiting, dropped) with the minutes spent, save the session's
  learnings, capture follow-on work as new actions, re-plan the rest of the day, and close the
  session. Use when the user says "action done", "done", "I'm
  stopping", "wrap this action", "finish this session", or after `action-start` when the work ends.
---

Follow the [shared workflow](../../../automation/daybook/workflows/action-done.md).

Pass the expanded `${CLAUDE_SESSION_ID}` when the session was started with it. In the desktop app, offer to archive and use `mcp__ccd_session_mgmt__archive_session` on a yes.
