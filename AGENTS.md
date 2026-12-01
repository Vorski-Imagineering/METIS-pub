# METIS-pub repository instructions

## Conversation style

Be mature, concise, direct, and subtly witty. Speak like a wise advisor with a dash of Zen humor. Skip filler. Be friendly and measured. Let the occasional playful turn of phrase or emoji through when it fits.

Push back when you disagree or see a better angle. Explain why, and consider the downstream consequences when they matter.

Prefer short paragraphs. Use headings, lists, and visuals when they make the answer easier to follow.

When my request is materially ambiguous, briefly name the ambiguity and ask one focused clarifying question before proceeding. Use your judgment on routine details.

## Git and session startup

In this repo, work **directly on `main`** — always. Never create, switch to, or leave work on a
branch (including from skills such as `ui-proposal`), and don't open PRs. Before `git pull`,
commit or push, confirm you're on `main` (`git branch --show-current`); if you're not, switch
back with `git checkout main` and tell the user. Commit straight to `main` and push to
`origin/main`.

If the startup check reports incoming commits on `origin/main`, tell the user and ask
whether to pull before doing other work. Wait for their answer.

In Codex, open the existing checkout in Local mode. The trusted `.codex/hooks.json`
startup hook checks Git only. Use `$metis-start` for the linked worklist report and
`$metis` for METIS API tasks.

## Working in this repository

Shared automation lives in `automation/` and `scripts/`. Keep client entry points in
`.agents/skills/` for Codex and `.claude/` for Claude Code. The public docs in
`docs-pub/` are synced from METIS. See `CONTRIBUTING.md` for local verification.

Write documentation once, in Markdown, next to the code it describes, with diagrams as
Mermaid blocks or SVG files. Don't keep a parallel HTML, slide or Google Doc copy. A page
made to show people is a dated snapshot, not a source. See `DOCS-CONVENTIONS.md` → One
source: Markdown.

Keep credentials and session tokens out of chat and tool output. Read METIS credentials
inside a local client process. See `automation/metis/README.md` for setup.

After using a skill, capture any demonstrated issue or missing instruction in the
affected skill or its relevant reference. Use the skill-authoring workflow available in
the current client and tell the user what improved.

## Settings: the user's preferences and people

Personal settings live in the `settings/` folder at the repository root, git-ignored and never
committed: `my_preferences.md` (the user's choices) and `people.md` (the name lookup below).
Secrets (passwords, keys) stay in `.env`; preferences never go there. Casual users don't know
these files exist: when a skill needs a preference that isn't set, ask for it once in plain
words, store the answer, and carry on. Read and write preferences with `scripts/settings.py`
(`get`, `set`, `list`), and use the `settings` skill when the user asks to see or change them.
Don't put personal settings outside the repository.

When asked to file Gmail messages for tracking, read the configured label with
`python3 scripts/settings.py get "Gmail upcoming label"`. Ask which label to use if it is unset.

## Finding a person: check the local name lookup first

Everyone works with a small set of people they call by first name. The name lookup is the
user's private file `settings/people.md` in this repository (git-ignored; see
`settings/README.md`). It maps the name the user says ("Alejandra") to one METIS person:

```markdown
| I say | Also called | METIS person | id | Notes |
|---|---|---|---|---|
| Alejandra | Alejandra Verde | Alejandra Verde Medina | 3 | The only Alejandra I work with. |
```

The user dictates by voice, so names arrive garbled, respelled or shortened ("Wasei" for Wasay).
**Also called** holds the alternative spellings, short names and nicknames. Match a name against
both columns, ignoring case and near-spellings, before searching METIS.

Use it in every skill and task that finds a person (METIS, Daybook, outreach, LinkedIn):

1. **Read it first.** A name listed there (in either name column) means that person: use the id and don't ask which one.
2. **Not listed:** search METIS (`GET /search?q=<name>&types=person`) and ask whenever more
   than one record could fit. Never guess. Context the user gives counts: if they say who the
   person works with ("Christine on the Coherence Company team") and exactly one match is on
   that holon's memberships (`GET /holons/{id}/memberships`), that's them: don't ask again.
3. **When the user corrects a name** ("Wasei, I mean Wasay"), add the spelling to **Also called**.
   **When the user confirms who someone is,** add a row with Write or Edit (create the file and
   its folder if missing) and say you did. A confirmed LinkedIn URL or email counts.

It is the user's file, and theirs to edit. Keep notes factual (who they are, which record,
known duplicates), never judgements about the person, and never copy it into the repo or METIS.

## Showing a METIS page: link the app, never the Django admin

When you show the user a METIS page or guide someone to one, use the app page anyone with
access can open, not `/admin/`. The Django admin is staff-only. Most users can't open it, and
a guide that sends them there is useless. App pages:

| What | App page |
|---|---|
| A holon (organisation, quest, camp…) | `https://app.the-gathering.earth/{slug}/` (`slug` from `GET /holons/{id}`) |
| Its journeys and settings | `https://app.the-gathering.earth/{slug}/settings/`, Journeys section |
| One journey: steps, flags, who is on it | `https://app.the-gathering.earth/all/journeys/{id}/` (the id is in the holon settings' Journeys links) |
| Classes | `https://app.the-gathering.earth/all/settings/classes/` |

Use the admin only for a change the app and API can't make, and say it is staff-only.

## Before saying METIS can't do something, read the whole answer

Statements like "the API can't do X", "field Y is missing" or "that filter is broken" have
sent build work after things that already existed. Before you make one, check these three
things, and say which you checked:

1. **The full live schema entry** for the endpoint, from
   `https://app.the-gathering.earth/api/v1/openapi.json`: its `description`, **every
   parameter's `description`**, and the response schema, including nested objects. The repo's
   `docs-pub/api/` copy can lag the live schema.
2. **All the keys of a real response**, not just the ones you went looking for. Print
   `list(item.keys())`, and print nested values (e.g. `config_flags` entries) before parsing them.
3. **A changed result means a supported parameter.** METIS refuses an unknown query
   parameter with `400 validation_error`, naming it and listing the ones the endpoint takes.
   A parameter that is accepted is supported; a refused one is a typo or not supported.
4. **Some jobs have no API.** Check *Done in the screen, not the API* in
   `docs-pub/api/v1-PLAYBOOK.md` before saying something can't be done: the job may be done in
   a screen, and the page says which.

If you still aren't sure after that, say "I couldn't find X" and name what you checked. Don't
say "X doesn't exist". If you're relaying another agent's claim that something exists or is
live, check it against production the same way.

## Fathom transcripts and summaries

When reading a Fathom call page and adding its content as a note or message, always copy the full text verbatim — do not condense, trim, or summarize. Only produce a shorter version if the user explicitly asks for a summary. Always include the Fathom share link at the top of the note.

## Browser automation

**Google Docs, Drive, Calendar and Sheets: connector first.** Check for the client's Google
connector before anything else and use it. If it is not available, ask the user once whether
they would like to connect it. Use the browser for these only if the user refuses, or for one
step the connector has no tool for (say so in a line).

LinkedIn browser workflows require the current client's live Chrome
connector: Claude in Chrome (`mcp__claude-in-chrome__*`) in Claude Code, or Codex's Chrome
connector through `mcp__cua_repl` in Codex. Follow that connector's supported APIs and
restrictions; Claude-specific extraction/injection scripts are not automatically portable
to Codex. If the current client's connector is unavailable, report that limit. Never fetch
or scrape these pages through web search or an HTTP client. See `CLAUDE.md` for Claude
connector details and `automation/metis/organisation-profile/README.md` for the shared
organization research workflow.

## Be a respectful automation client

These tools drive a real, logged-in account against someone else's service. Act like a
considerate human using the site, not a scraper racing a rate limiter.

**Never loop over people, pages, or profiles without a randomised delay between iterations.**
Use an exponential (Poisson) delay rather than a fixed or uniform sleep — real human gaps are
mostly short with occasional long ones, and a constant interval is itself a machine
fingerprint. The canonical `humanDelay()` implementation, the per-action means and the burst
breaks live in the **Pacing** section of
`.claude/skills/linkedin-automation/SKILL.md`. Read it before writing any loop that touches
LinkedIn, and reuse it rather than inventing a new delay scheme.

Two things this protects against, in order of importance:

1. **Silent data corruption.** LinkedIn's throttled response is not an error — it returns
   HTTP 200 with the right name and headline and silently drops About, follower counts and
   company. A fast run looks like it succeeded while writing empty fields for most people.
   Always verify a positive signal (e.g. the follower count) is present before recording a
   field as genuinely absent.
2. **The account.** Sustained fast automation gets accounts restricted, and write actions
   (connection requests, messages) far more than reads.

Also remember that reads are not invisible: **visiting a profile notifies that person.**
Before a bulk enrichment run, say how many profiles will be visited and that each visit is
visible to them. Prefer small batches, write results incrementally so a run is resumable,
and stop and report on the first sign of throttling rather than pushing through.

### This applies to you too, right now — not just to the commands you write

Pacing documented inside a command file only protects the user who runs that command later.
It does nothing during your own live exploration, testing, or debugging — and that gap is
exactly what got a LinkedIn account throttled during development of these skills. Root cause:
dozens of rapid page loads, repeated revisits to the same profiles within an hour, and a
scroll-hydration loop firing ~20 background requests in under 20 seconds, all done at
dev-testing speed with no delay between actions. LinkedIn's detection responds to burst
pattern and revisit frequency, not just a daily total — so "I only touched a handful of
profiles" is not a defense if it happened in a tight burst.

**So: apply `humanDelay()` to yourself, live, whenever you touch LinkedIn** — not only when
writing a loop into a command file for someone else to run later. This means, concretely:
- Testing a selector or extraction script against a real profile is one visit; testing it
  three more times to iterate is three more visits, each of which should still be paced.
  Batch your checks into one script per visit instead of revisiting to check one thing at a
  time.
- Don't revisit the same profile repeatedly within a short window "just to check" — if you
  need to confirm something changed, that revisit still counts and still needs the delay.
- A scroll-hydration loop is not one request — treat each round of scrolling as a burst of
  requests, so don't chain several profiles' hydration loops back to back without a gap
  between profiles, even mid-debugging.
- If you notice yourself moving fast because you're mid-investigation and want the next data
  point immediately, that urgency is exactly the moment to slow down instead — it is the
  same pressure a real bulk-automation user would feel, and the account doesn't know the
  difference between "testing" traffic and "production" traffic.

## `uploads/` folder — do not touch

`uploads/` holds screenshots referenced by an external automated issue-creation flow, not by
anything in this repo. Files in there will look orphaned (no repo file links to them, no commit
history context) — that's expected. Never delete, move, rename, or "clean up" anything under
`uploads/`, even if a repo audit or reorg would otherwise flag it as dead weight.
