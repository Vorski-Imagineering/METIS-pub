---
name: action-update
description: >
  Store new information on a Daybook action the moment the user gives it: a link, a pasted
  message, a transcript, a document, a decision, a new fact. It goes onto the action as a note
  (and into the description when it is a stable fact such as the source document), so the
  action is the record. Use whenever the user pastes text or a URL about work that has an
  action ("Evgenia sent me this", "here's the link", "she said …", "more info on …"), says
  "add this to the action", "update the action", "store this", or the work learns something
  new. Do it first, before any other work on what they sent.
---

# Action update

Actions are the main data store. When the user hands over a link or pasted text, they are giving
it to be **kept on the action**. Storing it is the first thing you do with it, not an afterthought,
and it needs no confirmation: the user's standing instruction covers notes. Read
`../daybook-setup/references/rules.md` first.

## Steps

1. **Find the action.** Today's plan and the action in progress first (`days/<today>.md`, the
   latest `started` event), then METIS (`GET /search?q=<words>&types=holon`). If more than one
   fits, ask once, naming each by title with organisation › quest › mission. If none exists,
   capture one with `daybook-capture` and put the material in its description and first note.
2. **Store it as a note, immediately.** Verbatim, never condensed or summarised (this is the
   Fathom rule from `AGENTS.md`):
   ```bash
   python3 automation/daybook/daybook.py record <<'JSON'
   {"action_id": 2447, "outcome": "note", "note": "<who sent it, channel, date and time>:\n<the text or link exactly as given>"}
   JSON
   ```
   - Lead with who it came from and when (a pasted chat line already has both).
   - Keep typos and wording as given; add your own words only after a blank line, labelled
     (for example the document's title).
   - A link goes in the note as the full URL. A pasted document, email or transcript goes in
     whole; if it is too long for a note, save it as a file in the right repo or Daybook folder
     and put its path and link in the note.
   - `record` with outcome `note` changes no stage, date or owner.
3. **Put stable facts in the description too.** A source document, the agreed result, the
   deadline wording: update the description so the action page shows it, not only the note
   history. Use `POST /holons/{id}/update` with the unchanged `name` and the new `description`
   (keep the existing `Done when`). A `source_link` field alone is hidden on the action page,
   so it is never enough.
   Write the description as rich text, not one paragraph: lead sentence, `<ul><li>` lists,
   `<strong>` labels, `<a href>` links (see `daybook-capture` → Format the description).
   For a local file, use its readable title in the description and keep the exact path in the
   note. METIS can turn a bare Markdown filename in the description into a web link.
4. **If it changes the work,** say so and propose the change; don't make it silently: a new
   deadline (`lifecycle/update` with `follow_up_after`), a person to link (`link`), a new
   outcome that is its own action (`daybook-capture`), a change of done-when.
5. **Say it in one line:** the action's title, where it lives (organisation › quest ›
   mission), and "note added". Then carry on with what the user asked.

## Rules

- **Notes are the user's record,** so keep them factual. No judgements about people, and no
  credentials or tokens, ever.
- **One place.** Don't keep a second copy in a local file, the chat summary or memory;
  the note on the action is the copy.
- **Several actions touched:** put the material on the one it is really about and a one-line
  pointer ("see #2447") on the others.
- **Several things in one paste:** one note per action, each with only its part; keep the
  original whole on the action it came for.
