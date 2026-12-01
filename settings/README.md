# settings/

Your personal settings. Everything here except this file is private to you and git-ignored, so
`git pull` never touches it and nothing here is ever committed.

| File | What it holds |
|---|---|
| `my_preferences.md` | Your choices, one `- Setting name: value` line each (preferred meeting link, and so on). |
| `people.md` | The people you work with, by the name you call them, mapped to their METIS record. |

You don't need to edit these by hand. Claude asks the first time it needs a setting, writes the
answer here, and changes it when you say so ("change my meeting link to …", "what are my
preferences?"). They are plain Markdown, so you can open and fix them if you want.

Secrets (passwords, keys) are not settings. They live in `.env` in the repository root.

## Finding a person

1. Open `settings/people.md` before any workflow that finds a person, including calendar, Daybook, METIS, outreach and LinkedIn. Match the user's wording against **I say** and **Also called**, allowing for case, nicknames and near-spellings from dictation. Use the mapped METIS ID when a row matches.
2. If there is no match, search METIS with `GET /search?q=<name>&types=person`. Ask the user when multiple candidates still fit. Use context they gave to resolve a unique match. For example, check `GET /holons/{id}/memberships` when they identify the person by their team.
3. When the user corrects a spelling or supplies a nickname, add it to **Also called** on the matching row, comma separated. If the spelling already appears on another row, ask which person it refers to. When the user confirms an identity, add or update the row. A confirmed LinkedIn URL or email counts as identification. Resolve the METIS ID through the METIS skill if needed. Create the file with the header below if it is missing, and tell the user what you saved.

```markdown
| I say | Also called | METIS person | id | Notes |
|---|---|---|---|---|
| Alex | Aleks | Alexandra Example | 123 | Works with the venue team. |
```

Keep notes factual and the lookup private. Store it in the ignored file and keep its contents out of commits, shared documents and METIS.
