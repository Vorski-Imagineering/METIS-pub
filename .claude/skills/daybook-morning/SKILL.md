---
name: daybook-morning
description: >
  Daybook morning triage: propose what to work on today and what not, take the user's comments,
  save the plan, and put concentrated work blocks in the calendar for Audax and Outreach.
  Use when the user says "plan my day", "morning triage", "good morning, what's today",
  "what should I work on", or starts the day.
---

# Daybook morning triage

Read `../daybook-setup/references/rules.md` first.

## Organizing mode: plan only, do no work

Triage is **organizing mode**. Everything the user dictates ("first send an update to Pavel",
"then process the Fathom", "we need to update Vladimir") is a **line on the plan**, with an
order and an estimate, not a task to begin. Until the user says **start**:

- Don't invoke another skill (`daybook-update`, `daybook-capture` for drafting, `metis`
  lookups beyond what the plan needs) and don't draft emails or messages, open Gmail, pull
  Fathom transcripts or file actions from meeting notes.
- Answer a dictated priority with the reshaped plan list: numbered, in their order, each with
  the action id (or "not in METIS yet"), an estimate, and a one-line note on what it involves.
  Say which items have no action yet; capture them only after the user agrees the list.
- Read-only checks are fine (calendar, the CLI's `propose`, the update list) when they change
  the plan, such as "does a draft already exist". Report them in a line.
- Calendar changes only when the user asks for them in words.

Work begins at step 10's hand-over to `daybook-focus`.

## Steps

1. **Yesterday.** Read yesterday's day file in the Daybook folder (`days/<date>.md`), in
   particular `Learnings` and any unchecked `Plan` items.
2. **Free time.** Look for a calendar tool: in Claude, ToolSearch "calendar"; in Codex, any
   connected calendar tool. If there is one, read today's events and work out the free minutes
   inside the working hours from `learned/energy.md`. If there is no calendar tool, tell the
   user once: "Your calendar isn't connected, so the blocks will go in today's Daybook file
   only." **Don't ask for a working window.** Talking to an agent counts as working: plan from
   now, and take the usual day length from past `activity --date <day>` results (`first`,
   `last`) or `learned/energy.md`. Ask only if neither has anything yet.
3. **Propose.** Run `propose --minutes <free minutes>`. Use `rules` from the output: if
   `how-i-choose` says something the default order doesn't, adjust the proposal and say why.
   When reading the CLI through a tool with an output limit, parse its JSON before printing it.
   Keep the proposal metadata and today's actions, then summarize the deferred Outreach queue
   by status and keep actionable deadlines visible. The full queue can obscure the totals and
   capacity flags when the tool truncates its output.
   An action's own estimate in `estimates.md` wins; the rest come from the line in
   `learned/time.md` (`estimates` in the output). If `estimates.defaulted` names one, that
   file's line wasn't readable, so say the default was used. When the user gives a time for an
   item ("I need 2 hours for that"), save it with `estimate`
   `{"set": [{"action_id": 12, "minutes": 120, "name": "..."}]}` and run `propose` again.
4. **Show three short lists:**
   - **Today:** each with its reason (`reason`: commitment due, due, commitment, chase,
     focus quest, other) and estimate.
   - **Not today:** the top few, with why.
   - **Also outstanding:** a count by quest and the Outreach queue count.

   Include Outreach in the same Today and Not today lists. Keep future-scheduled entries and
   entries under a non-pending status out of the automatic plan. Use their schedule or queue
   status as the reason. If `outreach_error` is set, report that the queue could not be read.

   Say so if `over_capacity` (the commitments alone overfill the day) or `truncated` is true.
   Name the week's focus quests from `focus.quests`. If `focus.carried` is true, they come from
   an earlier week (`focus.from_week`): say so, and suggest a weekly review if it's been a while.
   If there are none, say that no focus is set.
5. **Take comments.** The user may drop, add, reorder or reword. Ask for a reason when they
   drop something, in a few words. That is what Daybook learns from. An added item needs an
   action id: capture it first (`daybook-capture`) if it isn't in METIS, and pass its name in
   `names`, because only proposed items are named automatically.
   **One goal.** Ask once, in a line: "What's the one goal for today?" (offer the top Today item
   as a suggestion). Save the answer with `echo '{"goal":"..."}' | python3 automation/daybook/daybook.py goal`
   (`""` clears it). The day plan page shows it at the top. A goal the user gave earlier today
   stays unless they change it.
6. **Blocks.** Group today's actions into 60–120 minute blocks in free time, with deep work in
   high-energy hours, and show them. For scheduled Outreach, use the time in `scheduled_for`
   when placing the block. Agree them with the user before saving anything.
7. **Save the plan and the blocks.** Run `commit-plan`:
   ```json
   {"today": [ids in order], "not_today": [ids], "reasons": {"<id>": "why it was dropped"},
    "names": {"<id>": "name of an added item"},
    "blocks": [{"start": "09:00", "end": "10:30", "action_ids": [..], "event_id": "<if it has one>"}]}
   ```
   **Pass `names` for every action that was not in the latest `propose` output, on every
   run**, not just the first: a later `commit-plan` without them writes those plan lines and
   log entries as just "action". Also pass each existing block's `event_id` again, and
   re-read the day file first, since another session may have changed the plan or the blocks.
   This writes Plan, Not today and Blocks into the day file. Running it again (a replan)
   **replaces the whole plan**: any id you leave out is gone from the day file and the plan
   page. It keeps ticked items ticked. Pass a block's `event_id` again when it is unchanged,
   so its calendar event is kept.

   **Never build `today` from what was just discussed.** Start from the ids in the day file's
   current `Plan` (read it first), apply only the changes the user asked for (add, reorder,
   drop with a reason), and send the full result. An item leaves the plan only when the user
   says so. After every `commit-plan`, **check the sync**: read the day file's Plan back and
   compare it with the plan you meant to save and with METIS (`propose`: every open action
   that was in the plan is still open there, none missing). Report the check in a line: "Plan:
   N items, matches METIS" or name the difference. When the user adds an item, say the plan
   now has N items.
8. **Calendar.** If a calendar tool is connected, create one event per agreed block that has
   no `event_id` yet:
   - title `Focus: <first action>`, plus `(+n)` when the block has more;
   - description: one line per action with its METIS url;
   - **colour: Tangerine, `colorId: "6"`**, so Daybook's blocks stand out from the user's own
     events (see `rules.md` → Calendar colour). Set it on `create_event`, and on any Daybook
     event you update.

   Then run `commit-plan` again with the same plan and each new block's `event_id`, so a
   replan knows which events are Daybook's. On a replan, `replaced_event_ids` lists the
   Daybook events whose blocks are gone: ask, then delete those. Never move, change or delete
   any other event.
9. **Show the plan page.** Invoke `daybook-dayplan` so the user and you look at the same view
   of the day, and republish it after every later change to the plan (a replan, a block moved,
   an item dropped or done), not only the first time.
10. **Close the turn** with: "Say **start** when you're ready." That hands over to `daybook-focus`.
