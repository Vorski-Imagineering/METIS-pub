---
name: action-start
description: >
  Start working on one Daybook action: mark it In progress in METIS with a "Started:" note, log
  the start locally for planning telemetry, show what the action is and what done means, and
  propose two or three concrete ways the agent can help. Use when the user says "start <action>",
  "let's work on <title>", "action start", "I'm starting on …", or picks an action to work on now.
---

# Action start

Read `../daybook-setup/references/rules.md` first. This skill opens one **work session** on one
Audax action. `action-done` closes it. Together they are the telemetry Daybook plans from, so
never skip the `start` call, even when the user just wants to get going.

## Steps

1. **Find the action.** The user names it by title (dictated, so fuzzy), id or URL, or says
   nothing (then use `next`'s item). Match against today's plan first (`days/<today>.md`), then
   METIS (`GET /search?q=<words>&types=holon`, actions only). If more than one fits, ask once,
   naming each by title with organisation › quest › mission. Outreach items (`outreach:<id>`)
   are not handled here: give the Outreach queue link and stop.

2. **Start it.** Ask nothing first. Pass a one-line intent if the user gave one ("outline
   first"), else leave it out.

   ```bash
   python3 automation/daybook/daybook.py start <<'JSON'
   {"action_id": 2446, "intent": "...", "session_id": "${CLAUDE_SESSION_ID}", "agent": "claude", "cwd": "<repo root or working folder>"}
   JSON
   ```

   If `${CLAUDE_SESSION_ID}` above is still a literal placeholder (Codex, older clients), leave
   `session_id` out: `action-done` then finds the session by `cwd`. `start` moves the action to
   **In progress** with the note `Started: <intent>` (only the note if it already is In progress),
   logs a `started` event and a `Log` line, and returns the brief below. If `moved` is false with
   a `move_error`, say in one line that the note went in but the stage didn't move.

3. **Name the session** (desktop app only): `mcp__ccd_session_mgmt__set_session_title` with
   `{"session_id": "self", "title": "<action title>"}`. Skip silently elsewhere.

4. **Brief, short.** From the `start` output:
   - **What:** title, then `where` as organisation › quest › mission, and the `url`.
   - **Done when:** `done_when`, or "not stated" plus one proposed definition (ask the user to
     confirm it only if the work depends on it).
   - **Context:** people and their steps (`promised-to-them` = you owe them,
     `waiting-on-them` = they owe you), `due`, `commitment`, the last note, and estimate.
   - **Plan:** if `planned` is false, one line: "Not in today's plan" and which block it pushes
     (`left`). If `block` is set and it starts well after `block.start`, say how late, once,
     without judgement.

5. **Propose how you can help: two or three concrete offers**, each a thing you would actually
   produce, tied to a skill or tool, plus "or you do it and I stay out of the way". Read the
   action, its notes and `source_link` first so the offers are specific. Examples:
   - an email or update draft → `daybook-update` or a Gmail draft (never sent without a yes);
   - a meeting's decisions → `fathom-export`, then a summary filed on the action;
   - a document → outline it in the organisation's repo under `~/Holons/<org>/`;
   - research → a short brief with sources;
   - people to find or message → `metis`, `linkedin-automation`.

   Ask which one, then do it. Remember which offer the user took (`help` for `action-done`:
   e.g. `"draft"`, `"research"`, `"doc"`, `"none"`).

6. **Logging mode: from now until `action-done`, the action is the work log.** Say so in one
   line when you start ("Logging this on <title> as we go."), and keep the action's id in
   mind for every later step. Write to the action **as each thing happens, not at the end**:
   - **Every entity created or changed** gets a note on this action the moment it exists: a
     METIS page, invitation page, journey, holon, action, list or membership; a Google doc,
     form, sheet or calendar event; a file or repo commit; a Gmail draft or sent email; a
     GitHub issue. The note says what it is, its **link or id**, where it lives (organisation
     › quest › mission), and what is still to do on it.
   - **Every link, pasted text, decision or new fact** the user gives goes on at once through
     `action-update` (a verbatim note), before you use it.
   - **Stable facts also go in the description** (the shareable link, the source document, the
     agreed result), keeping the existing `Done when`, so the action page shows them.
   - **Only what belongs to this action's outcome.** Leave out the system's own business: bugs
     or requests filed with the developers (GitHub issues), changes to skills, rules or tools,
     and wrong turns in how we worked (a tool tried by mistake). Those live in their own place,
     not in the action's notes. A dead end goes on the action only when the next person doing
     this work needs it to avoid a real trap. If unsure whether something is relevant, leave
     it out and mention it in chat.
   - If the user switches to another action, run `action-start` for it: its notes go on the new
     one, and say which action you are now logging on.
   New tasks that come up go to `daybook-capture`, not into this action.
   When the user says "done", "I'm stopping" or "wrap this up", run `action-done`.
