# Contributing

This repo contains automation tools for Codex and Claude Code. People can start a workflow with a
skill, a slash command, or a plain-language request.

## Repo layout

Keep workflow instructions and references in `automation/` and reusable scripts in `automation/` or `scripts/`.

```
.claude/
  commands/      Claude slash-command entry points (/accept-one, /metis, ...)
  skills/        Claude skill discovery and client-specific instructions
  settings.json  Permissions + hooks

.agents/skills/  Codex skill discovery and client-specific instructions
.codex/hooks.json  Codex startup hook configuration
scripts/         Shared startup report, METIS API client and the settings helper (settings.py)
settings/        The user's own preferences and people file (git-ignored; see settings/README.md)

automation/                       All module code, scripts, and setup examples live here
  linkedin-automation/            LinkedIn module: README, scripts/, setup/ examples
  metis/                          METIS module: README (usage guide)
  google-sheets/                  Google Sheets module: README, CLI script, requirements

docs-pub/               Direct mirror of docs/pub/ from the METIS repo — synced by an external
                        publish flow, not edited here. Its own README.md is the canonical index
                        (whatever top-level folders exist there — currently api/, core/,
                        extension/, metis_apps/, web/ — reflect METIS's own taxonomy and can
                        change without notice on either side)
site-overlay/           The docs site's own layer over docs-pub/ — nav (SUMMARY.md), the METIS
                        Docs index page, and the tag map. Lives here because docs-pub/ is
                        overwritten on every sync
uploads/                Screenshots used by an external issue-creation flow — do not touch

README.md            Front door for users
AGENTS.md            Shared repository instructions
CLAUDE.md            Claude Code instructions, including the shared rules
CONTRIBUTING.md      This file
DOCS-CONVENTIONS.md  How the docs site is built and how to write a page for it
mkdocs.yml           Docs site config — published to docs.the-gathering.earth on every push to main
```

Everything under `docs-pub/`, the module `README.md` files (in `automation/*/`), `README.md`, and
`CONTRIBUTING.md` gets published to the docs site automatically. `docs-pub/` is copied wholesale,
but a new page **must** also be added to `site-overlay/SUMMARY.md` — CI fails otherwise, because a
page that publishes with no nav entry is unreachable in practice. See **[DOCS-CONVENTIONS.md](DOCS-CONVENTIONS.md)**
for the build pipeline and the page-writing conventions. If you link to a specific `docs-pub/` file
from a command or skill (e.g. the coherence playbook), double check the path still exists after a
sync — METIS can rename or reorganize files under `docs-pub/` without warning.

Put user-facing setup and usage docs in `automation/`. Keep reusable scripts runnable outside either
client so skills and commands can share them. For example, `sheets_cli.py` lives in its automation module.

## Shared workflows and client entry points

The [shared workflow architecture](automation/architecture/README.md) defines ownership,
discovery, connector boundaries and the remaining migration work.

The universal workflows rule in `AGENTS.md` applies to both clients.
Use `automation/<module>/workflows/<skill-name>.md` for the maintained workflow. An existing
module document can serve as the source when it already contains the workflow. Store field
rules, examples and reusable code with the module.

1. Add `SKILL.md` for the same skill name under both `.agents/skills/` and `.claude/skills/`.
   Use the same `name` and `description` frontmatter so that the task is discoverable in either
   client. Begin each body with
   `Follow the [shared workflow](../../../automation/<module>/workflows/<skill-name>.md).`
2. Add instructions for tool discovery, connector operations and client UI behavior to the
   corresponding entry. Use the connector-first and browser rules in `AGENTS.md`.
   Describe what to do when a required client operation is unavailable.
3. For an existing or new Claude slash command, route `.claude/commands/<name>.md` to the
   same source and include only invocation-specific instructions. Put any `allowed-tools`
   in command frontmatter and grant only the tools the command needs.
4. For a new module, document setup and use in its `automation/<module>/README.md` and
   link it from the root README.

See `meeting-agenda-check` in the two skill directories and in `automation/daybook/workflows/`
for an example.

## Testing a change

- Open the existing `main` checkout in Codex Local or Claude Code. Verify the changed skill or command through its normal entry point.
- For skills, check both explicit invocation and a plain-language request.
- Run `python3 -m unittest discover -s scripts/tests` for shared workflow links, discovery
  metadata, the METIS client and startup checks. Run `python3 -m unittest discover -s automation/daybook/tests`
  for Daybook. The Shared workflows GitHub Actions workflow runs both suites.
- Use fixtures for tests of writes or external workflows. For docs, run the assembly, nav, and strict build checks in `.github/workflows/docs.yml`.
- Follow the Git rules in `AGENTS.md`. Commit directly on `main` and push to `origin/main`.
