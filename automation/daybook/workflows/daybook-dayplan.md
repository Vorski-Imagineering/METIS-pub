# Daybook day plan page (the day dashboard)

"Show me my day", "show me my dashboard", "my day" and "the dashboard" all mean this page.
Every other Daybook skill refreshes it or points to it (`rules.md` → Behaviour, "The day dashboard").

The page is a view of the day file, not a second copy. The day file stays the source:
`$DAYBOOK_DIR/days/<date>.md` (default `~/Documents/Daybook`). Change the plan with
`daybook-morning` / the CLI (`commit-plan`, `record`), never by editing the page.

## Show it

1. Render the page from the day file:
   ```bash
   python3 automation/daybook/dayplan_html.py --date <YYYY-MM-DD> --out <scratchpad>/dayplan.html
   ```
   Default date is today. Exit 1 means there is no day file yet: say so in a line and offer `daybook-morning`
   ("Say **plan my day** to start today's dashboard.").
2. Present the rendered file using the private display option in the current client’s skill entry.
3. Give the user the link, and say in a line what is next and how much is done.

## Preview an unsaved plan

While a plan is still being agreed, draw it without saving it:

1. Write the proposed `commit-plan` payload (`today`, `blocks`, `names`, and `goal` if one has
   been suggested) to a JSON file in the scratchpad.
2. Render it to the same page path:
   ```bash
   python3 automation/daybook/dayplan_html.py --date <YYYY-MM-DD> --preview <scratchpad>/plan.json --out <scratchpad>/dayplan.html
   ```
   The page is marked "Preview, not saved". The Daybook folder is not written, and there does
   not need to be a day file yet. A warning that overdue actions are not on the page means the
   payload is incomplete: add them to `today` or `not_today` and render again. Outreach entries are not drawn on the page, so list them in
   the reply.
3. Present it the same way as a saved page.

## Update it

When the plan changes (a block moves, an action is done, something is dropped):

1. Make the change in the day file through the CLI first.
2. Re-run the render command to the **same file path** and refresh the existing view through the current client’s skill entry.
3. Say what changed in one line. The page marks the current block "Now" from the viewer's clock,
   so a republish is needed only for plan changes, not for time passing.

## Rules

- **Organizing mode applies** (see `daybook-morning`): showing and updating the page is a
  view, never a reason to start work such as drafting email.
- **Never put the page anywhere shared.** It contains names and private work. Keep the rendered file and any viewer private.
- The one daily goal lives in the day file's `Goal` section and shows at the top of the page. Set
  or change it with `echo '{"goal":"..."}' | python3 automation/daybook/daybook.py goal` (`""`
  clears it), then re-render and republish.
- The renderer reads the day file's `Goal`, `Plan`, `Not today`, `Blocks` and `Log` sections. If those
  headings or the `- HH:MM–HH:MM: …(#id)` block lines change, update
  `automation/daybook/dayplan_html.py` with them.
