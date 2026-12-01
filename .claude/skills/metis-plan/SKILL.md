---
name: metis-plan
description: >
  Use when the user wants to plan work into METIS: starting a new project, client, venture or
  organisation, laying out a whole workload, restructuring existing quests, or "let's make a
  plan for X", "map out this project", "turn this into quests and actions", "plan this in
  METIS". Also used by daybook-setup for its interview.
---

# METIS plan workshop

Turn what the user tells you into a METIS tree (organisation, quest, mission, action) in a
live Markdown file, agree it one part at a time, and write it to METIS only on their yes.

Read `.claude/skills/daybook-setup/references/rules.md` → Modelling for how actions, people,
dates, commitments and the Inbox work. Follow [Finding a person](../../../settings/README.md#finding-a-person).

## The workshop: three steps

Say these at the start and keep to them. Every turn works on one step only.

1. **Overview.** The user gives the whole map in any order. Sort it into organisations,
   quests, missions and actions, look up what already exists (read-only), and play it back as
   a tree. Ask only where things sit and whether the map is complete.
2. **Clarify each holon**, one quest at a time, in file order. Finish a quest before the next.
3. **People.** Everyone in the plan in one pass: match, confirm, add to the name lookup.

Then the user approves the file and you write it.

**Scope:** a new project is one organisation or quest; a whole workload is several
organisations. Same steps either way. When the plan only adds to existing quests, say which
holons already exist and plan only what's new.

## The plan file

Start it from `references/plan-template.md` as soon as the first answer arrives:

| Plan for | File |
|---|---|
| Daybook setup | `$DAYBOOK_DIR/setup-plan.md` (default `~/Documents/Daybook`) |
| Anything else | `~/Documents/METIS/plans/<yyyy-mm-dd>-<slug>.md` |

Never in this repository: plans name people and private work.

- **Let the user open it.** Add the folder to the session (desktop app: `request_directory`)
  and link the file.
- **Update it after every answer**, then say in a line or two what changed. Keep the
  **Workshop steps** block at the top with its progress line (*Done: … Now: …*).
- **Keep the METIS hierarchy:** `🏢` organisation, `🎯` quest, `🧭` mission, then actions.
  When a list is hard to scan, use short tables within the relevant quest or mission with
  **Action**, **Owner**, and **Done when** columns. Group rows by priority or work area when
  helpful. Keep people, their steps, and date, promise or open-decision markers (⏰ 🤝 ⏳ ❓)
  with the relevant action.
- **Check nesting before promising it:** `GET /classes` → `config.allowed_child_class_slugs`.
  Today a quest holds missions and actions, and a mission holds actions.
- If the user or another session edits the file, take the file on disk as current.
- **Until the user approves, METIS is read-only.** If they ask to create one item now, do
  just that item and mark it `✅ in METIS (id)` in the file.

## Asking questions

At most three numbered questions per turn, about the current step only (in step 2, the
current quest only). A name that comes up early goes in the People table as ❓; don't chase
it until step 3.

## Step 2: what to settle for each quest

- **Outcome:** one line. The user may decline; then the quest name stands.
- **Actions:** each named as its next step, with the completion check from `rules.md`. If
  the user folds several items into one action, keep one.
- **Dates:** ask whether a date is a real deadline or a chase date. A date the user only
  wants to work on gets none. METIS dates have no time: put a time ("by end of day") in the
  description.
- **Promises:** what the user promised (🤝, person at `promised-to-them`) and what they're
  waiting on (⏳, person at `waiting-on-them`, date = when to chase).
- **Someone else's work:** assign it to them (`responsible_person_id`).
- **Work tracked elsewhere** (a code repo, another process): one action or none, with a note
  saying where it lives.
- **Not sure yet:** offer the default: create the quest with one action, *Fill in the
  <quest> quest: <what's missing>*, dated for when the user says they'll do it. Ask when;
  don't assume today.
- **Time:** if the user says how long something takes, note it; after writing, save it with
  Daybook's `estimate` command.

## Step 3: people and organisations

The name lookup first, then `GET /search?q=<name>&types=person`. A LinkedIn URL the user gives
can be matched against the `linkedin` stored on the person, without visiting LinkedIn. Flag
any unsure match and ask; never guess. Add each confirmed person to the name lookup.

**Save a link the moment the user gives it.** When the user gives someone's LinkedIn or
email, create or update the METIS person and the name lookup row right away, even if the rest
of the plan waits. A link kept only in the plan file is lost to the next session, and the
user has to give it again.

**Link each quest's people as collaborators** (`collaborators` command, see the rules): the
people a quest or mission is for or done with, so `daybook-update` can send them updates.

**Add who the plan needs.** When a person or organisation in the plan isn't in METIS, adding
them is part of writing the plan; the user's yes to the plan covers it, so don't ask again.
- **Person with a link** (LinkedIn or email from the user): `POST /people`
  `{"name": ..., "contact": {"linkedin": "<url without query string>"}}`. A `409` means that
  link is already on someone: use that person. Add them to the name lookup.
- **Person without a link:** look for them where the plan points (their organisation's
  people, found with `organisation-profile`). Ask the user only if that finds nothing.
- **Organisation:** the `organisation-profile` skill, from the website or LinkedIn page the
  user gave. It shows the profile before writing and lists the organisation's people.

Renaming a person isn't in the API; do it on their About page in the app.

## Writing it (on the user's yes)

Raw calls take the JSON body on stdin:
`echo '<json>' | python3 scripts/metis_api.py request POST /holons`. The reply nests the new
record under `holon` (`.holon.id`).

1. Quests: `{"metis_class": "quest", "parent_id": <organisation>, "name": ..., "step": "active"}`.
2. Missions: `{"metis_class": "mission", "parent_id": <quest id>, "name": ...}`.
3. Actions: `python3 automation/daybook/daybook.py capture`, one call per action, with
   `parent_id`, `due`, `people`, `responsible_person_id`, `commitment` and `promised_to`, and
   `description_html` for completion criteria and notes. Capture needs a Daybook config; if
   it exits 2, run `daybook-setup` step 0 first.
   Check `GET /holons/{parent_id}/responsible-options` before assigning a teammate. If an
   approved action has an open owner, or its named owner is ineligible, preserve any intended
   owner in the description. Capture defaults to the caller, so clear that default on the new
   action with `POST /holons/{action_id}/lifecycle/update`, a note, and explicit
   `"responsible_person_id": null`. Report any assignment that remains open.
4. **Read it back:** `GET /actions?parent_id=<id>&responsible=any` for each quest and
   mission; check dates, owners and people.
5. Mark the file written, with the ids, and list what was left out and why.

Some names are reserved for site navigation (for example "Asks"): METIS refuses them with a
400 that says so. Pick a near name and tell the user.

## Show the user

The plan file while you work. After writing: what was created per organisation (quests,
missions, actions), the people linked, and what was left out and why.
