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

# Calendar entry

Creates one event on the user's calendar through the Google Calendar connector. The user's
preferred meeting link (their Zoom room, for example) goes in the event's **location**, and
Google's own Meet link is kept off.

## 1. Get the preferred meeting link

The link is the setting **Meeting link** in `settings/my_preferences.md` (git-ignored, private
to this user; see `settings/README.md`). Read it with:

```bash
python3 scripts/settings.py get "Meeting link"
```

Exit code 0 prints the link: use it exactly as stored. Exit code 1 means it isn't set.

**If it isn't set (first use):** ask the user once, in plain words: "What is your preferred
meeting link? I'll put it in the location of every calendar entry I create (for example your
Zoom room)." Don't suggest one and don't guess from old events. Accept a URL and keep it
exactly as given (don't change `http` to `https`). Then store it:

```bash
python3 scripts/settings.py set "Meeting link" "<the link>"
```

Tell the user in one line that it is saved and that they can change it any time ("change my
meeting link to …"), and carry on with the event. Never put it in `.env` or anywhere that is
committed. A later new link replaces the old one (`set` does that).

## 2. Find the calendar tool

Use the Google Calendar connector (find it with ToolSearch "calendar"; the tools are
`create_event`, `list_events`, `update_event`, `delete_event`). If it isn't connected, ask the
user once: "Would you like to connect the Google connector?" Don't open the browser for
Calendar (see `CLAUDE.md` → Browser automation).

## 3. Work out the event

- **Who.** Find each person with the name lookup first ([Finding a person](../../../settings/README.md#finding-a-person)); the
  email comes from METIS (`GET /people/{id}`) or the lookup notes. If there is no email, ask.
  The user dictates by voice, so a garbled name is a name to match, not a new person.
- **When.** Take the time in the user's own words ("tomorrow, my 7 a.m."). Pass local time
  with no UTC offset, and set `timeZone` only if the user names a zone. Today's date is in the
  session context; resolve "tomorrow" from it. Length: use what the user says; for a
  conversation with a person default to 60 minutes; ask only if it could be a block.
- **Check the slot** with `list_events` for that window before creating. Report a clash
  and ask; never double-book silently.
- **Title.** `Victor - Ryo` style: the user's first name, a dash, the person's first name
  (or the topic, for a group). Follow what the user's existing events use.
- **Agenda.** If the user asks you to prepare one, build it from the person's open actions
  and shared work (METIS: `automation/daybook/daybook.py update` with `{"person_id": …}` lists
  them; `daybook-update` explains the output), and put it in the description as simple HTML
  (`<b>`, `<br>`). Don't invent items. Then run the readiness check below on every item.

### Readiness check: is the work behind each agenda item done before the meeting?

An agenda item is usually work that has to be finished by the meeting. For each item, find the
METIS action it corresponds to and judge whether it will be done in time:

1. **Match.** Match each item to an action by title and quest, from the same open-actions list
   the agenda came from (`daybook.py update`; for a topic or group meeting, look in the quest
   or mission it belongs to). An item with no action is **no action yet**: say so and offer
   `daybook-capture`; never make one unasked.
2. **Status.** For each matched action, read its stage and due date (`GET /holons/{id}`; the
   `update` output has them). Sort it into one of:
   - **Ready**: Done (or Retired).
   - **On track**: not done, but planned before the meeting. It is on the Daybook plan of a day
     on or before the meeting day (`$DAYBOOK_DIR/days/<date>.md`, Plan and Blocks), or in a
     calendar block that ends before the meeting starts.
   - **At risk**: not done and **not planned** before the meeting, or its due date falls after
     the meeting, or it is Waiting on someone with no chase date before the meeting.
3. **Flag.** Put the result in your report (step 5), not in the event description, as a short
   list: the meeting, "N of M agenda items ready or on track", then each at-risk item with its
   action title, quest, stage and the reason ("not planned before Thursday 10:00"). Say how
   many are ready and how many are on track, so the user can judge whether there is enough
   done. Don't decide for them what is enough.
4. **Offer, don't act.** Offer to add the at-risk items to the plan for a day before the
   meeting (`daybook-morning`) or to move the meeting. Change nothing unasked.

If there is no agenda, or the user only wants a plain entry, skip this section.

## 4. Create it

Call `create_event` with:

| Field | Value |
|---|---|
| `location` | the preferred meeting link, exactly as stored |
| `addGoogleMeetUrl` | **`false`, always, on every call** |
| `attendees` | the people's emails |
| `startTime`, `endTime` | local ISO 8601, no offset |
| `summary`, `description` | as above |

**Always pass `addGoogleMeetUrl: false` explicitly.** Tested on 2026-12-01: with a guest and
the flag left out, Google adds a Meet link to the event; with `false`, it doesn't. The
calendar tool cannot remove a Meet link afterwards, so the user would have to do it by hand.
Also pass it on `update_event` if you add guests to an existing event.

After the call, read `conferenceData` in the result: it must be `{}`. If a Meet link is there
anyway, tell the user straight away and that they must remove it by hand (the tool can't).
Also check `location` came back as the stored link.

Inviting a person sends them an email, which is the user's request when they say "put in a
meeting with X". For a block with no guests nothing is sent. Don't add guests the user didn't
name.

## 5. Report

One short paragraph: title, date and time in the user's zone (and the guest's, if the user
gave theirs, e.g. "8am Berlin"), who was invited, the link used, and the agenda if you wrote
one, followed by the readiness result (ready / on track / at risk / no action yet) with the
at-risk items named. Link the event (`htmlLink`). If this is a Daybook day, offer to add the event to the
plan or note it on the related action; don't do it unasked.

## Gotchas

- The link is the user's, not the repository's: never put a real link in this file, in
  `.env.example`, or in docs.
- Test events: if you need to test, use a guest that is the user's own address, set
  `notificationLevel: NONE`, and delete the event afterwards.
- Changing the location of an event that already has guests emails them unless you pass
  `notificationLevel: NONE`; use `NONE` for a cosmetic fix and say you did.
