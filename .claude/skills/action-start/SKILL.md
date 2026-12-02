---
name: action-start
description: >
  Start working on one Daybook action: mark it In progress in METIS with a "Started:" note, log
  the start locally for planning telemetry, show what the action is and what done means, and
  propose two or three concrete ways the agent can help. Use when the user says "start this action",
  "let's work on the action title", "action start", "I'm starting on …", or picks an action to work on now.
---

Follow the [shared workflow](../../../automation/daybook/workflows/action-start.md).

Pass `"agent": "claude"` and the expanded `${CLAUDE_SESSION_ID}` when available. In the desktop app, set the current session title with `mcp__ccd_session_mgmt__set_session_title` using `{"session_id": "self", "title": "<action title>"}`.
