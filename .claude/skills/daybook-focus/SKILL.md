---
name: daybook-focus
description: >
  Daybook focus run: show today's planned actions one at a time and record what the user says
  happened to each (done, waiting on someone, deferred, dropped, a note), then move to the next.
  Use when the user says "start", "next", "what's next", "let's go", "focus mode", or "I'm back".
---

# Daybook focus run

Read `../daybook-setup/references/rules.md` first.

## Steps

1. **Find the next item:** run `next`. It returns `next` (the first planned item not yet done,
   waiting, deferred or dropped today) with `done`, `left` and `planned`. If `planned` is 0,
   there is no plan yet: offer `daybook-morning`. If `next` is null, everything is settled:
   say so with the progress line.
2. **Show one action:** its name, any completion criteria beyond the title, quest, people and
   their steps, and METIS URL. Read `GET /holons/{action_id}` for the description when `next`
   does not include it. Open the URL in the browser if available. Keep it short, then ask what's
   happening.
3. **Log the start:** `event` `{"kind": "started", "action_id": <id>}`. Note the time.
4. **Map what the user says** to `record`:

   | They say | outcome | also |
   |---|---|---|
   | "done", "sent it" | `done` | `actual_min` = minutes since started. Ask a focused question if what the user reports leaves a material part of the agreed outcome unclear. |
   | "waiting on Ana", "asked Mark" | `waiting` | `due` = when to chase. If the person isn't linked yet, run `link` `{"action_id": 12, "people": [{"person_id": 9, "step": "waiting-on-them"}]}` |
   | "not today", "later" | `todo` | no date |
   | "drop it", "not doing this" | `retired` | |
   | anything else, progress | `note` | the item stays next: ask what's happening again |

   `{"action_id": 12, "outcome": "done", "note": "Sent to Ana", "actual_min": 50, "estimate_min": 45}`
5. **Don't edit the day file.** `record` writes the `Log` line and ticks the plan line itself
   when the outcome is `done` (`ticked` in its output).
6. **Next.** Run `next` again and show that item. Say how many are done out of how many
   planned (`done` / `planned`), as a short line of progress, never as pressure.
7. **New work mid-run** goes to `daybook-capture`. **"Stop" or "pause"** ends the run with
   the progress line.
