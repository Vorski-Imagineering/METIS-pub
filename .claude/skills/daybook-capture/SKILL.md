---
name: daybook-capture
description: >
  Add one thing to Daybook as a METIS action: a spoken task, a pasted or selected email, a chat
  message, or a promise someone made. Links the right people and quest, marks commitments, and
  finds an existing action instead of making a duplicate. Use when the user says "add this as an
  action", "take this email and add it", "remind me to…", "Mark said he'd send…", "I promised
  Ana…", "capture this", or mentions a new task in passing during any Daybook skill.
---

# Daybook capture

Read `../daybook-setup/references/rules.md` first.

## Steps

1. **Understand the input.** For an email, use the Gmail connector if it's connected (find it
   with ToolSearch "gmail"). Otherwise ask the user to paste it. Keep its link as `source_link`.
2. **Draft each action.** Apply the shared rules for one outcome and a definition of done.
   Turn vague wording such as “plan outreach” into the intended result. If it could mean a
   written plan or tasks entered in METIS, ask which result the user wants. Decide:
   - the quest, and the mission inside it if one fits. **Always name the organisation, quest
     and mission in the preview and in the result** ("Org › Quest X › Mission Y"; the user
     works with many organisations), and say if you picked them
     yourself, so the user can catch a wrong placement. If the user says an item belongs in a
     quest or mission that doesn't exist yet, create it first (`POST /holons` with
     `metis_class` `quest` or `mission`) and say so. Inbox if unsure (omit `parent_id`). Find
     quests with `GET /quests`.
     When the user names an organisation, find its quests and select one only if the context
     supports it; an organisation may reject actions as direct children. If none is clearly
     appropriate, ask where to put the action.
   - the people: from the name lookup first, else `GET /search?q=<name>&types=person` (see
     [Finding a person](../../../settings/README.md#finding-a-person)), each with a step.
   - `commitment`, if the user promised it to someone, with `promised_to` naming them. It is
     kept in the private `commitments.md`, not in METIS, because it is the user's own marker.
     Also link the person at `promised-to-them`.
   - `waiting` and `due` = the chase date, if someone promised it to the user.
   - `responsible_person_id`, if it is someone else's work, not the user's (see the rules:
     "Work that belongs to someone else"). Show the owner in the one-line summary.
   - `due`, only if there's a real deadline.
3. **Preview when the request goes beyond one clear, direct action.** If the user directly asks
   to capture one action and the intended outcome is clear, save it and report the result.
   Otherwise, show the proposed action or split first, with each title and any completion
   criteria needed to understand it. Ask about any outcome that is still unclear and wait for
   the user to approve the proposed capture before saving it.
4. **Run `capture`** with the spec:
   ```json
   {"name": "Review the venue budget with Ana", "parent_id": 123,
    "description_html": "<p><strong>Done when</strong> Ana and I have agreed the spending cap and recorded it in the budget sheet.</p>",
    "people": [{"person_id": 9, "step": "involved"}]}
   ```
   For a title such as `Send the signed venue contract to Ana`, the title already says what
   counts as done. Omit a redundant `Done when` statement.
   For a teammate's action, include their `responsible_person_id` in the same spec.
5. **Report the result:**
   - `created`: give the link and the organisation › quest › mission it landed in.
   - `duplicate` with `finished: false`: "That's already in METIS", with the link. Any details
     that were missing (`completed`: 2 source link, 3 people, 4 stage or date) have now been added.
     Nothing new was made.
   - `duplicate` with `finished: true`: it matches an action that is already done or dropped
     (`step_slug`). Say so, and ask: create it again as new work (rerun with
     `"allow_duplicate": true`), or reopen the old one (`record` with outcome `todo`).
   - `partial`: the action exists, but step `failed_step` did not apply. Say which, and retry.
6. **If a call fails or times out, retry with the identical spec JSON.** Capture is safe to
   repeat: it finds the action by its source link in any quest, or by its name in the same
   quest, and adds only what is missing. Don't reword the name on a retry.

## Several at once

For a sweep of many items, show them as a numbered list. Let the user accept, edit or reject
each one. Log `sweep_accepted` or `sweep_rejected` with `event` for each, then capture the
accepted ones.
