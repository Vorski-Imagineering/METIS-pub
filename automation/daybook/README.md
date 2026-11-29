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
| `daybook-setup` | "set me up" | An interview about your projects, people and promises. It creates them in METIS and reconciles them with your notebooks. |
| `daybook-capture` | "add this as an action" | One task, email or promise becomes an action linked to the right quest and people. An existing action is found instead of duplicated. |
| `daybook-morning` | "plan my day" | Proposes today and not today, takes your comments, saves the plan and adds focus blocks to the calendar. |
| `daybook-focus` | "start" | One action at a time. Say what happened and it records it, then moves on. |
| `daybook-close` | "close the day" | Done against planned, updates on promises that slipped, energy, a diary line, and one to three learnings. |
| `daybook-weekly` | "weekly review" | Once a week: the week's numbers and patterns, rule changes on your yes, next week's two or three focus quests, and optional drafts of updates to collaborators. |

Codex has the same six skills (`$daybook-setup` and so on), backed by the same files.

## How work is modelled in METIS

- **Projects** are Audax quests, held by your organisation. Loose items and early ideas go to an
  **Inbox** quest, and become a quest of their own when they grow.
- **An action** is named as its next step. It has a due date only when something outside you
  sets one: a deadline, or the date to chase a promise.
- **People on an action** are linked through the **Action People** journey, at one of three
  steps: *Involved*, *Waiting on them* (they promised you something), or *Promised to them*.
  The person needs no METIS login.
- **Markers** are info fields: `commitment` (Checkbox) and `source_link` (Link) on actions, and
  `focus` (Checkbox) on quests (two or three focus quests a week).

The METIS side was set up on 28 Nov 2026 and needs nothing more:

- the `action-people` journey, offered on the Action class;
- the info fields on the Action and Quest classes;
- the `GET /actions` filters `person`, `step`, `info_field` and `finished_since`
  ([#887](https://github.com/Vorski-Imagineering/METIS-pub/issues/887)).

## Your private Daybook folder

Personal material never goes in this repository. It lives in `$DAYBOOK_DIR`, which defaults to
`~/Documents/Daybook`:

| Path | What |
|---|---|
| `config.json` | Your holder organisation, Inbox quest, Person id and people journey |
| `days/YYYY-MM-DD.md` | The day: Plan, Not today, Blocks, Log, Energy, Review, Diary, Learnings |
| `days/YYYY-MM-DD.proposal.json` | The morning proposal, so later steps can name the items |
| `log/YYYY-MM-DD.jsonl` | One line per event: proposed, chosen, dropped, started, finished, and so on |
| `learned/*.md` | The rules Daybook has learned about how you work. Edit them freely. |

What it learns about other people stays here and never goes into METIS.

## Setup

1. METIS API access, as in [METIS API](../metis/README.md) (`.env` in the repo root).
2. Run the `daybook-setup` skill. It finds or creates your organisation and Inbox quest, then runs:
   ```bash
   python3 automation/daybook/daybook.py init <<'JSON'
   {"holder_id": 123, "inbox_quest_id": 124, "person_id": 52, "people_journey": "action-people"}
   JSON
   ```
3. Optional: connect Google Calendar (for focus blocks) and Gmail (for capture from email) as
   connectors in Claude. Without Calendar, the blocks go in the day file.

## The CLI

`python3 automation/daybook/daybook.py <command> [--date YYYY-MM-DD] [--minutes N]`. Every
command prints one JSON object. Commands marked with stdin read a JSON object from stdin.
Exit 2 means there is no config yet. `capture` is safe to retry with the same JSON: it finds the
action by its source link in any quest, or by its name in the same quest, and adds only what's
missing.

| Command | stdin example |
|---|---|
| `propose --minutes 300` | (none). Estimates come from the "N minutes per action, M minutes per chase" line in `learned/time.md`. |
| `commit-plan` | `{"today": [12, 15], "not_today": [9], "reasons": {"9": "blocked"}, "names": {"15": "Call Ana"}, "blocks": [{"start": "09:00", "end": "10:30", "action_ids": [12], "event_id": "abc123"}]}`. Returns `replaced_event_ids`: calendar events of blocks a replan removed. |
| `capture` | `{"name": "Mark: send the venue budget", "people": [{"person_id": 9, "step": "waiting-on-them"}], "waiting": true, "due": "2026-12-04"}` |
| `record` | `{"action_id": 12, "outcome": "done", "note": "Sent", "actual_min": 50, "estimate_min": 45}` (outcomes: `done`, `waiting`, `todo`, `retired`, `note`). Writes `- done (#12): name, note` to Log and, for `done`, ticks the plan line. |
| `next` | (none). The focus run's next planned item not yet settled today, with `done`, `left` and `planned`. A `note` doesn't settle an item. |
| `link` | `{"action_id": 12, "people": [{"person_id": 9, "step": "waiting-on-them"}]}` |
| `note` | `{"section": "Diary", "lines": ["Good focus in the morning."]}` |
| `event` | `{"kind": "day_rating", "level": 4}` |
| `close` | (none). Returns metrics, `done_today_ids`, `planned_not_done` and `chase_due`, each item with its name, url, `commitment`, `promised_to` and `waiting_on`. |
| `rule` | `{"name": "energy", "text": "# Energy\n\nWork 9–17, deep work before noon."}` (replaces one `learned/` file, on the user's yes) |
| `week` | (none). The seven days ending `--date` (default today): `week` totals and per-day `days` metrics, `dropped` with reasons, `replanned`, `learnings`, `done`, `quests` (focus, Inbox, done this week, open), `collaborators` (done together, promised, waiting on), and the current `rules`. Reads only. |
| `focus` | `{"set": [2273], "clear": [2280]}` (sets or clears `focus` on quests, on the user's yes; returns `set`, `cleared` and `errors`) |

Run the tests with `python3 -m unittest discover -s automation/daybook/tests`.
