# Daybook setup

Read `automation/daybook/rules.md` first. It holds the rules every Daybook skill follows.

**Every reply shows the day dashboard** (`rules.md` → "The day dashboard"): end each reply with the current day plan page.

## Start with the welcome

Before any question or command, show this banner and welcome. You can reword the welcome, but
keep its promise: **we plan first, here in conversation, and nothing goes into METIS until the
user says they're ready.** Then do the config check (step 0) and open the workshop.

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

## The plan

Run the planning workshop from the `metis-plan` skill: its three steps, its plan file
(`setup-plan.md` in the Daybook folder), its question rules and its way of writing to METIS.
Setup adds a config step before it and optional extras after it.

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
1. **Plan.** Run the `metis-plan` workshop over all the user's work, through to writing it. When the
   user wants to change how planning works, change `metis-plan`, not this skill.
2. **Optional, afterwards.**
   - **Reconcile:** walk the user's existing notebooks and lists item by item. Each live item
     should exist exactly once. Capture what's missing and note what's dead.
   - **Working pattern:** show hours, high- and low-energy times and fixed meetings as the new
     text of `learned/energy.md`, and on a yes save it with `rule`
     `{"name": "energy", "text": "..."}`. The morning triage reads its working hours from
     there. Tell the user the file in their Daybook folder is theirs to edit.

## Show the user

The plan file, then after writing, a short summary: the quests created, the actions created, the people
linked, and what was left out and why.
