# Daybook morning triage

Read `automation/daybook/rules.md` first.

**Every reply shows the day dashboard** (`rules.md` → "The day dashboard"): end each reply with the current day plan page.

## Organizing mode: plan only, do no work

Triage is **organizing mode**. Its only output is a plan: the actions that need doing, captured
in METIS, put in order, estimated and placed in blocks. **Nothing on the plan gets done during
triage, however small, quick or tempting.** Everything the user dictates ("first send an update
to Pavel", "then process the Fathom", "we need to update Vladimir", "the script is broken") is
a **line on the plan**, not a task to begin.

**The only things you may do until the user says "start":**

| Allowed | How |
|---|---|
| Read to inform the plan | calendar, day files, `propose`, the update list, METIS lookups. Report in a line |
| Check meeting agendas | `meeting-agenda-check`, which only asks whether an agenda action is needed |
| Capture an action for something that needs doing | `daybook-capture`, after the user agrees the list |
| Order, estimate, drop, set the goal | `estimate`, `commit-plan`, `goal` |
| Apply overdue triage verdicts, on the user's word | `record` (done, waiting, retired), a date change, a hand-over |
| Make focus blocks | calendar events for agreed blocks only (step 8) |
| Show the plan | `daybook-dayplan`, as a preview until the plan is saved |

**Everything else is work, and waits for "start":** writing or editing code, scripts, skills
or docs in any repo; fixing a bug or a broken tool you hit along the way; drafting emails,
messages, agendas or documents; opening Gmail, Fathom or LinkedIn for anything but a read the
plan needs; invoking `daybook-update`, `action-start` or any other doing skill; changing METIS
records beyond capturing actions and applying triage verdicts.

When you notice something that needs doing, including a fix the agent itself could make in a
minute, **capture it as an action** (a tooling fix goes to the repo's quest, or the Inbox) and
put it on the plan or Not today. Then carry on organizing. After triage, a fix to this
repository's own skills or scripts needs no go-ahead (`AGENTS.md` → Fix it yourself). If a tool the plan depends on fails,
say so in one line and plan around it; don't debug it now.

Answer a dictated priority with the reshaped plan list: numbered, in their order, each with
its title, where it lives, an estimate and a one-line note on what it involves. Say which items
have no action yet; capture them once the user agrees the list.

### Red flags: you have started working

| Thought | Reality |
|---|---|
| "It's only a two-line fix" | Capture it. Triage has no small exceptions |
| "I'll draft it so it's ready" | Drafting is the work. It's an action on the plan |
| "Let me just check why this failed" | Debugging is work. One line, plan around it |
| "The user mentioned it, so they want it now" | Dictated means planned. Wait for "start" |
| "I'll improve the skill while I'm here" | Capture an action for it |

Work begins at step 10's hand-over to `daybook-focus`.

## The page goes with every step

**Morning always shows the view.** Every triage reply includes the current day plan page
(`daybook-dayplan`): render it, present it at the same path, and give the link in that reply.
No triage reply goes out without it, including the first one.

- **Open with it.** If today's day file already exists (a second triage, or a replan later in
  the day), show the saved page *before* anything else, then triage from it.
- **No day file yet:** say in a line that the dashboard comes with the proposal, read what
  you need (steps 1–3) without stopping to chat, and show the preview with the proposal in
  step 4.
- **"Show me my day" / "show me my dashboard" mid-triage** redraws the page as it stands, in
  whichever state applies below.

| Where triage is | What the page shows |
|---|---|
| Start, with a day file already saved | The saved day file |
| Proposal, comments, goal, blocks (steps 4–6) | A **preview** of the plan as it stands in this reply, including suggested blocks |
| Saved (steps 7–9) | The saved day file |
| An action captured, finished or dropped mid-triage | The page redrawn with that change, in whichever of the two states applies |

**Nothing drops off the page.** Every open action of the user's whose date has passed, and
every unchecked item on the last day plan that is still open in METIS, stays visible by name,
not just as a count: in a block, in today's list without a slot, or, once the user has moved it,
under Not today with its reason. This holds even when the proposal ranks it below the day's capacity. Say how far
over capacity the list is, and let the user choose what moves off. `propose` reads only the
user's own actions, so also check `GET /quests` for overdue actions on those quests that are
assigned to other people, and list them separately with their owner.

**A suggestion never moves anything.** Until the user says otherwise, every carried and overdue
item stays in `today`, in the preview as in the saved plan. Items over capacity go in `today`
without a slot, and your recommendation to defer them lives in the reply, not on the page.
`not_today` holds only what the user moved, plus entries with a future schedule or a non-pending
status. The page shows each action's current date in small letters, and colours only that line by
lateness: amber at 1–2 days, orange at 3–6, solid red from a week.

## Steps

1. **Yesterday.** Read yesterday's day file in the Daybook folder (`days/<date>.md`), in
   particular `Learnings` and any unchecked `Plan` items.
2. **Free time.** Look for the current client’s Google Calendar connector. If there is one, read today's events and work out the free minutes
   inside the working hours from `learned/energy.md`. If there is no calendar tool, tell the
   user once: "Your calendar isn't connected, so the blocks will go in today's Daybook file
   only." **Don't ask for a working window.** Talking to an agent counts as working: plan from
   now, and take the usual day length from past `activity --date <day>` results (`first`,
   `last`) or `learned/energy.md`. Ask only if neither has anything yet.

   **Agendas.** With the calendar connected, run `meeting-agenda-check` for **today and
   tomorrow**. It shows one table and asks "Are all of these agendas correct?"; on a no it
   captures one `Agenda: …` action per meeting the user names. Do it before `propose`, so
   those actions are in the proposal. An agenda action for a meeting today or tomorrow goes on
   today's plan (add it with its name in `names` if `propose` left it out). Don't write any
   agenda here: that is the action's work, after "start".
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
4. **Show the page and three short lists.** Suggest blocks (step 6 rules) and a goal (the top
   Today item), and draw them as a preview. Then list:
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
   **Overdue first.** Always include `overdue` from the `propose` output, every entry, whatever
   the capacity. State the count and how far the day is over capacity.
   **Triage the overdue.** Don't just list it: help the user decide. Show a numbered table:
   title, where it lives, days late, estimate, and **your recommended verdict** with a few words
   of why. Group related items (one promise, one person, one quest) and put promises and money
   first. Ask the user to confirm or change the verdicts by number, a manageable group at a
   time (about 8), until every entry has one:

   | Verdict | What to do on the user's word |
   |---|---|
   | Today | Keep it in `today`, in a block if it has one |
   | Not today | `not_today` with the reason. It stays overdue; its date does not move |
   | Done | `record` with outcome `done` and the user's words |
   | Waiting | `record` with outcome `waiting` and the chase date the user gives |
   | New date | Only a real new deadline or chase date the user gives (`lifecycle/update` with `follow_up_after` and a note) |
   | Hand over | Assign it to the person the user names (see rules: "Work that belongs to someone else") |
   | Drop | `record` with outcome `retired` and the reason |

   Recommend from evidence (the action's notes, its date, what it blocks). Say when you have
   none. After each group, refresh the page and show what is still undecided. A fact the user
   mentions in passing ("she paid") is a verdict: apply it to that action straight away.
   Before saving, `commit-plan` and the preview report overdue ids that are on neither list:
   `overdue_missing` must be empty.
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
9. **Show the saved page.** Redraw it from the day file (no `--preview`), and again after every
   later change to the plan (a replan, a block moved, an item dropped or done).
10. **Close the turn** with the saved page's link and: "Say **start** when you're ready, or
    **show me my day** any time for the dashboard." That hands over to `daybook-focus`.
