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
6. **Blocks.** Group today's actions into 60–120 minute blocks in free time, with deep work in
   high-energy hours, and show them. For scheduled Outreach, use the time in `scheduled_for`
   when placing the block. Agree them with the user before saving anything.
7. **Save the plan and the blocks.** Run `commit-plan`:
   ```json
   {"today": [ids in order], "not_today": [ids], "reasons": {"<id>": "why it was dropped"},
    "names": {"<id>": "name of an added item"},
    "blocks": [{"start": "09:00", "end": "10:30", "action_ids": [..], "event_id": "<if it has one>"}]}
   ```
   This writes Plan, Not today and Blocks into the day file. Running it again (a replan)
   replaces them and keeps ticked items ticked. Pass a block's `event_id` again when it is
   unchanged, so its calendar event is kept.
8. **Calendar.** If a calendar tool is connected, create one event per agreed block that has
   no `event_id` yet:
   - title `Focus: <first action>`, plus `(+n)` when the block has more;
   - description: one line per action with its METIS url.

   Then run `commit-plan` again with the same plan and each new block's `event_id`, so a
   replan knows which events are Daybook's. On a replan, `replaced_event_ids` lists the
   Daybook events whose blocks are gone: ask, then delete those. Never move, change or delete
   any other event.
9. **Close the turn** with: "Say **start** when you're ready." That hands over to `daybook-focus`.
