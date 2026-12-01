# Daybook

Daybook is a personal work agent built on METIS. You talk to Claude or Codex. The agent plans
your day, records what happens, and keeps track of promises in both directions. METIS holds the
record and shows the dashboards. Its first job is motivation: each day should end with progress
you can see.

```
You ⇄ Claude / Codex ── daybook skills ── daybook.py ─┬─ METIS (/api/v1/)
                                                      ├─ Google Calendar (connector, optional)
                                                      └─ your private Daybook folder
```

For a plain-language guide to using it, see the [Daybook manual](manual/README.md).

## The daily rhythm

| Skill | Say | What happens |
|---|---|---|
| `daybook-setup` | "set me up" | Sets up Daybook, then runs the `metis-plan` workshop over all your work: overview, one quest at a time, then people, in a live plan file. It writes the plan to METIS on your yes. |
| `daybook-capture` | "add this as an action" | One task, email or promise becomes an action linked to the right quest and people. An existing action is found instead of duplicated. |
| `daybook-morning` | "plan my day" | Checks today's and tomorrow's meeting agendas, proposes today and not today, takes your comments, saves the plan and adds focus blocks to the calendar. Organizing only: no work until you say "start". |
| `daybook-focus` | "start" | One action at a time. Say what happened and it records it, then moves on. |
| `action-start` | "start <action>" | Opens a work session on one action: moves it to In progress in METIS with a `Started:` note, logs the start, shows what done means, and proposes how the agent can help. |
| `action-done` | "action done" | Closes the work session: writes what was done on the action, records done / paused / waiting / dropped with the minutes, saves documents and pushes each touched repo, captures learnings, re-plans the rest of the day. |
| `daybook-close` | "close the day" | Done against planned, updates on promises that slipped, energy, a diary line, and one to three learnings. |
| `daybook-update` | "update Pavel" | One email to one collaborator: what moved since their last update, what you're working on for them, what you promised them and what you're waiting on from them. Gmail draft first; sent only when you say so. |
| `meeting-agenda-check` | "check my agendas" | Shows the meetings in a date range and whether each has an agenda, asks if they're all correct, and on a no captures one action per meeting to prepare its agenda. Used by morning and weekly. |
| `daybook-weekly` | "weekly review" | Once a week: the week's numbers and patterns, rule changes on your yes, next week's two or three focus quests, an agenda check of next week's meetings, and optional drafts of updates to collaborators. |

Codex has the same skills (`$daybook-setup` and so on), backed by the same files.

## How work is modelled in METIS

- **Projects** are Audax quests, held by your organisation. Loose items and early ideas go to an
  **Inbox** quest, and become a quest of their own when they grow.
- **An action** is named as its next step. It has a due date only when something outside you
  sets one: a deadline, or the date to chase a promise.
- **Outreach** comes from the signed-in actor's queue. Pending entries scheduled for today or
  earlier, and unscheduled pending entries, can go into today's plan. Future and other open
  entries appear under Not today with their schedule or status. Daybook counts completed entries
  in the daily and weekly reviews using their local completion date. Use
  [METIS Outreach](https://app.the-gathering.earth/all/outreach/) to run, reschedule or cancel entries.
- **People on an action** are linked through the **Action People** journey, at one of three
  steps: *Involved*, *Waiting on them* (they promised you something), or *Promised to them*.
  The person needs no METIS login.
- **People on a quest or mission** are its collaborators, linked through the **Collaborators**
  journey (one step, *Collaborator*): the people the work is for or done with, all at the
  same level. An update to someone covers every quest and mission they are on, plus any
  action linked to them.
- **Focus and commitments are yours, not the work's.** An action can be handed to someone
  else, and a quest is shared by its team, so "this is my focus" and "I promised this" live in
  your private folder, not on the METIS records: `weeks/YYYY-Www.md` lists the week's two or
  three focus quests, and `commitments.md` lists the actions you promised someone.
- **Where an action came from** is a `source_link` info field (Link) on actions, so capture
  never adds the same email twice.

The METIS side was set up on 28 Nov 2026 and needs nothing more:

- the `action-people` journey, offered on the Action class;
- the `source_link` info field on the Action class (the `commitment` and `focus` fields set up
  on 28 Nov were removed on 29 Nov, when those markers moved to the private folder);
- the `collaborators` journey (step `collaborator`), offered on the Quest and Mission classes
  (29 Nov 2026);
- the `GET /actions` filters `person`, `step`, `info_field` and `finished_since`
  ([#887](https://github.com/Vorski-Imagineering/METIS-pub/issues/887)).

## Your private Daybook folder

Personal material never goes in this repository. It lives in `$DAYBOOK_DIR`, which defaults to
`~/Documents/Daybook`:

| Path | What |
|---|---|
| `config.json` | Your holder organisation, Inbox quest, Person id and people journey |
| `days/YYYY-MM-DD.md` | The day: Goal, Plan, Not today, Blocks, Log, Energy, Review, Diary, Learnings |
| `days/YYYY-MM-DD.proposal.json` | The morning proposal, so later steps can name the items |
| `log/YYYY-MM-DD.jsonl` | One line per event: proposed, chosen, dropped, started, finished, and so on |
| `learned/*.md` | The rules Daybook has learned about how you work. Edit them freely. |
| `weeks/YYYY-Www.md` | The week's focus quests, one `- Name (#quest id)` line each. A week with no file uses the latest earlier one. |
| `commitments.md` | Your open promises, one `- Name (#action id): to Ana, since …` line each. Edit freely; keep the `(#id)` tag. |
| `collaborators/list.md` | The people you send, or consider sending, regular updates: name and METIS id. A round of updates proposes all of them; you say who to skip. |
| `collaborators/<name>-<id>.md` | How to write to each collaborator: tone, opening, sign-off and notes. `daybook-update` reads it before drafting and adds what you correct. |
| `updates.md` | When each collaborator last got an update, one `- Name (#person id): 2026-11-29` line each. The next update starts from that date. |
| `estimates.md` | Your own time estimates, one `- Name (#action id): 120 min` line each. The day plan uses them instead of the default in `learned/time.md`. Edit freely; keep the `(#id)` tag and the minutes. |
| `activity/YYYY-MM-DD.jsonl` | One line per prompt you send to an agent (time, agent, session, project folder; never the text), written by `activity_hook.py`. Talking to an agent counts as working. |

What it learns about other people stays here and never goes into METIS.

## Setup

1. METIS API access, as in [METIS API](../metis/README.md) (`.env` in the repo root).
2. Run the `daybook-setup` skill. It finds or creates your organisation and Inbox quest, then runs:
   ```bash
   python3 automation/daybook/daybook.py init <<'JSON'
   {"holder_id": 123, "inbox_quest_id": 124, "person_id": 52, "people_journey": "action-people"}
   JSON
   ```
3. Activity hook: add `python3 <repo>/automation/daybook/activity_hook.py claude` as a `UserPromptSubmit` hook in `~/.claude/settings.json` (and `... codex` in `~/.codex/hooks.json`). Each prompt you send is logged as working time; nothing you type is stored.
4. Optional: connect Google Calendar (for focus blocks) and Gmail (for capture from email) as
   connectors in Claude. Without Calendar, the blocks go in the day file.

## The CLI

`python3 automation/daybook/daybook.py <command> [--date YYYY-MM-DD] [--minutes N]`. Every
command prints one JSON object. Commands marked with stdin read a JSON object from stdin.
Exit 2 means there is no config yet. `capture` is safe to retry with the same JSON: it finds the
action by its source link in any quest, or by its name in the same quest, and adds only what's
missing.

Keep the `outreach:<id>` string returned by the CLI when passing Outreach entries to
`commit-plan`, `event`, `estimate`, or `record`. Outreach `todo` and `note` outcomes are
local to Daybook. `done` and `retired` check for a completed or cancelled queue entry,
respectively. The reviews include `outreach_error` if the account lacks Outreach access.

| Command | stdin example |
|---|---|
| `propose --minutes 300` | (none). An action listed in `estimates.md` uses its own minutes; the rest use the "N minutes per action, M minutes per chase" line in `learned/time.md`. `estimates.per_action` counts the own estimates. |
| `commit-plan` | `{"today": [12, 15], "not_today": [9], "reasons": {"9": "blocked"}, "names": {"15": "Call Ana"}, "blocks": [{"start": "09:00", "end": "10:30", "action_ids": [12], "event_id": "abc123"}]}`. Returns `replaced_event_ids`: calendar events of blocks a replan removed. |
| `capture` | `{"name": "Mark: send the venue budget", "people": [{"person_id": 9, "step": "waiting-on-them"}], "waiting": true, "due": "2026-12-04"}`. With `"commitment": true, "promised_to": "Ana"` the action is also added to `commitments.md`. With `"responsible_person_id": 773` it is that person's action (they need a METIS login), not the user's. |
| `record` | `{"action_id": 12, "outcome": "done", "note": "Sent", "actual_min": 50, "estimate_min": 45}` (outcomes: `done`, `waiting`, `todo`, `paused`, `retired`, `note`; also `wall_min` and `help`). `paused` ends a work session on an unfinished action: back to To do in METIS, a `paused` event with the minutes, and the item stays in today's plan. Writes `- done (#12): name, note` to Log and, for `done`, ticks the plan line. |
| `next` | (none). The focus run's next planned item not yet settled today, with `done`, `left` and `planned`. A `note` doesn't settle an item. |
| `start` | `{"action_id": 12, "intent": "outline first", "session_id": "...", "agent": "claude", "cwd": "/repo"}`. Moves the action to In progress with `Started: <intent>` (note only if already In progress; note only, `moved: false` and `move_error`, if METIS refuses the move), logs `started` with the block and estimate, and returns the brief: `where` (organisation › quest › mission), `people`, `notes`, `done_when`, `due`, `planned`, `block`, `commitment`. Refuses Outreach items. |
| `current` | `{"session_id": "..."}` or `{"cwd": "/repo"}`. The open work session (a `started` event with no end since): `action_id`, `wall_min`, `active_min` (silences over 30 minutes left out), `earlier_min` (paused sessions in the last 14 days), `sessions`, `estimate_min`. |
| `left` | (none). Today's planned items not yet settled, each with `estimate_min`, `spent_min` and `remaining_min`; `left_min`, `unestimated`, and the blocks still ahead with their `event_id`. |
| `link` | `{"action_id": 12, "people": [{"person_id": 9, "step": "waiting-on-them"}]}` |
| `note` | `{"section": "Diary", "lines": ["Good focus in the morning."]}` |
| `event` | `{"kind": "day_rating", "level": 4}` |
| `close` | (none). Returns metrics, `done_today_ids`, `planned_not_done` and `chase_due`, each item with its name, url, `commitment`, `promised_to` and `waiting_on`. |
| `rule` | `{"name": "energy", "text": "# Energy\n\nWork 9–17, deep work before noon."}` (replaces one `learned/` file, on the user's yes) |
| `week` | (none). The seven days ending `--date` (default today): `week` totals and per-day `days` metrics, `dropped` with reasons, `replanned`, `learnings`, `done`, `quests` (focus, Inbox, done this week, open), `collaborators` (done together, promised, waiting on), and the current `rules`. Reads only. |
| `focus --date 2026-12-07` | `{"set": [{"quest_id": 2273, "name": "Closed Beta"}], "clear": [2280]}` (sets the focus quests of the week of `--date` in `weeks/`, starting from the focus in force, on the user's yes; returns `week`, `quests`, `added` and `cleared`) |
| `commitment` | `{"set": [{"action_id": 12, "name": "Send Ana the contract", "to": "Ana"}], "clear": [15]}` (adds or clears commitments in `commitments.md`; `record` with `done` or `retired` clears one by itself) |
| `estimate` | `{"set": [{"action_id": 12, "minutes": 120, "name": "Build the Salon app"}], "clear": [15]}` (sets or clears an action's own estimate in `estimates.md`; `record` with `done` or `retired` clears it, and the log keeps the number) |
| `collaborators` | `{"holon_id": 2336, "add": [640]}` (links people to a quest or mission as collaborators) |
| `update` | `{"person_id": 640}` (optional `"since": "2026-11-01"`). Everything shared with that person since their last update in `updates.md`, or the last 14 days for a first one: `person` (name, email), `quests` with `done_since` and `open`, `promised_to_them`, `waiting_on_them`, and linked actions outside their quests. Reads only. |
| `update-sent` | `{"person_id": 640, "name": "Pavel Luksha"}` (records in `updates.md` that the person got an update on `--date`; run it only once the email is sent) |
| `activity --date 2026-11-29` | (none). When you worked: `first`, `last`, `prompts`, `spans` (a silence over 30 minutes ends one) and `working_min`. `close` includes the same as `activity`. |

Run the tests with `python3 -m unittest discover -s automation/daybook/tests`.
