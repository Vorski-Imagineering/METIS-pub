---
name: action-done
description: >
  End a work session on one Daybook action: write what was done on the action in METIS, record
  where it stands (done, paused, waiting, dropped) with the minutes spent, save the session's
  learnings, capture follow-on work as new actions, re-plan the rest of the day, and close the
  session. Use when the user says "action done", "done", "I'm
  stopping", "wrap this action", "finish this session", or after `action-start` when the work ends.
---

# Action done

Read `../daybook-setup/references/rules.md` first. This closes the **work session** that
`action-start` opened. The action itself may go on. It is a fast `wrap-up` scoped to this
action, and its most important part is the learning loop: every session should leave Daybook
better at planning and the skills better at helping.

**Action-done records; it does not work.** It does three things: records where the action
stands, saves what was learned, and captures every piece of follow-on work as a new action
(`daybook-capture`). Setting up a repo, processing a meeting, finishing a draft, fixing a file:
each becomes an action with a clear title and, if the user names one, a date. None of it is done
inside action-done.

**One question per message.** A bare "yes" must never have to be guessed against several open
questions, and the outcome question must never be buried. Ask them in the order below.

## Steps

1. **Find the session.**

   ```bash
   python3 automation/daybook/daybook.py current <<'JSON'
   {"session_id": "${CLAUDE_SESSION_ID}", "cwd": "<same working folder action-start used>"}
   JSON
   ```

   Leave `session_id` out if it is a literal placeholder. It returns the action, `wall_min`,
   `active_min` (silences over 30 minutes left out), `earlier_min` (earlier sessions),
   `sessions`, `estimate_min`. If it errors (no open start), ask which action this was, by
   title, and work from `GET /holons/{id}` without minutes.

2. **Where it stands: the one question.** Review the conversation and the action's work log.
   Draft a concise account of everything done for the action, including what was produced, sent
   or decided. Inventory every artifact created or materially updated and give each its own
   verified, durable URL where available. Then ask,
   naming the action's title: finished, not finished (stopping for now), waiting on someone, or
   not doing it. Show the draft note with the question so the user can correct it in the same
   answer.

3. **Record it.** `actual_min` is this session's `active_min`; for `done`, add `earlier_min`
   so the estimate is judged on the whole action. Pass `wall_min` and `help` (the offer taken
   in `action-start`).
   If the current client did not log its prompts, `active_min` may count activity from another
   client. Record `wall_min`, leave `actual_min` unset, and report that active time was unavailable.

   | Answer | outcome | Stage | Also |
   |---|---|---|---|
   | Finished | `done` | Done | `actual_min` = `active_min` + `earlier_min` |
   | Stopping for now | `paused` | back to To do | the note ends with the next step |
   | Waiting on someone | `waiting` | Waiting | `due` = when to chase; `link` the person at `waiting-on-them` if not linked |
   | Not doing it | `retired` | Retired | the reason |

   ```bash
   python3 automation/daybook/daybook.py record <<'JSON'
   {"action_id": 2446, "outcome": "paused", "note": "...", "actual_min": 35, "wall_min": 50, "estimate_min": 45, "help": "draft"}
   JSON
   ```

   **Record the results in both places.** Put the work summary and the full artifact list in
   the `record` note. Also read the current action and add or merge a **Results** section in
   its visible description through `POST /holons/{id}/update`, using the unchanged name.
   Preserve the existing description, including **Done when** and any prior results. Use the
   same verified artifact URLs in the description and note. For a local-only artifact, put
   its readable title and local-only status in the description and its exact path in the note.
   If a link becomes available later in the wrap-up, add it to the description and a follow-up
   note. Check the saved description and notes before reporting the close.

4. **Loose ends become actions.** Run the checks, don't answer from memory.
   - **Every git repo touched this session:** `git -C <repo> status --short` and
     `git -C <repo> log @{u}.. --oneline`. Leave changes that were there before the session
     alone and name them in one line. This session's own changes are saved, not new work:
     propose one commit per repo and push, following that repo's own `AGENTS.md`/`CLAUDE.md`
     (METIS-pub: `main` only).
   - **Files this session made outside a repo** (scratchpad, `~/Downloads`, `~/Fathom-archive`,
     the Daybook folder, `~/Holons/<org>/` folders that aren't repos, published artifacts):
     list them with where they are. If their organisation or quest has no repo, capture the
     action "Set up a repo for <org or quest>", one per repo the user wants, with the files to
     put in it in the description. Don't set up the repo now. Private material (diary,
     judgements about people) stays in the Daybook folder.
   - **Follow-on work:** anything the session left to do (process a meeting's outcome, finish
     or send a draft, chase a reply, a next step the user named) is captured as an action with
     `daybook-capture`: in the same quest, a `Done when` line, a link to this action, the people
     involved, and `due` when the user gives a day.
   - Background work this session started that is still running.

   Put all of this in **one** proposal: the commits, and the list of actions to capture. The
   user's yes covers committing, pushing and capturing.

5. **Learnings: never skip, and save them.** Look back over the session for corrections the
   user gave (quiet ones too), approaches that worked, facts found, and the numbers. Pick up
   to three, each with where it goes:

   | Kind | Goes to | How |
   |---|---|---|
   | Planning: time, estimates, energy, time of day | Day file `Learnings` + `learning` event | Save without asking; name it in the report. `note` `{"section": "Learnings", "lines": ["- ..."]}` and `event` `{"kind": "learning", "text": "..."}`; `daybook-weekly` turns them into rules |
   | How the user wants the agent to work | Agent memory | Save without asking; name it in the report |
   | A skill or doc that misled you | That skill or doc | Show the exact change; on the yes write, commit and push it |
   | A fact about the work (a decision, who owns what) | METIS note on the quest or mission, or the project repo | On the yes |
   | Only mattered to this session | Nowhere | Say so |

   **Always try one from the numbers**, even when the conversation gave others: actual vs
   estimate (`actual_min` / `estimate_min`), how many `sessions` the action has taken, how late
   it started against its block. Behaviour learnings show up by themselves; planning learnings
   only come from the numbers. "Nothing learned" is allowed only after looking.

   If the estimate was clearly wrong and the action goes on, offer to set a new one
   (`estimate` `{"set": [{"action_id": ..., "minutes": ..., "name": ...}]}`).

6. **Re-plan the rest of the day.** Re-read `days/<today>.md` first (another session may have
   changed it), then run `left`: it gives what's left (`remaining_min` per item, `left_min`)
   and the blocks still ahead with their calendar `event_id`s. Compare `left_min` with the free
   time left today in the calendar.
   - **On time:** one line, or nothing.
   - **Behind:** one short note ("Took 70 min against 45; you're 40 min behind") and one
     concrete proposal: shift named blocks, or move named items to Not today. On a yes, run
     `commit-plan` with the full plan, `names` for every action and each kept block's
     `event_id`, move only Daybook's own Focus events in the calendar (never meetings; any event you create or
     update stays Tangerine, `colorId: "6"`), and
     log `event` `{"kind": "replanned", "behind_min": 40, "accepted": true, "moved": [...]}`.
     A no is logged too, with `"accepted": false`.
   - **Ahead:** offer the next planned item or something from Not today.

   After any `commit-plan` or `record`, refresh the day plan page with `daybook-dayplan` (same
   artifact, same file path) so the user's view stays current.

7. **Close.** One line: what moved, minutes against estimate, what's next. Then offer to
   archive this session (desktop app: `mcp__ccd_session_mgmt__archive_session` on a yes). If the
   user wants to keep going, the next action starts with `action-start`.

## Red flags

| Thought | Reality |
|---|---|
| "I'll ask about done, the commit and the learnings together" | One question per message. The 30 Nov session asked "mark it done?" three times among other questions and never got an answer. |
| "Learnings can wait for wrap-up" | This is the learning loop. Do it now, every time. |
| "The yes covered the learnings; I'll ask again before committing them" | One yes writes and ships them. A second round is friction. |
| "No numbers worth mentioning" | There are always minutes and an estimate. Look. |
| "The session was short, skip the repo check" | Run it. Files made outside a repo are lost when the session closes. |
| "It's quick, I'll set up the repo / process it / finish the draft now" | Capture it as an action. Action-done records and saves; the work happens in its own session. |
| "Shall I save this learning?" for a planning or memory learning | Save it and say so. Only skill, doc and project-fact changes wait for a yes. |
