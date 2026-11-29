---
name: daybook-morning
description: >
  Daybook morning triage: propose what to work on today and what not, take the user's comments,
  save the plan, and put concentrated work blocks in the calendar, each linked to its METIS
  actions. Use when the user says "plan my day", "morning triage", "good morning, what's today",
  "what should I work on", or starts the day.
---

# Daybook morning triage

Read `../daybook-setup/references/rules.md` first.

## Steps

1. **Yesterday.** Read yesterday's day file in the Daybook folder (`days/<date>.md`), in
   particular `Learnings` and any unchecked `Plan` items.
2. **Free time.** Look for a calendar tool: in Claude, ToolSearch "calendar"; in Codex, any
   connected calendar tool. If there is one, read today's events and work out the free minutes
   inside the working hours from `learned/energy.md`. If there isn't, ask the user for their
   working window, and tell them this once: "Your calendar isn't connected, so the blocks
   will go in today's Daybook file only."
3. **Propose.** Run `propose --minutes <free minutes>`. Use `rules` from the output: if
   `how-i-choose` says something the default order doesn't, adjust the proposal and say why.
4. **Show three short lists:**
   - **Today:** each with its reason (`reason`: commitment due, due, commitment, chase,
     focus quest, other) and estimate.
   - **Not today:** the top few, with why.
   - **Also outstanding:** a count by quest.

   Say so if `over_capacity` (the commitments alone overfill the day) or `truncated` is true.
5. **Take comments.** The user may drop, add, reorder or reword. Ask for a reason when they
   drop something, in a few words. That is what Daybook learns from.
6. **Blocks.** Group today's actions into 60–120 minute blocks in free time, with deep work in
   high-energy hours, and show them. Agree them with the user before saving anything.
7. **Save the plan and the blocks.** Run `commit-plan`:
   ```json
   {"today": [ids in order], "not_today": [ids], "reasons": {"<id>": "why it was dropped"},
    "blocks": [{"start": "09:00", "end": "10:30", "action_ids": [..]}]}
   ```
   This writes Plan, Not today and Blocks into the day file. Running it again (a replan)
   replaces them and keeps ticked items ticked.
8. **Calendar.** If a calendar tool is connected, create one event per agreed block:
   - title `Focus: <first action>`, plus `(+n)` when the block has more;
   - description: one line per action with its METIS url.

   Never move, change or delete existing events.
9. **Close the turn** with: "Say **start** when you're ready." That hands over to `daybook-focus`.
