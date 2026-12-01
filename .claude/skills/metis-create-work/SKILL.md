---
name: metis-create-work
description: >
  Use when the user asks to add a mission or action (or several) to a METIS quest, mission or
  holon: "add a mission for …", "underneath it add an action …", "assign this to Zainab",
  "create these actions". Two steps: ask for everything missing, show the full plan, and
  create only after the user says yes. For a single action captured from an email or a spoken
  task in Daybook, use daybook-capture instead.
---

# Create missions and actions in METIS

Creating records is hard to undo through the API (a holon can't be deleted there), so this
skill always runs in two steps. **Never call `POST /holons` before step 2 is approved.**

Read `../metis/SKILL.md` for the client and `../metis/references/holons.md` for field rules.

## Step 1: Ask, then show the plan (no writes)

1. **Resolve the parent.** "Underneath X" is the quest, mission or holon named. Find its id
   (`GET /quests?held_by=<org>` lists a holder's quests with their missions and ids).
   An action's parent is a mission or a quest; a mission's parent is a quest.
2. **Resolve each person** with `settings/people.md` first (see `AGENTS.md`), then
   `GET /holons/{parent}/responsible-options` to confirm they can be made responsible.
   Someone not listed there can't be assigned: say so and ask.
3. **Read `GET /holons/{parent}/creatable`** for the classes, journeys and default step. Use
   the plain `action_journey` unless the user names another. Don't assume a quest's extra
   journey (e.g. "Publish a post") fits.
4. **Ask once, in one message, for everything still missing** for each item: name,
   responsible person (default: ask, never silently the user), description (what done looks
   like), due date (`follow_up_after`). An item with no description is fine if the user says so.
5. **Show the plan** as a table: parent (quest › mission), then each item with class, name,
   responsible, journey/step, due date, description. Use the user's wording, tidying only
   capitalisation. State anything you chose yourself (journey, no due date). End with "Create
   these?" and **stop**. A yes to an earlier plan does not cover a changed one.

## Step 2: Create (only after a yes)

One call per record, body on stdin to `python3 scripts/metis_api.py request POST /holons`:

```json
{"metis_class":"action","parent_id":2490,"name":"…","responsible_person_id":744,
 "description":"<p>…</p>","follow_up_after":"2026-12-05"}
```

- **The reply is wrapped: read `reply["holon"]["id"]`, not `reply["id"]`.** Parsing the wrong
  key looks like a failed create but the record exists. After any error, list the parent's
  children before retrying, so you never create a duplicate.
- Create the mission first, take its id from `holon.id`, then its actions under it.
- Write descriptions as structured rich text: `<p>` for the lead, `<ul><li>` for parts or steps, `<strong>` labels, `<a href>` links; never one long paragraph. Omit `responsible_person_id` only if the plan said "me".

## Step 3: Verify and report

Read back with `GET /actions?within_id=<mission>&responsible=<person>` (one call per person)
and `GET /quests?held_by=<org>` for the mission. Report what exists, with each responsible
person, and say what you did not set (due dates). Link the quest at
`https://app.the-gathering.earth/{slug}/`.

## Step 4: Propose the update email (never send it unasked)

After every create, **always propose an update email to each person who was made
responsible**, one email per person covering all their new items. Show the proposal in the
same message as the report: recipient (email from `GET /people/{id}` `contact.email`),
subject, and the **full text** as it would be sent. Greeting by the name they use, what was
added (mission, actions, what done looks like), due dates or "none yet, tell me what is
realistic", the app link, "Kind regards" (no name line when the Gmail signature is added; see
`daybook-update` for tone and format). End with "Send it?" and **stop**.

- **Never send automatically.** A yes to the plan is not a yes to the email. Create the Gmail
  draft only when the user wants to adjust it, and send only on their word for that text
  (`daybook-update` step 5).
- If the user declines the email, don't ask again for the same items.

## Step 5: Note every sent update on the mission or quest

Whenever an update about this work is sent (by you or by the user), **add a note on the mission
or, when there is no mission, the quest** right away, without asking:

```bash
python3 scripts/metis_api.py request POST /holons/<mission_or_quest_id>/lifecycle/update <<'JSON'
{"note": "Update email sent to <name> (<email>) on <date> from <account>. Subject: <subject>.\n\n<what it said, in short>"}
JSON
```

The note names who got it, when, the subject and what it told them. It changes no step, date or
owner. When the update covers items under several missions, note each mission.
