---
name: daybook-close
description: >
  Daybook day close: review what got done against the plan, draft updates for promises that
  slipped, take a short diary and energy and day rating, and record one to three learnings.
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
   Report `outreach_error` if present. For a carried-over Outreach entry, show its queue
   status if available. If it is missing from current open work, check the queue before
   proposing a new date.
2. **Updates on slipped promises.** For each commitment at risk, draft a two- or three-line
   update to each person in `promised_to`. Show the text and send only on a yes, through the Gmail connector if
   it's present. Otherwise give the user the text to send.
3. **Energy, rating and diary.** Ask in one question for energy 1–5, a day rating 1–5, and a
   line or two about how the day felt. Then:
   - `note` `{"section": "Energy", "lines": ["- close: 3"], "level": 3}`
   - `event` `{"kind": "day_rating", "level": 4}`
   - `note` `{"section": "Diary", "lines": ["..."]}`
4. **Learnings.** Propose one to three candidates from the metrics and the day, for example:
   - `estimate_ratio` above 1.3: "Blocks ran 1.4× the estimate. Plan fewer items."
   - a low `triage_agreement`: "You swapped most of the proposal. What did I miss?"
   - a pattern in the dropped reasons.

   Keep the ones the user agrees with or rewrites. Append each to `Learnings` with `note`, and
   log `event` `{"kind": "learning", "text": "..."}`. Don't change the `learned/` files on your
   own: the weekly review (`daybook-weekly`) weighs the week's learnings and proposes rule
   changes. If the user asks to make a learning a rule now, follow the learned-rules line in
   `rules.md` (`rule`, after showing the new text).
5. **Close** with a one-line summary of the day's progress (done count, and quests that moved).
