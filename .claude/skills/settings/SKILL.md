---
name: settings
description: >
  Show, change or set up the user's personal settings: their preferences (preferred meeting
  link, and so on) and the people file. Use when the user says "my preferences", "my settings",
  "what do you have saved about me", "change my meeting link to …", "set my … to …", "forget my
  …", "show my people", "add … as a nickname for …", "… is also called …", or when any other skill needs a preference that isn't set yet.
---

# Settings

Personal settings live in the `settings/` folder at the repository root. It is git-ignored,
so nothing in it is committed and `git pull` never touches it. `settings/README.md` explains
the folder. Don't keep personal settings anywhere outside the repository, and never put a
preference in `.env` (that file is for secrets).

| File | Holds | How to use it |
|---|---|---|
| `settings/my_preferences.md` | the user's choices, one `- Setting name: value` line each | `python3 scripts/settings.py get\|set\|list` |
| `settings/people.md` | name lookup: what the user says → one METIS person | see `AGENTS.md` → Finding a person |

Casual users don't know these files exist. Talk about "your preferences", not files, paths
or `.env`.

## Known preferences

| Setting name | What it is | Ask (first time it's needed) | Used by |
|---|---|---|---|
| Meeting link | Their own video-call link, put in the location of every event | "What is your preferred meeting link? I'll put it in every calendar entry I create (for example your Zoom room)." | `calendar-entry` |
| Gmail upcoming label | The Gmail label for upcoming plans and commitments | "Which Gmail label should I use to track upcoming plans and commitments?" | Gmail filing requests |

**Add a row here when a new skill needs a new preference**, with the exact question to ask.
A skill checks a preference with `python3 scripts/settings.py get "<Setting name>"` (exit 1 =
not set), asks the question once, stores the answer with `set`, and carries on.

## What the user can ask

- **"What are my preferences / settings?"** Run `python3 scripts/settings.py list` and show
  the lines as a short list in plain words. Mention the known preferences that aren't set yet,
  and offer to set them. For people, offer to show `settings/people.md` as a short list of
  names and who they are.
- **"Change / set my … to …"** Match the wording to a known setting (the user may say "my Zoom
  link" for Meeting link). Run `python3 scripts/settings.py set "<Setting name>" "<value>"`,
  then read it back with `get` and tell them the new value. Keep the value exactly as given.
- **"Forget my …" / "clear …"** Remove that line from `settings/my_preferences.md` with Edit
  and say it will be asked again next time.
- **People and names** (`settings/people.md`: one row per person, columns `I say`, `Also
  called`, `METIS person`, `id`, `Notes`). The user dictates by voice, so names arrive garbled.
  - **"Show my people":** list them as short lines: the name they say, who that is in METIS,
    and the nicknames.
  - **A correction** ("Wasei, I mean Wasay", "call Samuel Sam", "Sam is also Sammy"): add the
    spelling, short name or nickname to that row's **Also called**, comma separated. Check it
    isn't already on another row; if it is, ask which person it is.
  - **A confirmed person** ("Sam is Samuel Okafor, id 4210"; a confirmed LinkedIn URL or email
    counts): add a row, find the id with the METIS skill if the user doesn't give it, and ask
    if more than one record could fit. Create the file with the header row if it is missing.
  - **Remove or merge** ("Sam is the same as Samuel"): edit the rows and say what changed.
  - Edit with Edit or Write, then say what you changed in one line. Keep notes factual (who they
    are, which record, known duplicates), never judgements about the person.
  - Lookups themselves (match a name against `I say` and `Also called`, ignoring case and
    near-spellings, before searching METIS) are described in `AGENTS.md` → Finding a person.
- **A setting that isn't in the table.** Ask what it is for; if it's a real, lasting
  preference, store it with `set` and add a row to the table above. If it's a secret, tell
  them it belongs in `.env` and offer to put it there, never in the preferences file.

## First-time setup

If `settings/` has no `my_preferences.md` or `people.md`, that is normal: the files are
created the first time something is saved. Don't interview the user up front; each skill asks
for what it needs when it needs it.

## Rules

- Never print or store secrets in the preferences file or in chat.
- Never copy settings into the repository's committed files, into docs, or into METIS.
- One line per setting. `set` replaces an existing line, so there are no duplicates.
- Test changes to `scripts/settings.py` with
  `python3 -m unittest scripts.tests.test_settings` from the repository root.
