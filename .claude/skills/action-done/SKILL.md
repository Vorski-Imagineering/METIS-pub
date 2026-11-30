---
name: action-done
description: >
  End a work session on one Daybook action: write what was done on the action in METIS, record
  where it stands (done, paused, waiting, dropped) with the minutes spent, save every document
  made and commit and push each repo touched, capture the session's learnings, re-plan the rest
  of the day, and close the session. Use when the user says "action done", "done", "I'm
  stopping", "wrap this action", "finish this session", or after `action-start` when the work ends.
---

# Action done

Read `../daybook-setup/references/rules.md` first. This closes the **work session** that
`action-start` opened. The action itself may go on. It is a fast `wrap-up` scoped to this
action, and its most important part is the learning loop: every session should leave Daybook
better at planning and the skills better at helping.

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

2. **Where it stands: the one question.** Draft the note first, from the conversation: 2–5
   lines on what was produced, sent or decided, with links (files, docs, PRs, drafts). Then ask,
   naming the action's title: finished, not finished (stopping for now), waiting on someone, or
   not doing it. Show the draft note with the question so the user can correct it in the same
   answer.

3. **Record it.** `actual_min` is this session's `active_min`; for `done`, add `earlier_min`
   so the estimate is judged on the whole action. Pass `wall_min` and `help` (the offer taken
   in `action-start`).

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

4. **Loose ends: documents and repos.** Run the checks, don't answer from memory.
   - **Files this session made outside a repo** (scratchpad, `~/Downloads`, `~/Fathom-archive`,
     the Daybook folder, published artifacts): list them. Their home is the repo of the
     action's organisation under `~/Holons/<org>/` (a folder named for the quest). If the
     organisation has no repo, that's the exception: say so, list where the files are now, and
     offer to capture the action "Set up a repo for <org>". When it isn't clear a file is worth
     keeping, list it and ask; don't guess. Private material (diary, judgements about people)
     stays in the Daybook folder.
   - **Every git repo touched this session:** `git -C <repo> status --short` and
     `git -C <repo> log @{u}.. --oneline`. Leave changes that were there before the session
     alone and name them in one line. For this session's changes, propose one commit per repo
     and push, following that repo's own `AGENTS.md`/`CLAUDE.md` (METIS-pub: `main` only).
   - Background work this session started that is still running.

   Put all of this in **one** proposal; the user's yes covers moving, committing and pushing.

5. **Learnings: never skip.** Look back over the session for corrections the user gave
   (quiet ones too), approaches that worked, facts found, and the numbers. Propose up to
   three, each with where it goes:

   | Kind | Goes to | How |
   |---|---|---|
   | Planning: time, estimates, energy, time of day | Day file `Learnings` + `learning` event | `note` `{"section": "Learnings", "lines": ["- ..."]}` and `event` `{"kind": "learning", "text": "..."}`; `daybook-weekly` turns them into rules |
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
