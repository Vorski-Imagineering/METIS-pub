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
user says they're ready.** Then do the config check (step 1) and open the interview.

```text
─────────────────────────────────────────
████   ███  █   █ ████   ███   ███  █   █
█   █ █   █  █ █  █   █ █   █ █   █ █  █
█   █ █████   █   ████  █   █ █   █ ███
█   █ █   █   █   █   █ █   █ █   █ █  █
████  █   █   █   ████   ███   ███  █   █
─────────────────────────────────────────
```

> Welcome to Daybook. I'll walk you through your work one area at a time: your projects, the
> people in them, the promises going both ways, the dates that matter, and how your days run.
> I'll listen, ask follow-up questions, and play each part back so you can correct it.
>
> We'll build the whole plan here first. Nothing goes into METIS until you've seen all of it and
> said you're ready. If you like, it can go in one project at a time. We can take more than one
> sitting, and I can keep the draft in your private Daybook folder between sessions.

**Plan first, always.** Don't move to the next area while the current one is still unclear,
and let the user go back to any area. Until the user approves the proposal, only look things
up in METIS: write nothing, and don't add people. Expect complex, overlapping projects. If the
interview spans sessions, offer to save the draft plan as `setup-draft.md` in the Daybook
folder, never in this repository.

## Steps

1. **Config.** Run `python3 automation/daybook/daybook.py close`. If it exits 2, there is no
   config yet:
   - Find the user's Person id with `python3 scripts/metis_api.py request GET /auth/whoami`.
   - Ask which organisation holds their work. Find it with
     `GET /holons?q=<name>&class=organisation`, or offer to create it with
     `POST /holons {"name": ...}`.
   - Find or create its Inbox quest: `POST /holons {"metis_class":"quest","parent_id":<org>,"name":"Inbox","step":"active"}`.
   - Run `init` with `{"holder_id", "inbox_quest_id", "person_id", "people_journey": "action-people"}`.
     Confirm the ids with the user before you create anything.
2. **Interview, one area at a time**, in plain conversation. Don't fire a questionnaire:
   1. Projects: name, the outcome it is for, where it stands, what's next.
   2. People: who is involved in each, who the core collaborators are, and which parts of each
      plan are someone else's to do (those actions are assigned to them, not the user).
   3. Promises: what they're waiting on from others (and since when), and what they promised others.
   4. Recurring work and anything due soon, with real dates only.
   5. Working pattern: hours, when energy is high or low, and the meetings that fill the day.
3. **Match people**: the name lookup first, then `GET /search?q=<name>&types=person` (see
   `AGENTS.md` → Finding a person). Flag any unsure match and ask, never guess. Add each
   confirmed person to the name lookup. If someone isn't in METIS, offer to add them: `POST /people`.
4. **Show one proposal table** before writing anything: quests (with outcomes), actions, and
   the people on each with their step, commitments, and waiting-ons with chase dates.
   Mark what goes to Inbox.
5. **On a yes, create the records.** Quests: `POST /holons` with `metis_class: "quest"` under the holder.
   Actions: `capture`, one call per action. Report every `duplicate` or `partial` result.
6. **Reconcile.** Walk the user's existing notebooks and lists item by item. Each live item
   should exist exactly once. Capture what's missing and note what's dead.
7. **Seed what you learned.** Show the working pattern (hours, high- and low-energy times,
   fixed meetings) as the new text of `learned/energy.md`, and on a yes save it with `rule`
   `{"name": "energy", "text": "..."}`. The morning triage reads its working hours from there.
   Tell the user the file in their Daybook folder is theirs to edit.

## Show the user

The proposal table, then a short summary: the quests created, the actions created, the people
linked, and what was left out and why.
