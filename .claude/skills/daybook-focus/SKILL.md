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

1. **Open today's plan:** the `Plan` section of `days/<today>.md` in the Daybook folder. The
   next item is the first unchecked `- [ ]` line not yet recorded in `Log`. If there is no
   plan yet, offer `daybook-morning`.
2. **Show one action:** its name, quest, people and their steps, source, and METIS url. Open
   the url in the browser if one is available. Keep it short, then ask what's happening.
3. **Log the start:** `event` `{"kind": "started", "action_id": <id>}`. Note the time.
4. **Map what the user says** to `record`:

   | They say | outcome | also |
   |---|---|---|
   | "done", "sent it" | `done` | `actual_min` = minutes since started |
   | "waiting on Ana", "asked Mark" | `waiting` | `due` = when to chase. If the person isn't linked yet, run `link` `{"action_id": 12, "people": [{"person_id": 9, "step": "waiting-on-them"}]}` |
   | "not today", "later" | `todo` | no date |
   | "drop it", "not doing this" | `retired` | |
   | anything else, progress | `note` | |

   `{"action_id": 12, "outcome": "done", "note": "Sent to Ana", "actual_min": 50, "estimate_min": 45}`
5. **Tick it.** Change the item's `- [ ]` to `- [x]` in the day file when it's done.
6. **Next.** Show the next item. Say how many are done out of how many planned, as a short
   line of progress, never as pressure.
7. **New work mid-run** goes to `daybook-capture`. **"Stop" or "pause"** ends the run with
   the progress line.
