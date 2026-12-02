# METIS API Playbook — `/api/v1/`

Authoritative reference for `/api/v1/`, the open API for external systems
integrating with METIS. If you are building against METIS from outside — an AI
client, a data integration, a partner system — this is the surface you want, and
this file is where its contracts live.

**Not the same surface as `/api/`** — despite the paths, `/api/v1/` is not a
versioned edition of `/api/`. They are independent, with different authentication
and error shapes. See [`PLAYBOOK.md`](PLAYBOOK.md) for `/api/`, and
[`API.md`](API.md) for the full surface index if you're not sure which one you want.

**Live schema:** `https://app.the-gathering.earth/api/v1/openapi.json`
**Swagger UI:** `https://app.the-gathering.earth/api/v1/docs`

---

## Start here for agents

An agent that has to answer a request such as "what is waiting on me?" starts here.

**First call.** Set up credentials as in [Authentication](#authentication), then ask who
you are with `GET /api/v1/auth/whoami`. From a METIS-pub checkout:

```bash
python3 scripts/metis_api.py request GET /auth/whoami
```

The answer holds your Person `id`, which the worklists below need. The schema at
`/api/v1/openapi.json` needs no login; every data call needs the bearer token, and
a call without one is a `401`.

**Which surface.** Use `/api/v1/` (token) for a person's own work and for private
records. Use `/public/` (no token) only for what the public site already shows; see
[`public-PLAYBOOK.md`](public-PLAYBOOK.md).

### Which call answers the request

| Request | Call | Complete when |
|---|---|---|
| "What's waiting on me?" | `GET /api/v1/todos` (optional `kind`) | One response: `total` counts what is listed. |
| "My actions, grouped" | `GET /api/v1/actions?responsible=me` | `truncated` is `false`. At the cap of 100 it is `true`: narrow with the filters in [Filtering actions](#filtering-actions). |
| "Memberships and relationships I follow up" | `whoami` for your Person `id`, then `GET /api/v1/responsible?responsible=<id>` | Page with `offset` (add `limit`) until `has_more` is `false`. |
| "Find a person or a holon by name" | `GET /api/v1/search?q=<text>` | One response; `people_count` and `holons_count` count what this response returned, not every match. |
| "Create something under a holon" | The third example below | The read-back returns the new holon. |

### Worked examples

Responses are shortened to the fields the example uses; the live schema lists the rest.

**1. Find a record.** `GET /api/v1/search?q=kaizen`

```json
{
  "query": "kaizen",
  "too_short": false,
  "people": [],
  "holons": [{"id": 412, "name": "Camp Kaizen", "slug": "camp-kaizen", "type": "camp", "parent_id": 90}],
  "people_count": 0,
  "holons_count": 1
}
```

Then read the record: `GET /api/v1/holons/412`.

**2. Read a paged list.** `GET /api/v1/holons?class=camp&limit=100&offset=0` (the list needs at
least one of `q`, `class` or `link`; without one it is a `400`)

```json
{"limit": 100, "offset": 0, "count": 100, "has_more": true, "items": [{"id": 1, "name": "Global"}]}
```

`has_more` is `true`, so ask for the next page, `GET /api/v1/holons?class=camp&limit=100&offset=100`:

```json
{"limit": 100, "offset": 100, "count": 37, "has_more": false, "items": [{"id": 233, "name": "Summit Camp"}]}
```

Stop when `has_more` is `false`. `count` is the size of the page, not the total. A `limit` over 100
is a `422`.

**3. Create a child holon.**

1. Find the parent: `GET /api/v1/search?q=<parent name>` (example 1), and take its `id`.
2. Ask what may be created there: `GET /api/v1/holons/90/creatable`

```json
{
  "parent_id": 90,
  "classes": [
    {
      "slug": "camp",
      "label": "Camp",
      "journeys": [{"slug": "camps", "name": "Camp", "steps": [{"slug": "envisioned", "title": "Envisioned"}], "default_step": "envisioned"}],
      "info_fields": []
    }
  ]
}
```

3. Create it with a class from that list: `POST /api/v1/holons`

   ```json
   {"name": "Camp Kaizen", "parent_id": 90, "metis_class": "camp", "journey": "camps"}
   ```

   The answer is `201` with the new holon in full (cut down here to `{"holon": {"id": 412, "name": "Camp Kaizen"}}`).
4. Read it back: `GET /api/v1/holons/412`. A `409` on the create means a holon of that
   name already exists there: its id is in `existing_holon_ids`, so read that one rather than
   sending `allow_duplicate`.

### Retrying a call

- A `400` (including an unknown query parameter) and a `422` (a value out of range, such as a
  `limit` over 100) are bad input. Fix the request; do not retry it unchanged.
- Retry only when the error says `"retryable": true` (a `500`).
- A read is safe to repeat. A write is not always: `POST /api/v1/holons` refuses a twin with
  `409`, but `POST /api/v1/memberships/{membership_id}/update` adds a note on every call and
  can move the step again. After a timeout on it, read `GET /api/v1/people/{person_id}/memberships`
  (the membership's step) and `GET /api/v1/people/{person_id}/notes` first, and repeat the
  update only if its note is missing.

### Done in the screen, not the API

These jobs have no `/api/v1/` route. Do not look for one, and do not conclude the feature does
not exist: tell the person it is done in the screen and link the page.

- **Changing a sign-up page's questions and options.** In the web app, open the holon's
  **Invitations** tab, open the page's settings, and click the list under **What the form
  asks**. See [Changing the form's questions](../web/invite/signup.md#changing-the-forms-questions).
- **Choosing a sign-up page's journeys, including the parent's.** The page's settings hold the
  journey people join on, and optionally a second journey on the place's parent. See
  [Joining the parent too](../web/invite/signup.md#joining-the-parent-too). The resulting
  memberships are read with `GET /holons/{holon_id}/memberships`.
- **A class's configuration.** Edited in Django admin by staff. See
  [Holons and classes](../metis_apps/metis/holons-and-classes.md).

---

## What this API is

METIS models a network of people and the groups, events and communities they belong
to. This API exposes that model directly: holons (the groups, events and other
entities), the people in them, the memberships that place a person in a holon at a
point in a journey, and the relationships between holons — plus search and the class
and journey definitions that give those records their meaning.

It is read-mostly, and every call is authenticated as a real METIS account and
attributed to the Person behind it, so an integration's writes stay auditable to a
human rather than to a shared key. The write endpoints are
`POST /api/v1/relationships/{relationship_id}/update`,
`POST /api/v1/memberships/{membership_id}/update`,
`POST /api/v1/memberships/{membership_id}/delete`,
`POST /api/v1/holons/{holon_id}/update`, and
`POST /api/v1/people/{person_id}/update`. Generic bounded Membership creation is
available at `POST /api/v1/holons/{holon_id}/memberships:bulk-add`, bounded
HolonRelationship creation at
`POST /api/v1/holons/{holon_id}/relationships:bulk-add`, and
`POST /api/v1/people` creates a Person while `POST /api/v1/holons` creates a holon
of any class (an Organisation when no class is given), with
`GET /api/v1/holons/{holon_id}/creatable` saying what you may create where.

App-owned parts of this surface are documented by their owning app:
[`outreach-PLAYBOOK.md`](outreach-PLAYBOOK.md) for `/api/v1/outreach/*`.

---

## Authentication

The API uses a two-step auth flow. Static bearer tokens and
browser session cookies do **not** authenticate `/api/v1/` endpoints.

### Login flow

1. Client calls `POST /api/v1/auth/login` with:
   - `X-Metis-Api-Key: <API_LOGIN_SECRET>` header
   - JSON body: `{"email": "...", "password": "..."}`
2. Server returns a 24-hour bearer token: `metis_agentic_<token_id>_<secret>`
3. Subsequent calls send `Authorization: Bearer <token>`
4. Logout: `POST /api/v1/auth/logout` revokes the token server-side

**Token format:** `metis_agentic_<session_key>_<secret>`
- `session_key`: 32-char lowercase-alphanumeric key
- `secret`: 43-char base64url random value (only a hash is stored server-side)

**Invalidation triggers:**
- Explicit logout
- Token expiry (24 hours)
- Password change
- Account deactivation

### Settings

| Setting | Description |
|---------|-------------|
| `API_LOGIN_SECRET` | Shared login gate secret. Required on every login call. |

**Secret rotation procedure:**
1. Set the new `API_LOGIN_SECRET` on the server and restart.
2. Update all clients to send the new value in `X-Metis-Api-Key`.
3. Existing tokens remain valid until they expire or are logged out.

---

## Error shape

All `/api/v1/` error responses use:

```json
{"code": "unauthenticated", "message": "Authentication required.", "retryable": false}
```

| code               | HTTP status | retryable |
|--------------------|-------------|-----------|
| `unauthenticated`  | 401         | false     |
| `permission_denied`| 403         | false     |
| `not_found`        | 404         | false     |
| `validation_error` | 400         | false     |
| `server_error`     | 500         | true      |

**Exception — request validation (`422`):** a missing required param or out-of-range
value returns HTTP `422` with a different shape:

```json
{"detail": [{"type": "...", "loc": ["query", "limit"], "msg": "..."}]}
```

Treat both `400` and `422` as non-retryable bad input.

**Unknown query parameters are refused.** A `GET` that receives a query
parameter it does not take returns `400` `validation_error`, naming the unknown
parameter and listing the ones the endpoint does take, so a filter that does not
exist never looks applied. This check runs before authentication.

---

## Access model

Most directory reads remain authentication-level, with an object-level privacy
exception for Holon classes explicitly configured as private:

- **Reads:** a valid token has shared-directory Person access. Ordinary Holons
  remain directory-readable. A private-class Holon, its Membership/workflow
  state, related notes, and relationships are visible only to a global editor
  or a caller who holds **view private** on that Holon or an ancestor of it. Direct reads of an
  inaccessible private Holon return `404`, and collection/worklist endpoints
  filter it out.
- **Writes** (`POST /relationships/{id}/update`, `POST /memberships/{id}/update`,
  `POST /memberships/{id}/delete`, `POST /holons/{id}/update`) **are**
  object-scoped: the caller must be able to
  edit the relevant holon — `can_update_relationship` (either side of the
  relationship), `can_update_membership` (the membership's holon, for its update
  and its delete), or
  `can_edit_holon` (the holon itself) — otherwise the call returns
  `403 permission_denied`. `POST /holons/{id}/update` additionally requires
  global edit access to set `journey_ids`. `POST /people/{id}/update` is
  object-scoped too: the caller must be able to edit the person — themselves,
  a global editor, or someone who manages people on one of that person's
  holons or a holon above it.
- **Creating a Person** (`POST /people`) requires **global edit access** — the
  broadest gate on this API, and one most tokens do not carry. Adding to the
  shared directory is treated as a wider act than editing one record in it,
  because everyone else sees the result.

Do not use ordinary Person fields for private address-book data: Person
projections remain shared-directory data even when one of their Memberships is
on a private Holon.

---

## Endpoints

### `POST /api/v1/people` — auth: tokenBearer

Create a Person, optionally with an initial Membership and a note. Requires global
edit access.

`contact.email` may hold several addresses separated by commas
(`"a@example.org, b@example.org"`); the first is the one messages go to.

Duplicates are **refused, never merged**: if `contact.linkedin` matches an existing
Person, or **any** address in `contact.email` is one of an existing Person's
addresses or their sign-in email, the call returns `409` with `match_field`,
`match_value`, and `existing_person_ids`, and writes nothing — the caller decides
whether to reuse that Person, correct the input, or merge in the web app. Names are
not treated as identity, so two people may share one.

`membership` and `note` are independent and optional. With both, the note lands on
the membership and so appears on the person's and the holon's feeds; with a note
alone it attaches to the Person. The whole call is one transaction — an invalid
membership means no Person is created either.

`info_fields` sets the person's [site-wide fields](#site-wide-person-fields) at
creation. A key the person class does not declare, or a value its type refuses,
is a `400` naming the key, and no Person is created.

See the live schema for the full request and response shapes.

---

### `POST /api/v1/auth/login` — auth: X-Metis-Api-Key + credentials

Exchange METIS email/password for a 24-hour bearer token. The account must have
a linked METIS Person or login returns 403.

**Request body:**
```json
{"email": "user@example.com", "password": "..."}
```

**Response 200:**
```json
{
  "token": "metis_agentic_<id>_<secret>",
  "token_type": "Bearer",
  "expires_at": "2026-06-18T12:00:00+00:00",
  "expires_in_seconds": 86400,
  "person": {"id": 42, "name": "Alice", "description": "...", "photo_url": null, "actor_kind": "person", "contact": {}}
}
```

---

### `POST /api/v1/auth/logout` — auth: tokenBearer

Revoke the current read token immediately.

**Response 200:** `{"revoked": true}`

---

### `GET /api/v1/auth/whoami` — auth: tokenBearer

Return the logged-in METIS Person for the current token.

**Response 200:**
```json
{"authenticated": true, "person": {"id": 42, "name": "Alice", ...}}
```

---

### `GET /api/v1/search` — auth: tokenBearer

Search public Person and Holon fields together.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `q` | query | yes | — | Search query (min 2 chars) |
| `types` | query | no | `person,holon` | Comma-separated subset |
| `limit_per_type` | query | no | 20 | Max 50 per type |

Returns ranked results (name/channel hits ranked above description-only hits).

---

### `GET /api/v1/people` — auth: tokenBearer

Search people by name or LinkedIn location substring, by country, or both.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `q` | query | unless `location` is given | — | Case-insensitive substring of the name or of the LinkedIn location text (e.g. `Berlin`) |
| `location` | query | unless `q` is given | — | ISO country code (e.g. `DE`, case-insensitive); only people who store that country. An unknown code is a `400` |
| `sort` | query | no | `name` | `name`, `latest` (created desc), or `updated` (updated desc); all deterministic with a PK tie-breaker |
| `created_after` / `updated_after` | query | no | — | ISO-8601 timestamps; strictly-after filters for polling / incremental sync |
| `limit` | query | no | 100 | Max 100 |
| `offset` | query | no | 0 | Page offset — increment by `limit` until `has_more` is `false` |

**Response 200:** `{query, limit, offset, count, has_more, items: [PersonPublic]}` —
`PersonPublic` includes `created_at` and `updated_at`. Invalid sort values return a
validation error rather than being ignored.

> **These are the Person record's timestamps, not membership timestamps.** `created_at`
> is when the contact entered METIS, which is not when they joined any particular holon.
> A `Membership` stores no creation timestamp at all, so join order is not retrievable
> from this API. Do not reconstruct it by scraping `"Membership created: …"` notes: that
> body is only a *default*, replaced whenever the creating caller supplied its own note,
> so the reconstruction is silently incomplete.

---

### `GET /api/v1/people/{person_id}` — auth: tokenBearer

Retrieve one person by integer PK. Returns 404 if not found.

---

### Person location

A person's countries are on every person the API returns, as `locations`:
`[{"code": "DE", "name": "Germany"}]`, in the order they are stored, and `[]` when
none are. They are the countries shown and edited on the person's page in METIS.
A stored value that is not a known country code is left out.

- **By country:** `GET /api/v1/people?location=DE` lists the people who store that
  country; `q` may be left out.
- **By city:** there is no city field. `q` also matches the LinkedIn location text
  recorded on a person (e.g. "Berlin, Germany"), so `GET /api/v1/people?q=Berlin`
  finds people whose LinkedIn profile places them there. People with no LinkedIn
  location are found only by country.

Countries cannot be set through this API.

---

### Site-wide person fields

When the person class declares fields in its `info_field_groups` (see
`GET /api/v1/classes/person/person`), every person the API returns carries them
as `info_fields`: `{"tshirt_size": "M", "dietary_needs": "vegetarian"}`, one key
per declared field that has a value, and `{}` when none has. They are the
fields shown and edited in the person's own section on their page in METIS.
Every declared field is returned, public or not; the public site shows only the
ones the class marks public.

They are written with `info_fields` on `POST /api/v1/people` and
`POST /api/v1/people/{person_id}/update`. Each value is checked by its field's
type, as the web app checks it. A key the class does not declare (the built-in
person keys such as `locations` and `interest` are never declared) or a value
its type refuses is a `400` naming the key, and nothing in the request is
written. An empty value (`""`, `[]`) removes the field; keys you leave out are
untouched.

---

### `POST /api/v1/people/{person_id}/update` — auth: tokenBearer

Change some of an existing person's contact details and
[site-wide fields](#site-wide-person-fields), optionally with a note saying why.
Send `contact`, `info_fields`, `note`, or any of them; an empty body is a `400`.
`info_fields` is merged the same way as `contact`: a key you leave out is not
touched.

`contact` is **merged, not replaced**. Only the keys you send change; `null`
(or `""`) removes a key; every key you leave out stays exactly as it is. This
adds a phone number and removes the Telegram handle, leaving email, LinkedIn
and everything else alone:

```json
{"contact": {"phone": "+351 900 000 000", "telegram": null}, "note": "Updated from the buyer list"}
```

The answer carries the person as stored, the note (or `null`), and `changes`:
one `{"old": …, "new": …}` per key that changed. Resending a value that is
already stored is not a change.

- **Several email addresses** go in the one `email` value, separated by commas:
  `{"contact": {"email": "a@example.org, b@example.org"}}`.
- **Duplicates are refused.** A new `email` or `linkedin` that another person
  already has returns `409`, with `match_field`, `match_value` and
  `existing_person_ids`, as `POST /people` does. Nothing is written. Each new
  address in `email` is checked against every address other people hold; an
  address the person already holds is not checked again.
- **A login's email is not changed here.** When the person signs in with their
  contact email, any request that sets, replaces or removes `email` is refused
  with `403`, and nothing in it is written. Change it in the web app.
- **A key holding several links** (for example two `website` links) cannot be
  overwritten with one value: `400`. Remove it with `null`, or edit it in the
  web app.
- **`website` takes a web address**, checked as the web app checks it: a bare
  domain gains `https://`, and anything else (`ask Bob`, `javascript:…`) is a
  `400`.
- **A stored contact that is not a set of named channels** (text, a list or a
  number left by an import or the admin) refuses every contact change,
  removals included: `400`. Fix it in the admin first. An empty one (`null`,
  `""`, `[]`) counts as no channels, so channels can be added to it, and a
  `note` on its own is still written.
- **`note`** is written to the person's feed whenever you send it, even when
  no contact detail changed.

---

### `POST /api/v1/holons` — auth: tokenBearer

One call to create a holon of **any class**: a gathering (including a subclass such as
Gathering 2027), a camp, an experience, a quest, a mission, an action, or any class staff
configure later. It makes the same record the web app's create pages make, through the same
code: the holon on its own stage (a journey and a step), with a creation note marked
`— via API`. Ask `GET /api/v1/holons/{holon_id}/creatable` (below) first: it lists exactly
what this call will accept beneath a parent.

| Field | Type | Notes |
|---|---|---|
| `metis_class` | string | The class slug, e.g. `the-gathering-2027`, `camp_mx2026`, `quest`. |
| `parent_id` | integer | The parent holon. Required for every class but a top-level Organisation. |
| `name` | string | Required, at most 255 characters after trimming. A name that would slug to a word reserved for site navigation (`org`, `public`, `welcome`, …) is a 400. |
| `description` | string, optional | Sanitised as rich-text HTML. |
| `journey`, `step` | string, optional | The holon's own stage: one of its class's journeys, and a step on it. Omit `journey` for the class's own; omit `step` for the journey's `default_step` (the creatable read gives it). |
| `responsible_person_id` | integer, optional | Who is responsible for it. Omit for yourself. They must be on the parent's team (or a team above it, or be a global editor). |
| `follow_up_after` | date, optional | Due date on its stage. |
| `links`, `info_fields`, `locations`, `spheres` | optional | Same rules as `POST /holons/{holon_id}/update`. |
| `allow_duplicate` | boolean, optional | Create even when it would be a duplicate (below). Default false. |

Each refusal writes nothing. They are, broadly in the order checked:

1. `400` for an unknown `metis_class` or no `parent_id`; `404` when you cannot see the
   parent; `400` for a `responsible_person_id` naming no Person with a login.
2. `400` `class_not_creatable` for the abstract root class, and for a class made elsewhere: Asks and Coherence events on their
   own pages (they set up more alongside the holon), outreach networks and lists by the
   Outreach app, clients from their tenant's page, tenants and domains in tenant setup.
3. `400` when the parent's class does not allow the class beneath it. A subclass of an
   allowed class is allowed: a parent allowing Local Gathering allows Gathering 2027.
4. `403` when the class's creation gate does not admit you: by default, you are on the
   parent's team or a team above it, or you have global edit access.
5. `400` when the responsible person (yourself, when you name nobody) is not on the parent's
   team, code `responsible_cannot_edit`, naming the team to join; then `400` for the name, a journey
   or step not on offer (the message lists them), links, locations, spheres or info fields. A
   required info field missing is a `400`: a gathering needs its `timezone`, as on the web
   page.
6. `409` for a duplicate: a holon **of the same kind** under the same parent with the same
   name (case-insensitively) or the same value for any link key you sent. A subclass counts
   as its kind (a `camp_mx2026` is a camp), but a camp and an experience may share a name.
   The response carries `match_field`, `match_value` and `existing_holon_ids`. Retrying a
   call therefore finds the holon instead of making a twin; send `allow_duplicate: true` when
   you truly want a second one.

**Response 201:** `{holon: HolonPublic}`, as `GET /holons/{holon_id}` reads it.

**A top-level Organisation:** leave out `metis_class` and `parent_id` (or send
`metis_class: "organisation"` with no parent). Anyone signed in may create one, and duplicates
are checked against every organisation, not one parent's children; `allow_duplicate` does not
apply, so a second organisation of the same name is always refused. To add people to a new
holon, use `POST /api/v1/holons/{holon_id}/memberships:bulk-add` with a journey from
`GET /api/v1/holons/{holon_id}/journeys`.

`POST /api/v1/camps`, `POST /api/v1/experiences` and `POST /api/v1/actions` run the same
checks, each keeping its own fields and fixed class.

---

### `GET /api/v1/holons/{holon_id}/creatable` — auth: tokenBearer

What you may create beneath this holon with `POST /api/v1/holons`, read by the same rules
that call checks, so a class listed here is one it accepts. The API counterpart of the web
create form's class picker: ask before creating instead of guessing a class.

**Response 200:** `{parent_id, classes: [...]}`, each class with:

- `slug` and `label`: send the slug as `metis_class`;
- `journeys`: the journeys its stage may start on, each with its active `steps` in order and
  its `default_step`, the step a create starts on when it sends none (a class may name one
  other than the first). The first journey is the default;
- `info_fields`: `{key, label, type, required}` for each field a create may set;
  `required: true` marks one the create is refused without (a gathering's `timezone`).
  `GET /api/v1/classes/holon/{slug}` describes each field's values.

Classes made elsewhere (Asks, Coherence events, outreach networks and lists, clients, tenants,
domains)
are never listed. An empty list means you may create nothing there. `404` when you cannot
see the holon.

---

### `GET /api/v1/holons` — auth: tokenBearer

Generic holon discovery. At least one of `q`, `class` or `link` must be provided.

| Param | In | Required | Description |
|---|---|---|---|
| `q` | query | no | Case-insensitive name **or description** substring |
| `class` | query | no | Active holon class slug, e.g. `organisation`, `camp`, `experience`. Matches that class and its whole subtree (e.g. `class=camp` also reaches `camp_pt2026`, `camp_mx2026`, etc.). |
| `class_exact` | query | no | `true`: with `class`, match that class only, not the classes that inherit from it. Without `class` it is a `400`. |
| `parent` | query | no | Filter by parent Holon PK (e.g. the owning Camp for experiences) |
| `link` | query | no | A URL: only holons holding it in `links`. Scheme and host case, a trailing slash and a default port are ignored; the query and the `#fragment` are not, so `…/camps/#camp-kaizen` and `…/camps/#camp-audax` are different links. A slot holding a list of links matches too. URL-encode the `#` as `%23`. |
| `link_key` | query | no | With `link` only: match that one slot (e.g. `source`). A key with `__` or other characters outside letters, digits, single `_` and `-` is a 400. |
| `sort` | query | no | `name` (default), `latest` (created desc), or `updated` (updated desc); all deterministic with a PK tie-breaker |
| `created_after` / `updated_after` | query | no | ISO-8601 timestamps; strictly-after filters for polling / incremental sync |
| `limit` | query | no | Default 100, max 100 |
| `offset` | query | no | Page offset — increment by `limit` until `has_more` is `false` |

**Response 200:** `{query, class, parent, link, link_key, limit, offset, count, has_more, items: [HolonPublic]}` —
`HolonPublic` now includes `created_at` and `updated_at`. Invalid class slugs or sort values
return a validation error rather than being ignored. The live schema at `/api/v1/openapi.json`
remains authoritative.

---

### `GET /api/v1/holons/{holon_id}` — auth: tokenBearer

Retrieve one holon by integer PK. Returns 404 if not found.

---

### `GET /api/v1/holons/{holon_id}/info-progress` — auth: tokenBearer

How much of a holon's information is filled in, chapter by chapter (a chapter is a field
group marked `progress`; see [Additional fields → Chapters](../metis_apps/metis/info-fields.md)).
Computed when asked, never stored; an empty list for a holon without chapters. 404 as for
`GET /api/v1/holons/{holon_id}`.

---

### `GET /api/v1/holons/by-slug/{slug}` — auth: tokenBearer

Retrieve one holon by slug. Returns 404 if not found.

---

### `POST /api/v1/holons/{holon_id}/update` — auth: tokenBearer

Edit a holon's core fields, locations/spheres, per-class custom fields
(`info_field_groups`), and/or journey assignments. Partial update: only fields
present in the request body are touched.

| Param | In | Required | Description |
|---|---|---|---|
| `holon_id` | path | yes | Holon PK |

**Request body (all fields optional):**

| Field | Type | Notes |
|---|---|---|
| `name` | string | Rejected if the holon's type marks `name` read-only (e.g. `domain`, `event`), or if empty after trimming. |
| `description` | string | Sanitized as rich-text HTML (same allowlist as the web editor). |
| `links` | object (string→string) | **Replaces the whole set: send every link you want kept.** Sending only `{"source": …}` removes a `website` a person added; read the holon, merge, then write. Empty/whitespace-only values are dropped. A key outside letters, digits, single `_` and `-` is a 400. |
| `locations` | array of strings | ISO country codes. 400 if any code is invalid. |
| `spheres` | array of integers | Sphere PKs. Must be active spheres. 400 if any id is invalid or inactive. |
| `info_fields` | object (string→any) | Keyed by an `info_field_groups` field `key` for the holon's class (discoverable via `GET /classes/holon/{type}`, inherited fields included). `POST /experiences` takes the same `info_fields`. 400 on an unknown key, a `slideshow`-type key, or a malformed `select`/`video` value. A `place` field takes one of the gathering's place `id`s, listed by [`GET /holons/{holon_id}/places`](#get-apiv1holonsholon_idplaces--auth-tokenbearer). A `slideshow` field's photos are files rather than values — add them with [`…/slideshows/{field_key}/photos:add`](#post-apiv1holonsholon_idslideshowsfield_keyphotosadd--auth-tokenbearer). A `select`-type field is **multi-value**: its value must be a JSON array of strings (e.g. `["Dancing and music", "Inner Development"]`), even to set a single tag — there is no single-value select. Any submitted value not in the field's `options` list is silently dropped rather than rejected, so double-check spelling against `GET /classes`. |
| `journey_ids` | array of integers | Full replace of the holon's Journey assignments. Requires global edit access (see Permissions). 400 if any id is invalid. |
| `public_fields` | object (string→boolean or null) | Which of the holon's info fields show on its public page, keyed by field `key`: `true` shows, `false` hides, `null` drops the holon's own choice so the field follows its type's `public_visible` again. A **merge**: keys not sent keep their choice. A value equal to the type's setting is the same as `null`, so only differences are stored. 400 naming the key when it is not one of the holon's info fields, and 400 for a holon whose type has no public page; either refuses the whole update. A value that is not a JSON `true`, `false` or `null` (`"yes"`, `1`) is a `422`. The holon's response carries the stored choices as `public_fields` (`{}` when it has none). |

**Behavior:**
- `locations`/`spheres`/`info_fields` all live in the holon's `infos` JSON column and are merged into one update.
- The `changes` object in the response reports only fields that actually changed, `{old, new}` per field.

**Response 200:** `{holon: HolonPublic, changes}`.

**Permissions:** the caller must be able to edit the holon (`can_edit_holon`) for
any field. `journey_ids` additionally requires global edit access — journeys are
a class-catalog concern, not a per-holon one, matching the web UI's stricter
gate on the Journeys field.

**Errors:** `400` (validation failures per field above), `403` permission
denied, `404` not found.

---

### Moving an action or a mission

`POST /holons/{holon_id}/update` never changes a holon's parent; moving is its own pair of
calls, for any holon class. First ask where it may go with
`GET /api/v1/holons/{holon_id}/move-options`: `{holon_id, options}`, each option
`{id, name, class_slug, parent_id, is_current}`. For an action, its quest and that quest's
missions come first, then each other quest you may add an action to, followed by its
missions. A tenant root (a holon that can have no parent) gets an empty list. Only a
superuser is offered another tenant's places, and not even a superuser for a holon that
something inside it ties to its tenant.

Then `POST /api/v1/holons/{holon_id}/move` with `{"parent_id": <one of the options>,
"note": "why it moves"}`. The `note` is required and ends the move's record in the holon's
feed ("Parent changed: A → B (…): <note>"). Only the parent changes: stage, journey, due
date, description, comments and history stay, and a mission moves with its actions. The
answer is the holon as `GET /api/v1/holons/{holon_id}` shows it, with its new `parent_id`.

Who may move what where: you are on the holon's team (or a team above it, or a global editor;
being able to edit a plain organisation is not enough), and you may create its class beneath the
new parent (the rule `POST /api/v1/holons` checks); a move into another tenant is for
superusers only, and not for a holon tied to its tenant. A parent off the list is a `400`
"It can't be moved there."; one you
cannot see is a `404`; a holon whose team you are not on is a `403`. When the holon's responsible
person is not on the new parent's team, the move is refused with `400`
`responsible_cannot_edit`, naming the team to join; send `responsible_person_id` with
someone who can, and the holon moves with them responsible, in one call. Naming a new
responsible person while the holon stays where it is is refused with `400`, because nothing
moves: a quest, mission or action changes its responsible person through
`POST /api/v1/holons/{holon_id}/lifecycle/update`.

---

### Filtering actions

`GET /api/v1/actions` lists the caller's open actions by default. Four filters narrow it
to what a planning tool asks for, and they combine:

- `person` (a Person PK): the actions that person is linked to through a membership on the
  action, whoever is responsible. Add `step` (a step slug, such as `waiting-on-them`) to keep
  only those where that person's membership is on that step. The person does not need a
  login.
- `info_field` (`<key>:<value>`): the actions whose declared info field holds that value,
  such as `commitment:true` for a [`checkbox`](../metis_apps/metis/info-fields.md) field.
  `GET /api/v1/quests` takes the same filter, such as `focus:true`.
- `finished_since` (a date): the actions that reached a finished step on or after that day,
  for "what got done today".

Each action in the answer carries its linked `people`, its `info_fields` and `finished_at`.
The exact rules, defaults and error codes are in each parameter's description in the live
schema (`/api/v1/openapi.json`, `/api/v1/docs`).

---

### `GET /api/v1/holons/{holon_id}/places` — auth: tokenBearer

The places an experience under this holon can be at: the places of the gathering the
holon belongs to (the holon itself when it is a gathering). An experience's **Where**
is an info field of type `place`; send one of these `id`s as `info_fields.where` on
`POST /api/v1/experiences` or `POST /api/v1/holons/{holon_id}/update`. A name, or any
other value, is refused.

| Param | In | Required | Description |
|---|---|---|---|
| `holon_id` | path | yes | The camp or gathering the experience is (or will be) under |

**Response 200:** `{gathering_id, places}`; each place is `{id, name, slug, description, map}`,
A–Z by name. The gathering need not be published. A holon under no gathering gives
`{"gathering_id": null, "places": []}`.

```bash
curl -s -H "Authorization: Bearer $TOKEN" \
  "$BASE/api/v1/holons/1259/places"
```

**Errors:** `404` when the holon does not exist or the caller cannot view it.

---

### `GET /api/v1/holons/{holon_id}/slideshows/{field_key}` — auth: tokenBearer

Read a holon's slideshow photos, in display order.

A **slideshow** is an info field whose value is images rather than a JSON value.
You recognise one in `GET /api/v1/classes`: its field definition carries
`"type": "slideshow"`. Because the photos are files, they are not set through
`info_fields` on `…/update` — these four operations are where they are managed.

| Param | In | Required | Description |
|---|---|---|---|
| `holon_id` | path | yes | Holon PK |
| `field_key` | path | yes | The info field's `key` |

**Response 200:** `{holon_id, field_key, label, max_photos_per_request, allowed, count, photos}`.
Each photo is `{id, url, position, content_type, size_bytes, width, height, original_name}`.

- `id` is the handle `:reorder` and `/remove` take. `url` is derived from storage
  on every read and is **not** a durable identifier — do not store it as one.
- `position` is zero-based and dense: removing a photo renumbers the rest.
- `allowed` is the same sentence the web app shows under its file picker, so a
  client never has to restate the limits.

```bash
curl -s -H "Authorization: Bearer $TOKEN" \
  "$BASE/api/v1/holons/1259/slideshows/photos"
```

**Permissions.** All four operations — including this read — require the same
rights as `POST /holons/{holon_id}/update`: the caller must be able to edit the
holon. A read-only caller can still see the images through
`GET /api/v1/holons/{holon_id}` → `info_fields[field_key]`, which returns the
URLs but not the photo `id`s.

**Errors:** `403` permission denied; `404` when the holon does not exist, when
`field_key` is not a slideshow field on its class, **or when the caller cannot
view the holon at all** — a holon you may not see is indistinguishable from one
that does not exist.

---

### `POST /api/v1/holons/{holon_id}/slideshows/{field_key}/photos:add` — auth: tokenBearer

Add one or more photos to the end of a slideshow. `multipart/form-data`; repeat
the `photos` field once per file.

| Param | In | Required | Description |
|---|---|---|---|
| `holon_id` | path | yes | Holon PK |
| `field_key` | path | yes | The slideshow field's `key` |
| `photos` | form-data | yes | 1–10 image files |

**All or nothing.** Every file is checked before any is stored, so if one file
is refused nothing is written — no rows and no uploaded bytes. Fix the offending
file and send the batch again.

**Limits.** Each file must be a GIF, JPEG, PNG or WEBP of at most 5 MB — the
`allowed` string in the response is the authoritative phrasing. At most **10
files per request**, because the whole multipart body has to fit inside the
server's upload limit; `max_photos_per_request` in the response carries the
number so you need not hardcode it. Send more photos as further requests; each
appends after the ones already there, in the order sent.

```bash
curl -s -X POST -H "Authorization: Bearer $TOKEN" \
  -F photos=@camp-01.jpg \
  -F photos=@camp-02.jpg \
  -F photos=@camp-03.jpg \
  "$BASE/api/v1/holons/1259/slideshows/photos/photos:add"
```

**Response 200:** the whole slideshow after the add, so you never need to re-read it.

**Errors:** `400` with the refusal's own message — which names what the file
actually is and what the field accepts — or when more files than the cap are
sent. `422` when the `photos` field is missing altogether (the field is
required, so this is caught before the request reaches the endpoint). `403`
permission denied; `404` as above.

---

### `POST /api/v1/holons/{holon_id}/slideshows/{field_key}/photos:reorder` — auth: tokenBearer

Set the display order.

**Request body:** `{"photo_ids": ["<id>", "<id>", ...]}` — **every** photo id
currently in the slideshow, each exactly once, in the order wanted. A partial
list, a duplicate, a missing id, or an id from another field is refused with
`400` and nothing moves. The complete list is required because a partial one
would have to invent a rule for where the photos it omits go.

```bash
curl -s -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"photo_ids":["3f2a…","9b71…","c04e…"]}' \
  "$BASE/api/v1/holons/1259/slideshows/photos/photos:reorder"
```

**Response 200:** the whole slideshow in its new order.

---

### `POST /api/v1/holons/{holon_id}/slideshows/{field_key}/photos/{photo_id}/remove` — auth: tokenBearer

Remove one photo and renumber the rest.

| Param | In | Required | Description |
|---|---|---|---|
| `photo_id` | path | yes | The photo's `id` from a read or an add |

An id that is not in **this** slideshow is a `404`, including an id belonging to
another of the same holon's fields — the scoping is deliberate.

```bash
curl -s -X POST -H "Authorization: Bearer $TOKEN" \
  "$BASE/api/v1/holons/1259/slideshows/photos/photos/3f2a…/remove"
```

**Response 200:** the whole slideshow after the removal.

---

### `GET /api/v1/classes` — auth: tokenBearer

Discover active object classes and API-safe capability config. Use `object_kind=holon`
to list Holon classes. Existing Holon payloads still return the class slug as
`type`; they do not embed class config.

Only classes with `is_active: true` are listed here. A class can be retired
(`is_active: false`) while objects already assigned to it remain on it — their
`type` will still show the retired slug, but that slug will not appear in this
list and `GET /classes/{object_kind}/{slug}` will 404 for it. Treat an unknown
`type` as "retired class", not an error.

`config` is the class's configuration with inherited keys filled in, limited to
API-safe keys (the live schema's `MetisClassPublic.config` names them). A key the
class does not set itself comes from the nearest ancestor class that sets it.
Keys are not merged: a key the class does set, even to an empty list, replaces
every ancestor's value. That is the rule saving applies to `info_field_groups`.

For holon classes, `config.info_field_groups` is the schema of custom per-class
fields (grouped, each with `key`/`type`/`label`/`options`/etc.) that `info_fields`
accepts, keyed by `key`, on `POST /holons`, `POST /holons/{holon_id}/update` and
`POST /experiences` for a holon of that class. A holon's class is its `type`, so
`GET /classes/holon/{type}` lists the fields that holon takes.

`config.allowed_child_class_slugs` lists the classes that may be created beneath
a holon of this class: a listed class or any class under it. The value here is
already resolved through the parents, so an empty or absent
`allowed_child_class_slugs` in this response allows nothing, for staff too. In a
class's own config (edited in Django admin; info fields can also be added with
`POST /classes/{object_kind}/{slug}/info-fields`) an absent key means the class inherits its
parent's list. A class that sets its own list does not get its parent's: the own
list replaces the inherited one, so to allow one more child class, copy the list
the class shows now and add to it.

That wider rule (a listed class or any class under it) is what a create checks.
What a page offers can be narrower: the camp and experience create pages, the
Events section and the create-child page in the CRM, `POST /api/v1/camps` and
`POST /api/v1/experiences` offer only the listed classes themselves that are
active, not every class under a listed one. Audax's add-action page offers every
active action class the list allows, subtypes of a listed class included.

`parent_slug` is the class this one inherits from (null for a class with no
parent), and `ancestors` lists every class it inherits from, nearest first, not
including itself. Config, info fields and journeys come down that chain. It can
include retired (`is_active: false`) classes, which `GET /classes/{object_kind}/{slug}`
does not return and, for holon classes, `GET /holons?class=` does not accept.

`journeys` is the class's effective journey catalog (own plus inherited, in
catalog order) — what every holon of the class offers, but not the whole offer
for any one holon: a journey can also be assigned to a single holon. For what a
given holon accepts, call `GET /holons/{holon_id}/journeys`. Each entry is a
`JourneyListItem` (see `GET /journeys` below); use `GET /journeys/{slug}` for a
journey's steps.

| Param | In | Required | Description |
|---|---|---|---|
| `object_kind` | query | no | Optional class scope, e.g. `holon` |

**Response 200:** `[MetisClassPublic]`

```json
{
  "object_kind": "holon",
  "slug": "event",
  "label": "Event",
  "plural_label": "Events",
  "description": "",
  "sort_order": 30,
  "is_system": true,
  "is_active": true,
  "parent_slug": "holon",
  "ancestors": ["holon"],
  "icon_url": null,
  "config": {"css_class": "holon-type-event", "hasAdditionalFields": true, "allowed_child_class_slugs": ["conversation_event", "quest"]},
  "journeys": [{"slug": "sponsorship", "name": "Sponsorship", "object_kind": "holon", "...": "..."}]
}
```

### `GET /api/v1/classes/{object_kind}/{slug}` — auth: tokenBearer

Retrieve one active object class. Returns 404 if not found or inactive. Carries
the same `parent_slug` and `ancestors` as the list, so one class's inheritance
chain can be read without listing every class.

### `POST /api/v1/classes/{object_kind}/{slug}/info-fields` — auth: tokenBearer

Add one info field to a class. It only adds: changing or removing a field stays in
Django admin.

- **Who may call it:** staff who may change classes in Django admin (a staff login with
  the change-class permission; every superuser has it). Anyone else gets 403.
- **Where the field goes:** into the group whose heading is exactly `group`, at its end.
  With no such group, a new group with that title is added at the end.
- **A class with no list of its own** starts from the list it inherits, then stops
  following its parent's later changes: lists replace down the class tree, so its own list
  becomes a copy of the inherited one plus the new field. Every class under this one that
  does not set its own list gets the field.
- **400** for a kind other than `holon` or `person`, a blank `group` or `label`, a
  malformed `key` or option, a `key` that is already a field of the class (its own or
  inherited), a `type` nothing registers (the message lists the known types), or a person
  field a person cannot have. **404** for an unknown or retired class.

| Field | Type | Notes |
|---|---|---|
| `group` | string | Heading of the group to add to. |
| `key` | string | Lower-case letters, digits and `_`, starting with a letter. |
| `label` | string | What the app shows as the field's name. |
| `type` | string | A registered info field type, e.g. `duration`. |
| `help_text` | string, optional | A line of help under the field. |
| `public_visible` | boolean, optional | Default `false`. |
| `options` | list, optional | For `select` / `choice`: strings, or `{"value", "label"}`. |

```json
{"group": "Planning", "key": "estimate", "label": "Estimate", "type": "duration"}
```

Response 200: `MetisClassPublic`, the class as `GET /classes/{object_kind}/{slug}` shows it.

---

### `GET /api/v1/journeys` — auth: tokenBearer

List every Journey with aggregate usage counts, for auditing the journey
catalog (e.g. spotting unused or redundant journeys). Each item reports
`step_count` and a `usage` object — aggregate totals only, not the underlying
rows.

Read **`usage.total`** for "is this journey in use": it counts every record
running the journey, so it stays correct as record types are added. The
per-type counts (`membership_count`, `relationship_count`,
`conversation_count`, `janussession_count`, `holon_count`) are broken out alongside it.
`holon_count` counts holons whose own lifecycle runs the journey (only the
holon lifecycle journey has any). `holon_direct_count` is
**not** part of `total` — a holon attached to a journey is offering it in its
catalog, not running it. Which holons those are, and which classes offer the
journey, is `used_by` on `GET /journeys/{slug}` (`offered_here` and `offered`).

To inspect the actual records, use
`GET /people/{person_id}/memberships`, `GET /holons/{holon_id}/memberships`,
or `GET /holons/{holon_id}/relationships`.

| Param | In | Required | Description |
|---|---|---|---|
| `metis_app` | query | no | Filter by owning MetisApp slug |
| `object_kind` | query | no | Filter by `applies_to` object kind, e.g. `holon` |
| `applies_to` | query | no | Filter by `applies_to` MetisClass slug |
| `is_conversation` | query | no | `true`/`false` — conversation vs. non-conversation journeys |
| `q` | query | no | Case-insensitive substring match on name or slug |
| `limit` | query | no | Default 50, max 200 |
| `offset` | query | no | Default 0 |

**Response 200:** `{count, limit, offset, has_more, items: [JourneyListItem]}`

```json
{
  "slug": "sponsorship",
  "name": "Sponsorship",
  "description": "",
  "metis_app_slug": "metis",
  "applies_to_slug": "camp",
  "applies_to_label": "Camp",
  "object_kind": "holon",
  "is_conversation": false,
  "public_visible": false,
  "config_flags": [{"key": "public-visible", "value": false, "is_set": false}],
  "step_count": 3,
  "usage": {
    "holon_direct_count": 1,
    "membership_count": 0,
    "relationship_count": 4,
    "conversation_count": 0,
    "janussession_count": 0,
    "holon_count": 0,
    "total": 4
  }
}
```

### `GET /api/v1/journeys/{slug}` — auth: tokenBearer

Retrieve one journey, including every step (ordered, archived steps included)
with per-step `usage` counts and their `total` — the signal for spotting
orphaned or stale steps. Returns 404 if not found.

**Response 200:** `JourneyListItem` fields plus `steps: [JourneyStepItem]`,
each step shaped as:

```json
{
  "slug": "proposal",
  "order": 1,
  "title": "Proposal",
  "goal": "",
  "success_criteria": "",
  "starter_message": "",
  "is_archived": false,
  "config_flags": [],
  "usage": {
    "membership_count": 0,
    "relationship_count": 1,
    "conversation_count": 0,
    "janussession_count": 0,
    "holon_count": 0,
    "total": 1
  }
}
```

---

### `GET /api/v1/journeys/{slug}/memberships` — auth: tokenBearer

Every Membership on this journey, across every holon it appears on. This is the
drill-down from the `usage.membership_count` above: the count says a journey is
in use, and this says by whom and where. It is the only way to reach those rows
when no holon class offers the journey any more, since there is then no holon to
ask `GET /holons/{holon_id}/memberships` about.

| Field | In | Type | Notes |
|---|---|---|---|
| `slug` | path | string | Journey slug. |
| `limit` | query | integer | Page size, 1–200. Default 50. |
| `offset` | query | integer | Zero-based offset of the first item. |
| `q` | query | string | Person name, description, or contact substring. |
| `step_slug` | query | string | Exact current step slug. |
| `follow_up` | query | string | `overdue`, `today`, `future`, or `none`. |
| `responsible_person_id` | query | integer | Person PK of the responsible person. |
| `sort` | query | string | `name` (default), `-name`, `follow_up_after`, `-follow_up_after`, `person_created`, `-person_created`. |

Filters combine with AND.

**Response 200:** `{count, limit, offset, has_more, items}`, each item:

```json
{
  "membership_id": 4021,
  "person": {"id": 88, "name": "Ada Lovelace", "...": "..."},
  "holon": {"id": 14, "name": "Analytical Engines Ltd", "...": "..."},
  "step_title": "Proposal",
  "step_slug": "proposal",
  "follow_up_after": "2026-10-01",
  "responsible_person": null
}
```

Unlike the holon- and person-scoped membership listings, each item names **both**
the person and the holon: the journey is what is fixed here, so neither side is
implied.

`count` is the size of *this page*, not a total — page with `offset` until
`has_more` is false to get the whole set. Do not compare `count` against
`usage.membership_count`: on any journey with more memberships than `limit`
(default 50) they differ for the ordinary reason that there are more pages.

**Permissions:** memberships on holons you cannot view are filtered out, so even
the full paged-through set can be smaller than `usage.membership_count`, which is
not permission-filtered.

**Errors:** `400` (unknown `sort` or `follow_up`), `404` unknown journey.

---

### `GET /api/v1/journeys/{slug}/relationships` — auth: tokenBearer

Every HolonRelationship on this journey — the same drill-down for
`usage.relationship_count`.

| Field | In | Type | Notes |
|---|---|---|---|
| `slug` | path | string | Journey slug. |
| `limit` | query | integer | Page size, 1–200. Default 50. |
| `offset` | query | integer | Zero-based offset of the first item. |
| `step_slug` | query | string | Exact current step slug. |

**Response 200:** `{count, limit, offset, has_more, items}`, each item carrying
`relationship_id`, `from_holon`, `to_holon`, `step_title`, `step_slug`,
`follow_up_after` and `responsible_person`.

**Permissions:** a relationship appears only when you can view **both** holons it
joins — either name would otherwise disclose the other.

**Errors:** `404` unknown journey.

---

### `GET /api/v1/journeys/{slug}/conversations` — auth: tokenBearer

Every recorded Conversation on this journey — the same drill-down for
`usage.conversation_count`.

| Field | In | Type | Notes |
|---|---|---|---|
| `slug` | path | string | Journey slug. |
| `limit` | query | integer | Page size, 1–200. Default 50. |
| `offset` | query | integer | Zero-based offset of the first item. |
| `step_slug` | query | string | Exact current step slug. |

**Response 200:** `{count, limit, offset, has_more, items}`, each item carrying
`conversation_id`, `event`, `participants`, `step_title`, `step_slug`,
`follow_up_after` and `responsible_person`.

**Permissions:** a conversation has no holon of its own, so it appears only when
you can view the Event holon it belongs to.

**Errors:** `404` unknown journey.

---

### Setting up a journey

A journey can be set up through this API alone, with no journey editor or Django admin.
The calls, in the order they are usually made (fields, limits and errors are in the live
schema, `/api/v1/docs`):

1. `POST /api/v1/journeys` creates it: a name, the class it applies to (`object_kind` and
   `class_slug`, e.g. `holon` / `action`), the app that owns it, and optionally a slug, a
   description and an owner holon. It starts with no steps.
2. `POST /api/v1/journeys/{slug}/steps` adds one step per call, last or at a `position`.
3. `POST /api/v1/journeys/{slug}/steps:reorder` sets the order by step slugs.
4. `POST /api/v1/journeys/{slug}/steps/{step_slug}/flags` sets a step's flags, e.g.
   `finished` on the steps where work is done, or the permission and publication flags.
5. `POST /api/v1/journeys/{slug}/uses:add` makes a type use it: `runs_on` (items of that
   type run on it as their own stage, so `GET /api/v1/holons/{holon_id}/creatable` offers
   it) or `offered` (the type offers it for people and links). `uses:remove` undoes one.

`POST /api/v1/journeys/{slug}/update` and `…/steps/{step_slug}/update` change a journey's
name, description or owner and a step's texts. A step is archived (`archived: true`), never
deleted: there is no delete call.

Who may make each call is who may do it in the app:

- creating a journey, choosing its owner, and adding or removing a use: global editors;
- editing a journey's texts and its steps: whoever may edit the journey in the app
  (global editors; the editors of the holon that owns it, while nothing outside that
  holon uses it; and, for a journey with no owner that exactly one holon carries and no
  type offers, that holon's editors);
- setting a step's flags: staff who may change journey steps.

Every call answers with the journey as `GET /api/v1/journeys/{slug}` shows it. These calls
take no `note`: each change is recorded in the journey's history, with who made it and
`api` as the channel. The app shows that history, with who and when, on the journey's
Configuration.

---

### `POST /api/v1/experiences` — auth: tokenBearer

Create an Experience (gathering-owned) under an owning holon — a Camp or a
Gathering.

**Request body:**

| Field | Type | Notes |
|---|---|---|
| `parent_id` | integer | PK of the owning holon. Must allow an experience-subtree class as a child, or 400. |
| `name` | string | Required, non-empty after trimming. |
| `description` | string | Required, non-empty after trimming. |
| `metis_class` | string, optional | An experience-subtree class slug allowed by `parent_id`. Omit to use the parent's default (first allowed experience class); 400 if the slug given isn't one of the parent's allowed classes. |
| `info_fields` | object (string→any), optional | Same validation as `POST /holons/{holon_id}/update`'s `info_fields` above — in particular, `select`-type fields (e.g. a `tags` field) are **multi-value**: submit a JSON array of strings even for a single tag. A value that isn't in the field's `options` is silently dropped rather than rejected. |
| `links` | object (string→string), optional | External links, e.g. `{"source": "<the page this came from>"}`. Same key rules as `POST /holons/{holon_id}/update`. |
| `allow_duplicate` | boolean, optional | Create even when it would be a duplicate (below). Default false. |

**Response 201:** `{experience: HolonPublic}`. The experience starts on the first step of its
class's own journey (the programme journey), which is not public.

The experience gets its starting background picture from its camp's or gathering's pool, as
one made on the web page does.

**Duplicates are refused, not merged:** an experience under the same parent with the same
name (case-insensitive) or the same URL in any submitted link key returns **409**
`{match_field, match_value, existing_holon_ids}` and writes nothing. Send
`allow_duplicate: true` to create it anyway.

**Permissions:** the same checks as `POST /api/v1/holons` with an experience class: anyone
the class's creation gate admits on the parent (by default its team, or a global editor).

**Errors:** `400` (empty name/description, disallowed/unknown `metis_class`,
parent config allows no experience class, invalid `info_fields`), `403`
permission denied on parent, `404` when the parent does not exist or you cannot see it,
`409` duplicate.

---

### `POST /api/v1/experiences/{experience_id}/logo` — auth: tokenBearer

Upload and set (or replace) an Experience's logo image. The logo is a display
override: it takes precedence over the background image auto-assigned from the
owning camp/gathering's pool, so this is how a caller pins a specific image
instead of accepting the automatic draw.

Send `multipart/form-data` with a single `logo` file part.

| Field  | In   | Type | Notes |
|--------|------|------|-------|
| `experience_id` | path | integer | PK of the Experience holon. |
| `logo` | form | file | Required. `image/jpeg`, `image/png`, `image/gif` or `image/webp`, at most 5 MB. |

**Response 200:** `{experience: HolonPublic}` — `logo_url` reflects the new image.

**Permissions:** the caller must be able to edit the Experience's content
(`can_edit_holon_content`).

**Errors:** `400` (unsupported content type, larger than 5 MB), `403` permission
denied, `404` experience not found.

Works on any holon, not only experiences; `POST /api/v1/holons/{holon_id}/logo` below is the
general endpoint.

---

### `POST /api/v1/holons/{holon_id}/logo` — auth: tokenBearer

Upload and set (or replace) the logo of any holon: a camp, a gathering, an organisation, an
experience. Send `multipart/form-data` with a single `logo` file part.

| Field  | In   | Type | Notes |
|--------|------|------|-------|
| `holon_id` | path | integer | Holon PK. |
| `logo` | form | file | Required. `image/jpeg`, `image/png`, `image/gif` or `image/webp`, at most 5 MB. |

**Response 200:** `{holon: HolonPublic}` — `logo_url` reflects the new image.

**Errors:** `400` (unsupported content type, larger than 5 MB), `403` if the caller may view
but not edit the holon, `404` if it does not exist or the caller may not view it.

---

### `POST /api/v1/camps` — auth: tokenBearer

Create a Camp under a gathering, on a step of one of the camp's own journeys — the same
record and creation note the web app's **Create a camp** page makes. The camp carries its
stage itself; no relationship to the gathering is written.

| Field | Type | Notes |
|---|---|---|
| `parent_id` | integer | The gathering (or other holon whose class allows a camp child — a parent allowing none is a 400). A parent the caller cannot view is a 404. |
| `name` | string | Required, at most 255 characters after trimming. |
| `description` | string, optional | Sanitised as rich-text HTML. |
| `journey` | string | **Required, no default.** The journey the camp starts on: one of the camp class's own journeys (its lifecycle), so a crawler never files a camp on the wrong one by default. A request without `journey`, or with one the class does not run, is refused with a 400 listing the class's journeys. |
| `step` | string, optional | A step slug on that journey. Omit for its first active step. |
| `metis_class` | string, optional | A camp class the parent allows. Omit for the parent's first. |
| `links` | object (string→string), optional | e.g. `{"source": "https://example.org/camps/#camp-kaizen"}`. Same key rules as `POST /holons/{holon_id}/update`. |
| `info_fields` | object, optional | Validated against the camp class, as on update. |

**Response 201:** `{camp: HolonPublic}`.

**Duplicates are refused, not merged:** a camp under the same parent with the same name
(case-insensitive) or the same URL in any submitted link key returns **409**
`{match_field, match_value, existing_holon_ids}` and writes nothing. The same name under
another gathering is not a duplicate. The check is not a lock: two requests for the same camp
at the same moment can both succeed, so after a timeout, look the camp up by its link before
retrying.

**Permissions:** anyone who may create a child of the parent — anyone who can edit it (global
editors, or its team).

**Errors:** `400` (empty or reserved name, bad link key, journey missing or not on offer,
unknown step, disallowed class, invalid `info_fields`), `403`, `404` parent not found, `409`.

---

### Syncing an external site

A client keeping METIS in step with an outside website (a gathering's own site, say) runs the
same loop every time. The site's URL for each record is its identity: store it as
`links.source`.

1. **First run: create.** `POST /api/v1/camps` (and `POST /api/v1/experiences` under each camp)
   with `links.source`. An experience starts on its programme journey's first step, which is not
   public; a camp starts on the `step` you name, or its journey's first step. **Publish** by
   moving the record itself to a public step: `POST /api/v1/holons/{holon_id}/lifecycle/update`
   sending `step_slug` and the required `note` (for example `"note": "sync: published"`). A
   camp, an experience or a gathering carries its stage itself; only someone who can edit its
   parent (the gathering's team, for a camp) may move it, and anyone else gets a 403.
2. **Later runs: find, then update.** `GET /api/v1/holons?link=<source>&link_key=source` finds the
   METIS record for a site record, then `POST /api/v1/holons/{id}/update` overwrites it.
   **`links` replaces the whole set**: read the holon, merge your `source` into its existing
   links, then write, or a link a person added is lost. Update takes one URL per key, so a holon
   holding several links under any one key (a list in `GET` responses) cannot be written back
   through the API at all: for such a holon, **do not send `links`** — sending any set replaces
   them all — and change its links in the web app. A camp's logo:
   `POST /api/v1/holons/{id}/logo`.
3. **Removal.** When a record disappears from the site, move it to a step that is not public,
   such as a **Cancelled** step on its journey, with the same `lifecycle/update` call. It leaves the public programme and
   keeps its history; moving it back to a public step restores it. A cancelled camp takes its
   experiences off the programme with it.
4. **A record that predates the client.** A camp created by hand may be named differently from
   the site ("Camp Audax - USA 2026" against "Camp Audax"), so neither the name check nor the
   lookup finds it, and the first run would create a second one. Before the first run, give
   such records their `links.source` (merging their existing links).

---

### `GET /api/v1/responsible` — auth: tokenBearer

Unified worklist across Membership (person-side) and HolonRelationship (holon-side)
follow-up assignments, ordered by `follow_up_after` ascending (items with no date sort last).

The two kinds are not forced into one shape: `kind="person"` items carry `person`+`holon`;
`kind="holon"` items carry `from_holon`+`to_holon`.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `responsible` | query | no | — | Filter by responsible Person PK |
| `type` | query | no | all | Comma-separated subset of `person` and registered holon class slugs. `person` selects Membership items; each holon class selects HolonRelationship items involving that class or any descendant class. |
| `when` | query | no | none | Comma-separated subset of `overdue`, `today`, `future`. Omitted = no date filter (includes undated). When set, undated items are excluded. |
| `limit` | query | no | 100 | Max 100 |
| `offset` | query | no | 0 | Page offset |

**Response 200:**
```json
{
  "count": 2, "limit": 100, "offset": 0, "has_more": false,
  "items": [
    {
      "kind": "person", "id": 34, "follow_up_after": "2025-03-24",
      "journey_name": "Contact", "step_title": "Invited",
      "responsible_person": {"id": 7, "name": "Victor", ...},
      "person": {"id": 32, "name": "Alice", ...},
      "holon": {"id": 1, "name": "Global", ...}
    },
    {
      "kind": "holon", "id": 9, "follow_up_after": "2025-03-26",
      "journey_name": "Partnership", "step_title": "Negotiating",
      "responsible_person": null,
      "from_holon": {"id": 4, "name": "Summit Camp", ...},
      "to_holon": {"id": 11, "name": "Beta Inc", ...}
    }
  ]
}
```

`journey_name`, `step_title`, `follow_up_after`, and `responsible_person` are `null` when not set.

**Errors:** `400` if `type` or `when` contains an unrecognised value.

---

### `GET /api/v1/people/{person_id}/memberships` — auth: tokenBearer

List all memberships for a person, ordered by journey name then holon name.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `person_id` | path | yes | — | Person PK |
| `limit` | query | no | 50 | Max 200 |
| `offset` | query | no | 0 | Page offset |

**Response 200:** `{count, limit, offset, has_more, items: [{membership_id, holon, journey_name, journey_slug, step_title, step_slug, follow_up_after, responsible_person}]}`

`responsible_person` is a full PersonPublic object or `null`.

**Errors:** `404` if person not found.

---

### Note kinds

Every note listed by this API carries a `note_type`:

| `note_type` | Means |
|---|---|
| `flow` | Activity: a record of something that happened, such as a step change, a message sent or a person created |
| `comment` | Comment: free text a person (or an agent) wrote |
| `convo` | A conversation's note |
| `chat` | A chat line |

Every call that takes a `note` body also takes an optional `note_kind`: `"activity"` (the
default) or `"comment"`. Send `"comment"` when the note is free text — what you were told,
what you think, why something matters. Leave it out for a record of a send or a change
("connection request sent", "message sent", "Step set to …"): those stay Activity. METIS
does not read the text to decide; only the caller knows. The calls: `POST /api/v1/people`,
`POST /api/v1/people/{person_id}/update`, `POST /api/v1/memberships/{membership_id}/update`,
`POST /api/v1/relationships/{relationship_id}/update`,
`POST /api/v1/holons/{holon_id}/lifecycle/update`, and each item of
`POST /api/v1/holons/{holon_id}/memberships:bulk-add`,
`POST /api/v1/holons/{holon_id}/relationships:bulk-add` and
`POST /api/v1/outreach/lists/{list_id}/candidates:bulk-add` ([Outreach](outreach-PLAYBOOK.md)).
METIS's own records, such as "Person created", are always Activity.

---

### `GET /api/v1/people/{person_id}/notes` — auth: tokenBearer

List notes on a person's memberships, and the Activity and Comment notes on the person,
newest first.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `person_id` | path | yes | — | Person PK |
| `limit` | query | no | 50 | Max 200 |

**Response 200:** `{count, limit, items: [{id, body, note_type, created_at, author_person}]}`

`author_person` is a full PersonPublic object or `null`.

**Errors:** `404` if person not found.

---

### `GET /api/v1/people/{person_id}/contributor-profiles` — auth: tokenBearer

A person's contributor profiles: their newest signed-in answer to each ask set as a gathering's contributor profile ([Asks](../metis_apps/ask/asks.md#a-gatherings-contributor-profile)), only for asks whose answers you may read. Fields and descriptions are in the live schema.

**Errors:** `404` if person not found or not visible to you.

---

### `GET /api/v1/holons/{holon_id}/memberships` — auth: tokenBearer

List all memberships in a holon, ordered by journey name then person name.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `holon_id` | path | yes | — | Holon PK |
| `q` | query | no | — | Person name, description, or contact substring |
| `journey` | query | no | — | Exact Journey slug |
| `step_slug` | query | no | — | Exact current step slug |
| `responsible_person_id` | query | no | — | Exact responsible Person PK |
| `follow_up` | query | no | — | `overdue`, `today`, `future`, or `none` |
| `sort` | query | no | `name` | `name`, `-name`, `follow_up_after`, `-follow_up_after`, `person_created`, or `-person_created` |
| `limit` | query | no | 50 | Max 200 |
| `offset` | query | no | 0 | Page offset |

`person_created` orders by the **Person's** `created_at` (oldest first; prefix `-` for newest
first) — when the contact entered METIS, not when they joined this holon. See the note under
`GET /api/v1/people`: memberships carry no timestamp, so join order is not available here.

**Response 200:** `{count, limit, offset, has_more, items: [{membership_id, person, journey_name, journey_slug, step_title, step_slug, follow_up_after, responsible_person}]}`

**Errors:** `404` if holon not found.

### `GET /api/v1/holons/{holon_id}/journeys` — auth: tokenBearer

The journeys this holon offers: its class catalog plus any journey assigned to
this holon alone. `offered_by` is `class` or `holon` accordingly. This, not
`GET /classes/holon/{slug}` → `journeys`, is the set the membership endpoints
validate a journey slug against.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `holon_id` | path | yes | — | Holon PK |
| `object_kind` | query | no | — | `person` or `holon`; omitted returns both |

Person journeys come first, then holon (relationship) journeys, each in offer
order: class catalog first, then the holon's own additions by name.
Conversation journeys are never listed. Not paged.

**Response 200:** `{count, items: [HolonJourneyItem]}` — a `JourneyListItem`
plus `offered_by`.

**Errors:** `404` if holon not found or not viewable.

---

### `POST /api/v1/holons/{holon_id}/memberships:bulk-add` — auth: tokenBearer

Create 1–500 exact `(person, holon, journey)` Memberships with per-item
outcomes. The Journey must be one the Holon offers — its class catalog **plus**
any journey assigned to that holon directly, which is exactly what
`GET /holons/{holon_id}/journeys` returns — and permit bulk addition. Requires
**Team member** on the holon. A later exact retry returns `already_present`; clients
should not issue overlapping bulk writes for the same Holon. See the
[Outreach API playbook](outreach-PLAYBOOK.md) for the primary client use case;
the live schema defines all fields and errors.

---

### `GET /api/v1/holons/{holon_id}/relationships` — auth: tokenBearer

List holon relationships where the holon appears as `from_holon` or `to_holon`.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `holon_id` | path | yes | — | Holon PK |
| `journey` | query | no | — | Exact journey slug |
| `step_slug` | query | no | — | Exact current step slug |
| `direction` | query | no | `either` | `from` (this holon is `from_holon`), `to` (it is `to_holon`) or `either`. Anything else is a `400` |
| `limit` | query | no | 50 | Page size, max 200 |
| `offset` | query | no | 0 | Page offset — increment by `limit` until `has_more` is `false` |

Filters combine with AND. A relationship is included only when the caller can
view both holons.

**Response 200:** `{count, limit, offset, has_more, items: [{relationship_id, from_holon, to_holon, journey_name, journey_slug, step_title, step_slug, follow_up_after, responsible_person}]}`.
Group by `journey_slug`, not `journey_name`: names are not unique.

**Errors:** `404` if holon not found; `400` for a `direction` other than `from`, `to` or
`either`, or a query parameter the endpoint does not take.

---

### `POST /api/v1/holons/{holon_id}/relationships:bulk-add` — auth: tokenBearer

Create 1–500 HolonRelationships from this holon, with per-item outcomes. The
Journey must be a holon journey offered by **either** side — this holon or the
target — which is what `GET /holons/{holon_id}/journeys?object_kind=holon`
returns for each.

A holon pair has at most one relationship, and direction carries no meaning. So
the pair is checked **both ways**: if the two holons are already related in
either direction the item returns `already_present` with the existing
relationship and *its* journey, and nothing is changed — re-running a batch is
safe. An existing link on a different journey is reported, never moved; use
`POST /relationships/{relationship_id}/update` to move it. `already_present`
writes nothing at all — including any `note` sent for that item — so re-running
a batch with fresh notes records none of them.

The target must be one you can view; one you cannot is refused exactly like a
holon that does not exist. Permission is edit access on the path holon. Each new
relationship gets a note — the item's own, or the standard "Relationship
created" one. Clients should not issue overlapping bulk writes for the same
Holon. The live schema defines all fields and errors.

---

### `GET /api/v1/holons/{holon_id}/notes` — auth: tokenBearer

List notes referencing a holon (directly, via its memberships, or via its relationships), newest first.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `holon_id` | path | yes | — | Holon PK |
| `limit` | query | no | 50 | Max 200 |

**Response 200:** `{count, limit, items: [{id, body, note_type, created_at, author_person}]}`

**Errors:** `404` if holon not found.

---

### `POST /api/v1/relationships/{relationship_id}/update` — auth: tokenBearer

Record an update on an existing holon relationship: a required note, plus an optional
follow-up date change, an optional change of responsible person, and an optional journey
step move. All changes are applied atomically.

| Param | In | Required | Description |
|---|---|---|---|
| `relationship_id` | path | yes | HolonRelationship PK |

**Request body:**

| Field | Type | Required | Notes |
|---|---|---|---|
| `note` | string | yes | Stored verbatim (trimmed). Must be non-empty. |
| `follow_up_after` | date / null | no | ISO `YYYY-MM-DD` to set, `null` to clear. Omit to leave unchanged. |
| `responsible_person_id` | integer / null | no | Person with a user account; `null` clears responsibility. Omit to leave unchanged. |
| `step_slug` | string | no | Active step slug on the relationship's current journey. |
| `advance_step` | boolean | no | Move to the next active step in the current journey. |

`step_slug` and `advance_step: true` are mutually exclusive.

**Behavior:**
- `step_slug` must name a non-archived step on the relationship's existing journey.
- `advance_step: true` moves to the next active step by `(order, pk)`; the first active step when no current step is set.
- The `changes` object in the response reports what actually changed (never augments the note text).

**Response 200:** `{relationship, note, changes}` where `changes` reports `current_step` (by slug), `follow_up_after` (ISO dates) and/or `responsible_person_id` (Person PKs; `old` is `null` when the previous responsible has no linked Person) as `{old, new}`. Empty when nothing changed.

**Permissions:** a caller who can edit either holon side may update the relationship.

**Errors:** `400` (empty note, malformed date, invalid step_slug, both step controls supplied, no next step, unknown `responsible_person_id` or a Person with no user account), `403` permission denied, `404` not found.

---

### `POST /api/v1/memberships/{membership_id}/update` — auth: tokenBearer

Record an update on an existing person membership: a required note, plus an optional
follow-up date change, an optional journey step move, and an optional journey
reassignment. All changes are applied atomically. **This is also the only way to move
a membership onto a different Journey** — there is no separate transfer endpoint and
`memberships:bulk-add` only creates new memberships; set `journey_slug` (with `step_slug`)
here to reassign an existing one.

| Param | In | Required | Description |
|---|---|---|---|
| `membership_id` | path | yes | Membership PK |

**Request body:**

| Field | Type | Required | Notes |
|---|---|---|---|
| `note` | string | yes | Stored verbatim (trimmed). Must be non-empty. |
| `follow_up_after` | date / null | no | ISO `YYYY-MM-DD` to set, `null` to clear. Omit to leave unchanged. |
| `step_slug` | string | no | Active step slug. Resolved against the membership's current journey, or against `journey_slug` if that's also given. Required when `journey_slug` is given. |
| `advance_step` | boolean | no | Move to the next active step in the current journey. Mutually exclusive with `journey_slug`. |
| `responsible_person_id` | integer / null | no | Person with a user account; `null` clears responsibility. Omit to leave unchanged. |
| `journey_slug` | string | no | Move the membership to a different Journey on the same Holon. Must be paired with `step_slug`; mutually exclusive with `advance_step`. Omit to leave the membership on its current Journey. |

`step_slug` and `advance_step: true` are mutually exclusive. `journey_slug` requires `step_slug` and is mutually exclusive with `advance_step`.

**Behavior:**
- `step_slug` must name a non-archived step — on the membership's existing journey, or on `journey_slug`'s journey when reassigning.
- `advance_step: true` moves to the next active step by `(order, pk)`; the first active step when no current step is set.
- `journey_slug` must name one of the person journeys the holon offers — its class catalog plus any journey assigned to that holon directly (`GET /holons/{holon_id}/journeys`) (a journey's `allow_bulk_add: false` config does *not* block reassignment, unlike bulk-add). Reassignment is rejected if the person already has another membership on that journey for the same holon.
- The `changes` object in the response reports what actually changed (never augments the note text).
- The note is attached to both the person's and the holon's note feeds.

**Response 200:** `{membership, note, changes}` where `changes` reports `journey` (by slug), `current_step` (by slug), `follow_up_after` (ISO dates) and/or `responsible_person_id` (Person PKs; `old` is `null` when the previous responsible has no linked Person) as `{old, new}`. Empty when nothing changed.

**Permissions:** a caller who can edit the membership's holon may update it.

**Errors:** `400` (empty note, malformed date, invalid step_slug, both step controls supplied, no next step, journey_slug without step_slug, journey_slug not allowed on this holon, duplicate membership on target journey, unknown `responsible_person_id` or a Person with no user account), `403` permission denied, `404` not found.

---

### `POST /api/v1/memberships/{membership_id}/delete` — auth: tokenBearer

Delete one membership: the person is no longer a member of that holon on that
journey. **This is permanent.** The membership's step history (what
`GET /api/v1/memberships/{membership_id}/history` lists) is deleted with it, and
any app access that only this membership gave the person is withdrawn. There is no
archive. To move someone to another journey, reassign the membership with
`POST /api/v1/memberships/{membership_id}/update` and `journey_slug` rather than
adding a second membership and deleting the first.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `membership_id` | path | yes | — | Membership PK |

No request body.

**Response 200:** `{"deleted": true, "membership_id": <id>}`

**Errors:** the same rule as `POST /api/v1/memberships/{membership_id}/update`: `403` if the caller may not update the membership, `404` if it does not exist or its holon is not viewable.

---

### Record history

Four read-only routes answer "who changed this, when, how, and what changed". Holons and people return every saved revision with its field changes; memberships and relationships return the periods they spent on each journey step. Other changes to a membership or relationship (follow-up date, priority and so on) are not recorded field by field, and neither are changes to classes or journeys.

- **`via`** is the channel a change came through: `web`, `admin`, `extension`, `api`, or `system` (no request at all: a script, a scheduled task, a test fixture). It is **`null` on every change saved before channels began to be recorded** — that means "not recorded", not "system".
- Changes made by a database migration, or by data loaded directly into the database, leave no entry at all.
- `config` holds admin-only settings, so a `config` change shows which setting changed with `withheld: true` and `old`/`new` both `null`.
- History shows values the record no longer has, so each route is readable by whoever may **edit** that record.

### `GET /api/v1/holons/{holon_id}/history` — auth: tokenBearer

List a holon's saved revisions, newest first.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `holon_id` | path | yes | — | Holon PK |
| `limit` | query | no | 50 | 1-200 |
| `offset` | query | no | 0 | Zero-based offset |

**Response 200:** `{count, limit, offset, has_more, items: [{at, action, by_person, by_name, via, changes}]}`

- `action` is `created`, `updated` or `deleted`.
- `by_person` is a full PersonPublic object or `null`; `by_name` is a display name for the account (`null` when no account is recorded).
- `changes` is a list of `{path, old, new, withheld}`. Inside a JSON field the path names the leaf (`infos.info_fields.length`, `links.website`), or just the field (`links`) with the whole old and new values when the field changed as a whole (for example from null to an object); a foreign key is reported under its field name (`parent`, `metis_class`) with primary keys. `[]` for `created`, and for a save that changed nothing but its timestamp. `null` for the oldest recorded change when it is not a creation: there is nothing earlier to compare it with.
- One item per saved revision: nothing is merged or dropped, so `count` always matches `items`.

**Errors:** `403` if the caller may view but not edit the holon, `404` if the holon does not exist or the caller may not view it.

---

### `GET /api/v1/people/{person_id}/history` — auth: tokenBearer

List a Person's saved revisions, newest first. Same parameters and response as the holon route above, with `person_id` in the path.

**Errors:** `403` if the caller may not edit the Person, `404` if the Person does not exist.

---

### `GET /api/v1/memberships/{membership_id}/history` — auth: tokenBearer

List the periods a membership spent on each journey step, newest first.

| Param | In | Required | Default | Description |
|---|---|---|---|---|
| `membership_id` | path | yes | — | Membership PK |
| `limit` | query | no | 50 | 1-200 |
| `offset` | query | no | 0 | Zero-based offset |

**Response 200:** `{count, limit, offset, has_more, items: [{step_slug, step_title, entered_at, exited_at, outcome, by_person, by_name, via, reason}]}`

- `exited_at` is `null` for the step the membership is on now.
- `via` is how the membership was moved onto the step: `person`, `api`, `runner`, `runtime`, `system`, or `backfill` (the period recording began with; nobody moved it there).

**Errors:** the same rule as `POST /api/v1/memberships/{membership_id}/update`: `403` if the caller may not update the membership, `404` if it does not exist or its holon is not viewable.

---

### `GET /api/v1/relationships/{relationship_id}/history` — auth: tokenBearer

List the periods a holon relationship spent on each journey step, newest first. Same parameters and response as the membership route above, with `relationship_id` in the path.

**Errors:** the same rule as `POST /api/v1/relationships/{relationship_id}/update`: `403` if the caller may not update the relationship, `404` if it does not exist or either holon is not viewable.

---

## Public field projections

**PersonPublic:** `id`, `name`, `description`, `photo_url`, `actor_kind`, `contact`, `created_at`, `updated_at`, `locations`

Private fields (`infos`, `config`, memberships, journey state, notes) are excluded,
except the stored countries, returned as `locations` (see *Person location*).
`contact` is returned to authenticated read-token holders. `contact.email` may hold
several addresses separated by commas; the first is the one messages go to.

**HolonPublic:** `id`, `name`, `slug`, `type`, `description`, `parent_id`, `logo_url`, `links`, `info_fields`

`type` is always the Holon's class slug string, not a nested class object. Slugs are
database-backed; active ones are discoverable at `/api/v1/classes?object_kind=holon`,
but a Holon can carry a retired (`is_active: false`) class slug that is not present in
that list — see [`GET /api/v1/classes`](#get-apiv1classes--auth-tokenbearer) above.

`logo_url` is computed as `holon.logo.url if holon.logo else null` — it is not a model
field, and is `null` when no logo is set.
`links` is returned to authenticated read-token holders.

`info_fields` carries the holon class's configured field values, keyed by field `key`.
A **slideshow** key reads as a list of image URLs in display order, and is present as an
empty list when the slideshow holds nothing — so a key you found in `GET /classes` never
simply disappears. Photo *ids*, which `:reorder` and `/remove` take, come from the
slideshow endpoints rather than from here.

Note this applies to **list** responses too, not only to reading one holon: a page of 200
holons of a class with a 30-photo slideshow carries 6000 URL strings. If you are paging
for names and ids, the payload is larger than it was before these fields existed.

Private fields (`infos`, `config`, memberships, relationships, journey state, notes) are excluded.

**Not the same shape as `/public/`'s projections.** `/public/` (see
[`public-PLAYBOOK.md`](public-PLAYBOOK.md)) serves a fully anonymous caller and
deliberately uses narrower, differently-named schemas built from data that's
already been `public_only`-filtered — it does not reuse `PersonPublic`/`HolonPublic`
above, since those assume a trusted, authenticated caller (e.g. `PersonPublic.contact`
dumps the raw contact dict). This divergence is intentional; don't try to unify them.

---

## Scope notes

- No CORS — designed for server-side AI clients, not browser JS.
- List endpoints return `[]` when nothing matches (never 404).
- `GET` endpoints do not create or modify records.
