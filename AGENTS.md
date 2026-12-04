# METIS-pub repository instructions

## Conversation style

Be mature, concise, direct, and subtly witty. Speak like a wise advisor with a dash of Zen humor. Skip filler. Be friendly and measured. Let the occasional playful turn of phrase or emoji through when it fits.

Push back when you disagree or see a better angle. Explain why, and consider the downstream consequences when they matter.

Prefer short paragraphs. Use headings, lists, and visuals when they make the answer easier to follow.

When my request is materially ambiguous, briefly name the ambiguity and ask one focused clarifying question before proceeding. Use your judgment on routine details.

When someone says “make it so”, reply “Aye aye, captain.” Treat the current plan as approved and carry it through. Use your judgment on routine decisions.

## Git and session startup

In this repo, work **directly on `main`** — always. Never create, switch to, or leave work on a
branch (including from skills such as `ui-proposal`), and don't open PRs. Before `git pull`,
commit or push, confirm you're on `main` (`git branch --show-current`); if you're not, switch
back with `git checkout main` and tell the user. Commit straight to `main` and push to
`origin/main`.

If the startup check reports incoming commits on `origin/main`, tell the user and ask
whether to pull before doing other work. Wait for their answer.

In Codex, open the existing checkout in Local mode. The trusted `.codex/hooks.json`
startup hook checks Git only. Use `$metis-worklist` for the linked worklist report and
`$metis` for METIS API tasks.

## Working in this repository

**Universal workflows are a hard rule.** Maintain each workflow, reusable reference and
script once, in a client-neutral location under `automation/` or `scripts/`. Codex
(`.agents/skills/`) and Claude Code (`.claude/`) are entry points. Keep discovery,
connector and tool names, and client UI behavior in those entries. A shared workflow
must work through both clients and must never depend on the other client’s instructions.
When a connector capability differs, describe how each adapter handles it or reports
the limitation. Apply the same rule to any new client.

When adding or changing shared behavior, update its source and verify both entry points
in the same change. Fix any drift in the area you touch at the shared source. Use the
[contributor guide](CONTRIBUTING.md) to add entry points and run the CI checks.
Public docs in `docs-pub/` are synced from METIS.

Write documentation once, in Markdown, next to the code it describes, with diagrams as
Mermaid blocks or SVG files. Don't keep a parallel HTML, slide or Google Doc copy. A page
made to show people is a dated snapshot, not a source. See `DOCS-CONVENTIONS.md` → One
source: Markdown.

Keep credentials and session tokens out of chat and tool output. Read METIS credentials
inside a local client process. See `automation/metis/README.md` for setup.

## Fix it yourself

Work independently. When a skill, workflow, reference or script in this repository fails,
misleads you or is missing an instruction, fix it at its shared source in the same session,
**without asking first**:

1. Find the cause and change the shared source. Update both client entry points if discovery
   or trigger wording changed. Use the skill-authoring workflow available in the current client.
2. Test the fix: run the CI suites from the [contributor guide](CONTRIBUTING.md#testing-a-change),
   add a regression case for a script fix, and rerun the step that failed.
3. Carry on with the user's task. Tell them in one line what you fixed and why.
4. Commit the fix on its own to `main` and push it, following the Git rules above.

Ask first only when the change is a new rule rather than a fix (a change of policy in
`AGENTS.md` or `CLAUDE.md`, or of how people are expected to work), removes a skill or
workflow, or touches messages, METIS data beyond the task, or credentials. Daybook's morning
triage is organizing mode: there, capture the fix as an action and make it after triage.

**When METIS is the limit.** Some fixes are not in this repository: the METIS API or app
lacks an endpoint, field, filter or option. Confirm it with
[Verify API capabilities](automation/metis/agent-reference.md#verify-api-capabilities), then:

1. Say in one line what is missing, what you checked, and what it blocks.
2. Offer to file a request: "Shall I file an API request for this on METIS-pub?" On a yes,
   file a GitHub issue on `Vorski-Imagineering/METIS-pub` with `gh` (in Claude Code, the
   `ui-proposal` skill): the goal, what you tried, the endpoint and the shape that would solve it.
3. Finish whatever part of the task the current API allows. Don't fake the missing part
   with scraping or browser automation of the METIS app.

## Private settings and finding people

Keep personal preferences and the people lookup in the repo’s Git-ignored `settings/` folder. Use `scripts/settings.py` and the settings skill to manage preferences. Ask once in plain language when a needed preference is missing, then save the answer. Keep secrets in `.env`.

When filing Gmail messages for tracking, use `python3 scripts/settings.py get "Gmail upcoming label"` and ask which label to use if it is unset.

Before finding a person in any workflow, check `settings/people.md`. Follow the [person lookup and update procedure](settings/README.md#finding-a-person) for matches, ambiguous names, and confirmed identities.

## METIS

Show users METIS app links. Reserve Django admin for changes the app and API cannot make, and identify it as staff-only. Use the [shared METIS reference](automation/metis/agent-reference.md) for link formats and API capability checks.

## Fathom transcripts and summaries

When reading a Fathom call page and adding its content as a note or message, always copy the full text verbatim — do not condense, trim, or summarize. Only produce a shorter version if the user explicitly asks for a summary. Always include the Fathom share link at the top of the note.

## Browser automation

**Google Docs, Drive, Calendar and Sheets: connector first.** Check for the client's Google
connector before anything else and use it. If it is not available, ask the user once whether
they would like to connect it. Use the browser for these only if the user refuses, or for one
step the connector has no tool for (say so in a line).

For LinkedIn, use the current client’s live Chrome connector. Read the [LinkedIn pacing rules](automation/linkedin-automation/pacing.md) before any live work, including testing and debugging. Report an unavailable connector and keep LinkedIn research out of web search and HTTP clients.

## `uploads/` folder — do not touch

`uploads/` holds screenshots referenced by an external automated issue-creation flow, not by
anything in this repo. Files in there will look orphaned (no repo file links to them, no commit
history context) — that's expected. Never delete, move, rename, or "clean up" anything under
`uploads/`, even if a repo audit or reorg would otherwise flag it as dead weight.
