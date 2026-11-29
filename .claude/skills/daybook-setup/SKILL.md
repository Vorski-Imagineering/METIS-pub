---
name: daybook-setup
description: >
  Set up Daybook, the personal work agent: interview the user about their projects, the people
  in each, and the promises in both directions, then create the quests, actions and people links
  in METIS and reconcile against their notebooks. Use when the user says "set me up", "set up
  Daybook", "get me organised", "interview me about my projects", "onboard me", or when another
  Daybook skill exits with code 2 (no config).
---

# Daybook setup

Read `references/rules.md` first. It holds the rules every Daybook skill follows.

## Start with the welcome

Before any question or command, show this banner and welcome. You can reword the welcome, but
keep its promise: **we plan first, here in conversation, and nothing goes into METIS until the
user says they're ready.** Then do the config check (step 0) and open step 1.

```text
─────────────────────────────────────────
████   ███  █   █ ████   ███   ███  █   █
█   █ █   █  █ █  █   █ █   █ █   █ █  █
█   █ █████   █   ████  █   █ █   █ ███
█   █ █   █   █   █   █ █   █ █   █ █  █
████  █   █   █   ████   ███   ███  █   █
─────────────────────────────────────────
```

> Welcome to Daybook. We'll do this in three steps:
>
> 1. **Overview.** You give me the whole map: the organisations you work in, and the quests
>    and missions in each. I'll play it back as a tree.
> 2. **Clarify each holon.** We go through one quest at a time: its outcome, the next steps,
>    real dates, and the promises going both ways.
> 3. **People.** Everyone in the plan in one pass, matched to METIS.
>
> The plan lives in a file you can open and watch change as we talk. Nothing goes into METIS
> until you've seen all of it and said you're ready. We can take more than one sitting.

## The plan file

The draft is `setup-plan.md` in the Daybook folder (`$DAYBOOK_DIR`, default
`~/Documents/Daybook`), never in this repository. Start it from
`references/plan-template.md` as soon as the user's first answer arrives.

- **Let the user open it.** The file is outside the repo, so add the Daybook folder to the
  session (in the desktop app, `request_directory`) and link the file.
- **Update it after every answer**, then say in a line or two what changed. Keep the
  **Workshop steps** block at the top and its progress line current
  (*Done: ... Now: ...*).
- **Lay it out the way METIS holds work:** one `🏢` heading per organisation, `🎯` quests under
  it, `🧭` missions under a quest, and **Action** lines under either. Each action carries its
  people with their step and the markers ⏰ 🤝 ⏳ ❓. Never a flat table of quests.
- **Check the nesting before you promise it:** `GET /classes` → each class's
  `config.allowed_child_class_slugs`. Today a quest holds missions and actions, and a mission
  holds actions.
- If the user edits the file or another session does, take the file on disk as current.
- **Until the user approves the plan, METIS is read-only:** look things up, but create,
  change and add nothing, people included.

## Asking questions

Every turn asks only about the current step, and in step 2 only about the current quest:
at most three questions, numbered. When a name comes up before step 3, write it in the
People table as ❓ and move on. When a quest is clear, mark it done in the progress line and
open the next quest in file order.

## Steps

0. **Config.** Run `python3 automation/daybook/daybook.py close`. If it exits 2, there is no
   config yet:
   - Find the user's Person id with `python3 scripts/metis_api.py request GET /auth/whoami`.
   - Ask which organisation holds their work. Find it with
     `GET /holons?q=<name>&class=organisation`, or offer to create it with
     `POST /holons {"name": ...}`.
   - Find or create its Inbox quest: `POST /holons {"metis_class":"quest","parent_id":<org>,"name":"Inbox","step":"active"}`.
   - Run `init` with `{"holder_id", "inbox_quest_id", "person_id", "people_journey": "action-people"}`.
     Confirm the ids with the user before you create anything.
1. **Overview.** Let the user list everything at once, in any order. Sort it into
   organisations, quests, missions and actions, look up existing organisations and quests
   (read-only), and play the tree back. Ask only where a thing sits and whether the map is
   complete.
2. **Clarify each holon**, one quest at a time, top to bottom. For each quest:
   - **Outcome:** one line. The user may decline; then the quest name stands.
   - **Actions:** apply the shared completion check to each action. Include the title and
     any completion criteria the title does not convey in the proposal.
   - **Dates:** ask whether a date is a real deadline or a chase date. A date the user only
     wants to work on gets no date.
   - **Promises:** what the user promised (🤝, person at `promised-to-them`) and what they're
     waiting on (⏳, person at `waiting-on-them`, date = when to chase).
   - **Someone else's work:** an action someone else does is assigned to them
     (`responsible_person_id`), not to the user.
   - **Not sure yet:** when the user can't give a quest's next step, propose a planning action
     only if you can agree on what it will produce, such as a saved list of the quest's next
     actions. Ask when they want to do it if timing matters.
   - **Work tracked elsewhere** (a code repo, another process): one action or none here, with
     a note saying where it lives.
3. **People**, in one pass over the People table: the name lookup first, then
   `GET /search?q=<name>&types=person` (see `AGENTS.md` → Finding a person). Flag any unsure
   match and ask, never guess. Add each confirmed person to the name lookup. If someone isn't
   in METIS, offer to add them: `POST /people`.
4. **Approve and write.** The plan file is the proposal. On the user's yes:
   (Raw calls: `echo '<json>' | python3 scripts/metis_api.py request POST /holons`. The body
   goes on stdin; there is no `--data` flag.)
   - Quests: `POST /holons` with `metis_class: "quest"` and `parent_id` = the organisation.
   - Missions: `POST /holons` with `metis_class: "mission"` and `parent_id` = the quest.
   - Actions: `capture`, one call per action, with `parent_id` = the quest or mission. Put
     any completion criteria the title does not convey in `description_html`.
   Report every `duplicate` or `partial` result. Then mark the file as written.
5. **Optional, afterwards.**
   - **Reconcile:** walk the user's existing notebooks and lists item by item. Each live item
     should exist exactly once. Capture what's missing and note what's dead.
   - **Working pattern:** show hours, high- and low-energy times and fixed meetings as the new
     text of `learned/energy.md`, and on a yes save it with `rule`
     `{"name": "energy", "text": "..."}`. The morning triage reads its working hours from
     there. Tell the user the file in their Daybook folder is theirs to edit.

## Show the user

The plan file, then after writing, a short summary: the quests created, the actions created, the people
linked, and what was left out and why.
