---
name: metis
description: >
  Query the METIS Read API — search people and holons, browse responsible worklists,
  read notes and memberships, and record relationship/membership updates. Use this skill
  whenever the user wants to look something up in METIS or update it. Trigger on phrases like:
  "who should I contact today", "show my overdue items", "find person named ...",
  "list members of the ... holon", "get holon by slug", "add a note to relationship ...",
  "advance ... to the next step", or any request involving METIS people, holons, journeys,
  memberships, relationships, or follow-up worklists.
---

# METIS

This skill connects Claude Code to the live METIS instance at `https://app.the-gathering.earth`
through the shared local `/api/v1/` client in `scripts/metis_api.py`.

## Routing

1. **First-time / setup** ("set up METIS", "save my credentials") → run the `/metis-setup` command.
2. **Help / what can I ask** ("what can I do with METIS", "metis help") → run the `/metis-help` command.
3. **Adding missions or actions to a quest** ("add a mission…", "underneath it add an action…") → use the `metis-create-work` skill: ask, show the plan, create only after a yes.
4. **"What is X responsible for / what does X have?"** → use the `metis-responsible` skill (one grouped report with links).
5. **Any actual query or update** → run the `/metis` command, which performs the auth flow and the API call.

Read the relevant command file in `.claude/commands/` before starting work.

## References

- **Setup & usage guide**: `automation/metis/README.md`
- **Full `/api/v1/` reference** (endpoints, params, response shapes, error codes, access model): `docs-pub/api/v1-PLAYBOOK.md`
  — **not** `docs-pub/api/API.md`, which is just a one-page index pointing at the per-surface playbooks
  and has no endpoint/param detail itself, and **not** `docs-pub/api/PLAYBOOK.md` (no `v1-` prefix),
  which documents the separate `/api/` surface (agents, chat, webhooks) and has no mention of
  holons/people/memberships at all. Three similarly-named files, only one has what you need — always
  read `v1-PLAYBOOK.md` for `/api/v1/` questions.
- **App links and API capability checks**: [shared METIS reference](../../../automation/metis/agent-reference.md), including the live schema.
- **Configuration, not data** (classes: labels, journeys on a class, config/info-field
  schemas, new classes): use the `metis-admin` skill. That work is done in the browser, and
  the API can't change it.

## Before you call: read the reference for your task

The gotchas are split by task so you only load what applies. Read the matching file
(more than one if the task spans them) **before** making calls:

| Task | Read |
|---|---|
| Finding/listing holons, people, relationships (paging, journey filter); step public flags; where a journey is used; "who's for outreach" counts; editing a person's contact details | `references/lookups.md` |
| Creating or editing Organisations, Camps, Experiences; links, logos, cancelling, host orgs, descriptions; creating or assigning quests, missions and actions | `references/holons.md` |
| Creating journeys, offering a journey on a holon, which class/journeys a new 2027 gathering gets, where a journey is offered, moving people between journeys, `journey_not_offered`, adding a person to two holons, class list in the web app | `references/journeys-and-memberships.md` |

When you learn a new gotcha, add it to the matching reference file, not here. Only notes
that apply to *every* METIS call belong in this file.

## Always-on notes

- Credentials live in `.env` (`API_LOGIN_SECRET`, `METIS_EMAIL`, `METIS_PASSWORD`); the session token lasts 24 hours.
- The API is read-mostly. Besides the update endpoints (`POST /relationships/{id}/update`,
  `POST /memberships/{id}/update`, `POST /holons/{id}/update` — each requires a non-empty
  `note` where applicable), it can also create records: `POST /people` (a Person, optionally
  with one initial Membership + note), `POST /holons` (a holon of **any** class under a parent, or a top-level Organisation; ask `GET /holons/{parent}/creatable` first),
  `POST /camps` (a Camp under a gathering) and `POST /experiences` (an Experience holon, but
  only as a child of an existing Camp/Gathering). See `v1-PLAYBOOK.md` for the per-kind id semantics.
- **`info_fields` are per-class admin config, not API schema.** They're set on each class in
  admin and change without a deploy, so neither the docs nor `openapi.json` list them — read
  the full `config.info_field_groups` of every relevant class from `GET /api/v1/classes`
  (don't grep a few lines of it). A missing field is an admin config change, not a backend
  feature request. Fields can also change **mid-run**, so a long batch job should expect a
  sudden `400` on a field it was writing fine a minute ago. Example: on 2026-09-28 both
  `experience` classes switched to `start_date`, `start_time` and `length` (a `duration`:
  integer minutes, with end = start + length on the clock face), and `end_date` was removed.
  Local timezone lives on the parent `local_gathering`'s `timezone` field.
- **Journey steps can be archived.** `GET /journeys/{slug}` lists every step, archived ones
  too. Offer the user only steps with `is_archived: false`: a membership on an archived step is
  refused with `invalid_step` ("not an active step on this Journey"). Also read each step's
  `config_flags` before choosing it: a step may grant permissions (e.g. Team → Member gives
  `team-member` edit rights), so it isn't a neutral "candidate" placeholder.
- **Changing someone's journey: move, don't add.** METIS allows one person on several journeys
  in the same holon; it only refuses the same journey twice. To switch journeys, use
  `POST /memberships/{id}/update` with `journey_slug`, which keeps the history. A second
  membership can't be removed through the API.
- **`curl` vs Python for these calls:** use `curl`, not Python's `urllib`/`requests` with default
  headers — the site's Cloudflare WAF blocks the default Python User-Agent with a `403` whose
  body is an HTML/Cloudflare "error code: 1010" page, not a JSON API error. That 403 looks like
  a permission_denied response but isn't one; don't diagnose it as a permissions/scope problem
  before checking whether the same call works via `curl`.
- **Parsing responses in Python:** list responses (e.g. `GET /holons`) can contain invalid
  UTF-8 bytes and raw control characters inside strings, so a plain `json.load` fails with
  `UnicodeDecodeError` or `Invalid control character`. Decode with
  `json.loads(raw.decode('utf-8', 'replace'), strict=False)`. Pipe `curl` straight into Python
  — `curl … | python3 -c "import json,sys; d=json.loads(sys.stdin.buffer.read().decode('utf-8','replace'), strict=False)"`
  — rather than `r=$(curl …); echo "$r" | python3`, since the shell round-trip mangles it too.
  Don't save responses or the login token to files (scratchpad included): METIS is the source
  of truth, and a local copy goes stale.
  A working client (login, get/post with a browser User-Agent) is `Metis` in
  `automation/sola-import/sola_scan.py`.
- **Which Python on Windows:** `python3` there is often only the Microsoft Store shortcut, which
  exits with code 49 ("Python was not found") and silently empties the login token if used in
  `T=$(… | python3 …)`. Pick the interpreter once at the top of the command and use `"$PY"` in
  every pipe: `PY=$(command -v py || command -v python3 || command -v python)`. Also set
  `PYTHONIOENCODING=utf-8`, or accented names print as `M�xico` in the cp1252 console.
- **Git Bash mangles API paths.** In the Bash tool on Windows, `scripts/metis_api.py request GET '/people/6547'`
  fails with "use an API-relative path" because MSYS rewrites `/people/…` into a Windows path
  (paths with a `?` happen to survive). Set `export MSYS_NO_PATHCONV=1` first, or call from PowerShell.
