---
name: linkedin-automation
description: >
  Use for LinkedIn connection and outreach workflows. Check or accept pending invitations,
  message connections, send connection requests from a Google Sheet, capture people search
  results to a Google Sheet or JSON, enrich a profile, or read recent posts. Examples include
  "check my pending invitations", "message my connections", "find my connections in Portugal",
  "save this LinkedIn search", and "get their About and recent posts".
---

# LinkedIn Automation

This skill automates LinkedIn connection management and outreach using the Chrome browser connector.
Use a signed-in LinkedIn session. Claude Code uses the Chrome extension. In Codex, follow the
connector instructions in the pacing section.

## Workspace paths

All file operations use paths relative to the user's workspace folder. Resolve the actual mounted path for that folder at the start of each session — do not hardcode session-specific paths.

- **Message template**: `{workspace}/texts/accept-invite.txt`
- **Messaged log**: `{workspace}/messaged-log.txt`

## Workflow routing

Read the user's message and pick the right workflow:

| Intent | Command file |
|---|---|
| "List / show my pending invitations" | `{workspace}/.claude/commands/invites.md` |
| "Accept one invitation" | `{workspace}/.claude/commands/accept-one.md` |
| "Accept N invitations" / "bulk accept" | `{workspace}/.claude/commands/accept-many.md` |
| "Message N connections" | `{workspace}/.claude/commands/message-connections.md` |
| "Search LinkedIn / extract search results to a Google Sheet" | `{workspace}/.claude/commands/search-to-sheet.md` |
| "Search LinkedIn people by keyword / location / degree and capture the results" | `{workspace}/.claude/commands/linkedin-search-capture.md` |
| "Find a person's LinkedIn URL by name" / "fill empty LinkedIn column" | `{workspace}/.claude/commands/linkedin-find-person.md` |
| "Send connection requests from a spreadsheet / sheet" | `{workspace}/.claude/commands/connect-from-sheet.md` |
| "Enrich / look up a LinkedIn profile's About / bio / recent post" | `{workspace}/.claude/commands/linkedin-enrich-profile.md` |
| "Get a person's / company's posts for the last N months" | `{workspace}/.claude/commands/linkedin-capture-posts.md` |

Read the appropriate command file before starting work.

For one explicitly named recipient, use their confirmed LinkedIn profile URL when
available. The message recipient picker can return several people with the same
name. Open **Message** from the confirmed profile, verify the conversation header,
send the user's text once, and check for the new outgoing message in the thread.
The first-contact template and skip rules apply to the bulk connections workflow.

For personalised follow-ups, search **Messaging → Search messages** before
opening profiles. In Codex, the visible search field may work through its
accessibility index when DOM locators cannot reach it. Verify the direct-thread
header before reading the newest messages. If the search returns no thread,
check the confirmed profile and use known relationship context in the draft.

## Pacing — mandatory for every workflow

Follow the [shared LinkedIn pacing rules](../../../automation/linkedin-automation/pacing.md).
Use `mcp__claude-in-chrome__*`. For waits between tool calls, convert the computed milliseconds
to seconds and use `Bash` with `run_in_background: true`. Wait for its task notification before
the next operation. For in-page operations, the pacing function can run in `javascript_tool`.

## General notes

- **Debug mode is always ON.** If any step fails, stop immediately and report the exact error. Do not try fallbacks or workarounds.
- LinkedIn uses obfuscated CSS class names — prefer `aria-label`, `role`, and text content to locate elements.
- Use Promise-based polling (not `await` or `sleep`) for all wait loops.
- Always use `tabs_context_mcp` first to get a valid tab ID before any browser operations.
- **`window.scrollTo` is a no-op on profile pages.** The scroll container is `MAIN#workspace`.
  Set `document.getElementById('workspace').scrollTop` instead. Profile sections are
  virtualised and only render while in view, so extract as you scroll, not afterwards.
- **Never click "…more" / "see more" page-wide.** Recommendation cards contain their own, and
  clicking one navigates away from the profile. Always scope expansion to a named section.
- **Profile-page parsing lives in one place:**
  `automation/linkedin-automation/scripts/linkedin-profile-extract.js`, ported from METIS's
  Chrome-extension parser. Inject that file and call `window.LinkedInProfile.*` — do not write
  new inline extraction JavaScript for profile pages. It covers topcard fields, About,
  experience, education, photo, other sections, hydration, throttle detection and the
  `get_page_text` payload hand-off, and it has a jsdom test suite next to it
  (`linkedin-profile-extract.test.js`). Fix bugs there, with a test.
