---
name: daybook-close
description: >
  Daybook day close: review what got done against the plan, bring Google Calendar to what
  actually happened, draft updates for promises that slipped, take a short diary and energy and day rating, and record one to three learnings.
  Use when the user says "close the day", "end of day", "wrap up my day", "day review",
  "how did today go", or "I'm done for today".
---

# Daybook day close

Read `../daybook-setup/references/rules.md` first.

## Steps

1. **Review.** Run `close`, then read `days/<today>.md`. Don't run `propose` here: it would
   overwrite the morning's proposal and skew the metrics. Show:
   - **Done:** planned and done, then the unplanned wins (`done_today_ids` not in the plan).
     Lead with these. Use `outreach_done_today` for the Outreach names and queue links.
   - **Carried over:** `planned_not_done` (each has `name`, `quest_name`, `url`), each with one
     line on what happens next (tomorrow, a date, or drop).
   - **At risk:** items in `planned_not_done` with `commitment: true` (`promised_to` names the
     people), and every item in `chase_due` (`waiting_on` names who to chase).
   - **Time ledger.** For every done item, planned and unplanned, show the minutes it took
     (`log/<date>.jsonl`: `finished` with `actual_min`, a `time_estimated` figure marked `~`)
     next to its estimate, and say plainly which have no time recorded. Then compare the sum with
     `activity.working_min`: the gap is work that no action accounts for (tool building,
     conversations, work with no METIS action). Name that gap, and offer to capture or log the
     big pieces. Planned and unplanned work get the same ledger, so the day shows how much
     time went to what the plan didn't expect.
   Report `outreach_error` if present. For a carried-over Outreach entry, show its queue
   status if available. If it is missing from current open work, check the queue before
   proposing a new date.
2. **Updates on slipped promises.** For each commitment at risk, draft a two- or three-line
   update to each person in `promised_to`. Show the text and send only on a yes, through the Gmail connector if
   it's present. Otherwise give the user the text to send.
3. **Bring Google Calendar to what actually happened.** The morning's Focus blocks are a plan;
   by evening Google Calendar no longer matches the day. Read today's events with the Google
   Calendar connector (connector first, per `CLAUDE.md` → Browser automation), and make the
   changes there. For each of the
   Daybook's own events (title `Focus: …`, ids in the `Blocks` lines of the day file), compare
   it with what really happened. Take the real times from the day's event log
   (`log/<date>.jsonl`: `started` and `finished` with `ts`, `actual_min`, `wall_min`), the
   `Log` lines, and `activity --date <today>` spans; where those are missing, ask the user the
   start and end in one question rather than guessing. Then propose, as one short list:
   - **Moved or resized:** the block ran 18:45–20:10, not 18:30–20:30.
   - **Removed:** a block whose work didn't happen (the items are carried over).
   - **Added:** work done that had no block (an unplanned win), as `Done: <action>`.
   - **Renamed:** `Focus: …` → `Done: …` for blocks that finished, so the calendar reads as a
     record. Put one line per action with its METIS url in the description, plus minutes taken.

   Every event you add, rename or move stays Tangerine (`colorId: "6"`, see `rules.md` →
   Calendar colour), so the Daybook's record is visibly separate from the user's own events.

   Show the list and change the calendar only on the user's yes. Change only Daybook's own
   events. A meeting that was moved, cancelled or ran long is the user's event: mention it and
   ask, never edit it on your own. Afterwards run `commit-plan` again so the `Blocks` lines
   carry the real times and event ids, and refresh the day plan page (`daybook-dayplan`).
4. **Energy, rating and diary.** Ask in one question for energy 1–5, a day rating 1–5, and a
   line or two about how the day felt. Then:
   - `note` `{"section": "Energy", "lines": ["- close: 3"], "level": 3}`
   - `event` `{"kind": "day_rating", "level": 4}`
   - `note` `{"section": "Diary", "lines": ["..."]}`
5. **Learnings.** Propose one to three candidates from the metrics and the day, for example:
   - `estimate_ratio` above 1.3: "Blocks ran 1.4× the estimate. Plan fewer items."
   - a low `triage_agreement`: "You swapped most of the proposal. What did I miss?"
   - a pattern in the dropped reasons.

   Keep the ones the user agrees with or rewrites. Append each to `Learnings` with `note`, and
   log `event` `{"kind": "learning", "text": "..."}`. Don't change the `learned/` files on your
   own: the weekly review (`daybook-weekly`) weighs the week's learnings and proposes rule
   changes. If the user asks to make a learning a rule now, follow the learned-rules line in
   `rules.md` (`rule`, after showing the new text).
6. **Close** with a one-line summary of the day's progress (done count, and quests that moved).
