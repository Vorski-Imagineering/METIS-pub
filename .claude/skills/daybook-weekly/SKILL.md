---
name: daybook-weekly
description: >
  Daybook weekly review: look back over the last seven days, turn the week's learnings into
  changes to the learned/ rules, choose next week's two or three focus quests, and optionally
  draft updates for core collaborators. Use when the user says "weekly review", "review my
  week", "how did my week go", "plan next week", "pick my focus quests", "update my rules", or
  "draft my weekly updates".
---

# Daybook weekly review

Read `../daybook-setup/references/rules.md` first. This review is where learnings become
rules and where focus is chosen. It takes about 20 minutes, once a week.

It changes four kinds of things, each only on a yes: `learned/` files (`rule`), the week's
focus quests in the private `weeks/` file (`focus`), agenda actions for next week's meetings
(`meeting-agenda-check`), and messages to people (drafts only). Don't run `propose` or `close` here:
they belong to the day and would skew its numbers.

## Steps

1. **Read the week.** Run `week`. It covers the seven days ending today, or ending `--date`
   when the user reviews an earlier week. It only reads. Don't open the log or day files
   yourself: everything is in the output.
   - **Done first:** `week.done` and the `done` list, grouped by `quest_name`, including
     Outreach. Show outstanding Outreach by `outreach_open_by_status`.
   - **Numbers:** `hit_rate`, `triage_agreement`, `estimate_ratio` (over `timed` actions), `energy_mean`,
     `day_rating_mean` (over `days_rated` days), then one line per day in `days` where
     `logged` is true. A `null` ratio means there wasn't enough data: say so, don't guess.
   - **Patterns:** the top `dropped_reasons`, `replanned` (planned on two or more days), and
     the day files' `learnings`.

   Say so if `truncated.done` is true (the done count may be short) or `malformed_log_lines`
   is above 0. If no day was logged, say Daybook has no week to learn from yet, and go to step 3.
   Report `outreach_error` if present.
2. **Propose rule changes.** From the patterns, propose at most three changes, each to one of
   `how-i-choose`, `time`, `energy`, `sweeps` or `promises`. For each one show:
   - the evidence in one line, with numbers and dates: "Estimates ran 1.4× over 9 timed
     actions, on 4 of 5 days";
   - the file's **full new text**, built from its current text in `rules`.

   A good change rests on the week, not on one day: a pattern on two or more days, or a ratio
   over several items. Where the evidence is thin, say so and suggest waiting a week.

   Some rules are read by code, so keep their shape:
   - `time`: keep the line `Default estimate: N minutes per action, M minutes per chase.`
     Change only the two numbers. The morning proposal reads them from that wording.
   - `how-i-choose`: keep it a numbered order of what comes first.

   On a yes for a file, run `rule` `{"name": "time", "text": "<full new text>"}`. If the user
   rewrites it, save their version. On a no, change nothing. Save each file on its own yes:
   one yes doesn't cover the others.
3. **Choose next week's focus.** Show `quests`: the current focus quests first (`focus: true`),
   then the others, each with `done_this_week`, `open_mine` and `last_moved`. Propose two or
   three focus quests for next week, with one line of why for each: commitments in it, what
   moved, what stalled. Never propose the Inbox (`inbox: true`). If the user names a quest not
   listed, find its id with `python3 scripts/metis_api.py request GET /quests`.

   Show the change as lines: which quests gain focus and which lose it. On a yes, run `focus`
   with `--date` set to the **Monday of the week being planned** (focus carries on from week
   to week until changed), e.g. `focus --date 2026-12-07` with
   `{"set": [{"quest_id": 2273, "name": "Closed Beta"}], "clear": [2280]}`. Report `week`,
   `added`, `cleared` and the resulting `quests`.
4. **Next week's meeting agendas.** Run `meeting-agenda-check` for **Monday to Sunday of the
   week being planned** (the same Monday as `focus --date`). It shows one table of next week's
   meetings and asks "Are all of these agendas correct?"; on a no it captures one `Agenda: …`
   action per meeting the user names, due on the meeting's date. Only decide which actions are
   needed: don't write or edit any agenda in the review. If the calendar isn't connected, say
   so in a line and go on.
5. **Collaborator updates (optional).** Ask whether to draft this week's updates. If yes, take
   the people in `collaborators` that the user picks, and draft each with the
   `daybook-update` skill (it covers their whole quests and records when the update is sent).
   Without it, use the lists below. By default, suggest the people with
   something in `done_this_week` or `promised_to_them`. For each person, draft three to five
   lines:
   - what moved together this week (`done_this_week`);
   - what the user is doing for them, with dates (`promised_to_them`);
   - what the user is waiting on from them, and when they'll check in (`waiting_on_them`);
   - the next step.

   Write in the user's voice. Keep out energy, diary and any judgement about the person. Show
   each text. On a yes for that text, create a draft through the Gmail connector if it's
   present, and say the draft is waiting in Gmail. Otherwise give the text to copy. Never send
   unless the user says to send that specific text.
6. **Close.** Write the review into today's day file with `note`
   `{"section": "Review", "lines": ["- Week to <end>: <done> done, hit rate <n>%. Focus: A, B. Rules changed: time. Agenda actions: 2."]}`.
   End with one line on what the week moved and what next week is for.

## Common mistakes

| Mistake | Instead |
|---|---|
| Reading `log/*.jsonl` or `days/*.md` by hand | Run `week`: it has the metrics, reasons, learnings and diary |
| Showing only the changed lines of a rule | Show the file's full new text: `rule` replaces the whole file |
| Rewording the `time` estimate line | Change only its two numbers |
| Setting focus as a METIS field or with a raw API call | Run `focus`: focus is the user's own marker and lives in `weeks/` |
| Proposing focus from quest names alone | Use `done_this_week`, `open_mine` and commitments as the evidence |
| Sending an update after a general yes to "draft updates" | Each text needs its own yes, and a draft is not a send |
