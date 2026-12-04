# Daybook capture

Read `automation/daybook/rules.md` first.

**Every reply shows the day dashboard** (`rules.md` → "The day dashboard"): end each reply with the current day plan page.

## Without a Daybook config

`capture` and `capture-options` exit 2 on a computer with no `config.json`. For one clear action
with a named quest or mission, don't force `daybook-setup` first: call `metis_ops.capture(token, {}, spec)`
from Python inside `metis_api.session(metis_api.read_credentials())`, with `parent_id` set and no
`people`. Tell the user Daybook isn't set up there (so there is no Inbox default, event log or
commitments file) and offer setup afterwards.

## Steps

1. **Understand the input.** For an email, use the current client’s Gmail connector when connected. Otherwise ask the user to paste it. Keep its link as `source_link`.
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
   - `due`, only if there's a real deadline. Turn "today" or "tomorrow" into an ISO date.
   - the **class and workflow** (METIS: `type_slug` and `journey_slug`; say "type" and "workflow"
     to the user). Run `capture-options` with `{"parent_id": <quest or mission id>}`: it lists the
     classes that parent accepts and each class's workflows. Match the user's wording and the
     intended outcome to one ("publish my LinkedIn post" → class `action`, workflow
     `publish-a-post`).
     - The user names a type or workflow: check it against `capture-options` and use it.
     - Nothing specialised fits: leave both out. That is the standard action workflow; show it as
       "Standard action".
     - Two choices would lead to meaningfully different workflows: show them, recommend one and
       say the practical difference (the steps each goes through). Ask once.
     - Keep class and workflow separate: pass `type_slug` for the class and `journey_slug` for the
       workflow. A specialised class may have its own workflows. A workflow alone means class
       `action`.
3. **Preview when the request goes beyond one clear, direct action.** If the user directly asks
   to capture one action and the intended outcome is clear, save it and report the result.
   Either way, the preview or the confirmation shows the **type and workflow next to the title,
   location (Org › Quest › Mission) and due date**, e.g. "Type: Action · Workflow: Publish a post ·
   Due: today". For one clear, direct request, keep the fast path: save it, then report all five.
   Otherwise, show the proposed action or split first, with each title and any completion
   criteria needed to understand it. Ask about any outcome that is still unclear and wait for
   the user to approve the proposed capture before saving it.
   **Format the description for reading.** Never one run-on paragraph. Give `description_html`
   real structure: a short lead sentence, then bullet lists (`<ul><li>`) for parts or steps,
   `<strong>` for the labels, `<a href>` links with readable text, and **Done when** as its own
   paragraph. Plain Markdown also works in `description` or `description_html` (blank line =
   paragraph, `- ` = bullet, two spaces deeper = nested bullet, `**bold**`, `[text](url)`):
   `capture` turns it into tidy HTML (`metis_ops.rich_text`). Use the user's words, split up.
4. **Run `capture`** with the spec:
   ```json
   {"name": "Review the venue budget with Ana", "parent_id": 123,
    "description_html": "<p><strong>Done when</strong> Ana and I have agreed the spending cap and recorded it in the budget sheet.</p>",
    "people": [{"person_id": 9, "step": "involved"}]}
   ```
   For a title such as `Send the signed venue contract to Ana`, the title already says what
   counts as done. Omit a redundant `Done when` statement.
   Add `"type_slug"` and `"journey_slug"` only when a specialised one was chosen. Without them
   the call is unchanged. Add `"dry_run": true` to check a choice without saving anything.
   For a teammate's action, include their `responsible_person_id` in the same spec.
5. **Report the result:**
   - `created`: give the link, the organisation › quest › mission it landed in, and the `class`
     and `workflow` METIS reports back (they are read from the new action, not echoed).
   - `unavailable`: nothing was created. Say what the parent does not offer (`error`), name the
     `nearest` class or workflow, and list `options`. Ask whether to use the nearest one or the
     standard action.
   - `partial` with `failed_step: "verify"`: METIS made a different workflow than requested. Say
     so; the action exists, so move it with `POST /holons/{id}/lifecycle/update` (`journey_slug`
     and `step_slug`) only on the user's yes.
   - `duplicate` with `requested_differs: true`: the existing action runs another type or workflow
     (`type_slug`, `journey_slug`). It is not changed. Tell the user and ask.
   - `duplicate` with `finished: false`: "That's already in METIS", with the link. Any details
     that were missing (`completed`: 2 source link, 3 people, 4 stage or date) have now been added.
     Nothing new was made.
   - `duplicate` with `finished: true`: it matches an action that is already done or dropped
     (`step_slug`). Say so, and ask: create it again as new work (rerun with
     `"allow_duplicate": true`), or reopen the old one (`record` with outcome `todo`).
   - `partial`: the action exists, but step `failed_step` did not apply. Say which, and retry.
6. **If a call fails or times out, retry with the identical spec JSON.** Capture is safe to
   repeat: it finds the action by its source link in any quest, or by its name in the same
   quest, and adds only what is missing. Don't reword the name on a retry, and send the same `type_slug` and `journey_slug`.

## Several at once

For a sweep of many items, show them as a numbered list. Let the user accept, edit or reject
each one. Log `sweep_accepted` or `sweep_rejected` with `event` for each, then capture the
accepted ones.
