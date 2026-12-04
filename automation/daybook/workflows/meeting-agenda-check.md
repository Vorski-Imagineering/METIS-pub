# Meeting agenda check

Read `automation/daybook/rules.md` first.

**Every reply shows the day dashboard** (`rules.md` → "The day dashboard"): end each reply with the current day plan page.

This check answers **one question per meeting: do we need an action to prepare its agenda?**
It is organizing work. Don't draft, edit, suggest or improve agenda items, don't open Gmail or
Fathom to work one out, and don't change any calendar event. Writing the agenda is the action
you create, done later in its own session (`action-start`).

## Input

A date range. The caller says which: `daybook-morning` passes today and tomorrow,
`daybook-weekly` passes Monday to Sunday of the week being planned. On its own, take the range
from the user's words ("Thursday", "this week"); default to today and tomorrow.

## Steps

1. **Read the calendar.** Use the current client’s Google Calendar connector as described in
   its skill entry. Read all pages for the requested range in the user’s time zone. Collect
   the title, start, all-day status, attendees and their responses, organiser, colour,
   description and event link. If the connector is unavailable, follow the shared connector
   rule in `AGENTS.md`. If you cannot complete the read, state which part you could verify.
2. **Keep the meetings.** Keep events with at least one guest besides the user. Skip:
   - Daybook's own blocks (Tangerine, `colorId "6"`, title `Focus: …`);
   - events with no other guests (blocks, reminders);
   - events the user declined, and all-day events.
3. **Judge each meeting's description**, by sense, not by exact format:
   - **Agenda**: the word "Agenda" (heading, bold or line) followed by items.
   - **Unclear**: there are notes or forwarded text without clear agenda items.
   - **None**: empty, or only the meeting link.

   Note the **host**: "you" when the user is the organizer, otherwise the organizer's name.
   Meetings the user hosts are the ones that must have an agenda; list the others too.
4. **Look for existing actions.** For every meeting that is Unclear or None, look for an open
   action whose `source_link` is the calendar event link, or whose name is
   `Agenda: <meeting title>`. Use a read-only lookup with the event link URL-encoded:
   `python3 scripts/metis_api.py request GET "/actions?finished=all&responsible=any&info_field=source_link:<encoded htmlLink>"`.
   (Don't use `capture` with `"dry_run": true` for this: without a type it saves the action.)
   An open match is "action exists": show its title and link, and don't offer a second one.
   `capture` itself also returns the existing action for a known `source_link`, as a backstop.
   If the connector omits the link, read the full event. If the link is still unavailable,
   flag the meeting in the table so the user knows which action cannot be safely tracked.
5. **Show one table and ask one question.** Date and time, title, host, status (Agenda /
   Unclear / None / action exists), and for Agenda the first two lines of it, so the user can
   judge whether it is right. Hosted-by-you rows first. Then ask exactly:
   "Are all of these agendas correct?"
   - **Yes**: done. Report how many meetings were checked and return to the caller.
   - **No**: the user names the meetings that need one. Ask nothing more about content.
6. **Create the actions** with `daybook-capture`, one per named meeting:
   - title `Agenda: <meeting title> (<Mon 7 Dec>)`; for a meeting someone else hosts,
     `Get or prepare the agenda: <meeting title> (<Mon 7 Dec>)`;
   - `due`: the meeting's date (a real deadline);
   - `source_link`: the calendar event link, so a re-run finds the action instead of making
     a duplicate. If this link is unavailable, ask the user for it before capturing;
   - quest and mission: the work the meeting belongs to. Name organisation › quest › mission
     before saving and say if you picked them yourself; ask if unclear, Inbox if the user
     doesn't mind;
   - people: the host, if it isn't the user, at `involved`.

   Preview all of them in one list and save on one yes.
7. **Report** in a line per action: title, where it lives, due date, link. Then return to the
   caller: in `daybook-morning` these actions join the plan as lines (an agenda due today or
   tomorrow belongs on today's plan); in `daybook-weekly` they wait for their day.

## Common mistakes

| Mistake | Instead |
|---|---|
| Drafting or suggesting agenda items "while we're here" | Create the action. The agenda is written when that action is started |
| Asking about each meeting one by one | One table, one question |
| Updating the event description | Change nothing on the calendar |
| A new action every morning for the same meeting | Step 4: find it by the event's `htmlLink` first |
| Counting a Zoom link or forwarded text as an agenda | "Agenda" followed by items, or show it as Unclear |
