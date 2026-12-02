# METIS API

This page is an index only — pick the surface that matches your audience, then go
read *that* surface's playbook. Nothing below duplicates a request/response shape,
auth rule, or limit; those live exactly once, in the linked playbook and the live
OpenAPI schema.

## Start here for agents

First call: `GET /api/v1/auth/whoami` with a bearer token (from a METIS-pub checkout,
`python3 scripts/metis_api.py request GET /auth/whoami`). Then follow
[`v1-PLAYBOOK.md`](v1-PLAYBOOK.md#start-here-for-agents): it maps requests such as "what's
waiting on me?" to calls, and its list
[Done in the screen, not the API](v1-PLAYBOOK.md#done-in-the-screen-not-the-api) names the
jobs that have no endpoint.

## Which surface you want

**`/api/v1/` is the METIS API** — the open surface for external systems that want to
engage with METIS. If you are integrating with METIS from outside, this is the one
you want. See [`v1-PLAYBOOK.md`](v1-PLAYBOOK.md).

**`/public/`** is a fully open, unauthenticated read-only JSON projection of the data
already public on the site's `/view/*` pages, for external frontends (React apps,
embeds) to build their own views on. No login, no token, no API key. See
[`public-PLAYBOOK.md`](public-PLAYBOOK.md).

**`/api/`** is used by METIS's own product apps for their operational needs —
Coherence, the agent chat record, and integration webhooks such as Telegram. It is
not a general-purpose API and it does not mirror `/api/v1/`. See
[`PLAYBOOK.md`](PLAYBOOK.md), and [`coherence-PLAYBOOK.md`](coherence-PLAYBOOK.md)
for Coherence's routes specifically.

Despite the paths, `/api/v1/` is **not** a versioned edition of `/api/`: they are
independent surfaces with different authentication and error shapes.

Any other prefix you may encounter (e.g. `/eapi/`) is internal and unsupported —
not documented under `docs/pub/`.

## App-owned routes

Some apps expose their own routes on top of a shared surface, documented alongside
their owning app rather than here:

- **Outreach** — `/api/v1/outreach/*` for action queues, LinkedIn enrichment, and
  candidate lists (the one route besides `POST /people` that can create People — on
  Outreach access rather than global edit, and reusing an existing Person rather than
  refusing). See
  [`outreach-PLAYBOOK.md`](outreach-PLAYBOOK.md) for the client flow, and
  [`../metis_apps/outreach/linkedin-outreach.md`](../metis_apps/outreach/linkedin-outreach.md)
  for the web import and campaign guide.
- **Creating holons** — `POST /api/v1/holons` creates a holon of any class beneath a
  parent (an Organisation when no class is given), and
  `GET /api/v1/holons/{holon_id}/creatable` lists what you may create there. `/camps`,
  `/experiences` and `/actions` run the same checks. See the `POST /api/v1/holons`
  section of [`v1-PLAYBOOK.md`](v1-PLAYBOOK.md).
- **Gathering** — `POST /api/v1/camps`, `POST /api/v1/experiences` and the experience
  logo route, on `/api/v1/`: creating the camps and programme of a gathering. See the
  camp and experience sections of [`v1-PLAYBOOK.md`](v1-PLAYBOOK.md), and its
  "Syncing an external site" section for the whole loop a sync client runs.
- **Audax** — `POST /api/v1/actions` creates an action in a quest or mission and
  `GET /api/v1/actions` lists open actions, grouped as the My actions page groups them;
  `POST /api/v1/holons/{holon_id}/lifecycle/update` moves it, hands it over or sets
  its due date; `GET /api/v1/holons/{holon_id}/responsible-options` lists who may be
  responsible; `GET /api/v1/quests` returns the Quests page's cards. See [`../metis_apps/audax/quests-and-missions.md`](../metis_apps/audax/quests-and-missions.md)
  and the live schema at `/api/v1/docs`.
- **To-dos** — `GET /api/v1/todos` lists everything waiting on you, of every kind
  (Audax actions, outreach follow-ups, camp chapters, stuck Coherence conversations), as Home › Today
  reads it but with no end date (Today looks a week ahead), with `kind` to keep one. See the live schema at `/api/v1/docs`.
- **Janus** — `/api/janus/*` on `/api/`: the live runtime's calls — which experience
  a participant's link names, an experience's or conversation's configuration, and a
  session's open, spaces, vendor meeting, applied configuration and end, and the room server's Coherence calls (conversation, room lookup and start, room state, recorded, question changes). Every request quotes the `Janus-Contract-Version`
  header. The contract is the operation descriptions in the live schema at
  `/api/docs` (tag **Janus**).
