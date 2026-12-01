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
