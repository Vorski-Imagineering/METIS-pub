# METIS — creating and editing holons

Read with the main `metis` skill. Notes for writing Organisations, Camps and Experiences.

For a public organization profile synthesized from a website, use the
`organisation-profile` skill and `automation/metis/organisation-profile/README.md`.
Its public copy should introduce the organization directly; source checks and METIS
record decisions belong in the editorial handoff. The existing `description` accepts
sanitized rich-text HTML on both create and update; no new rich-text field is needed.

- **Creating holons of any class: `POST /holons`** with `metis_class` + `parent_id` (gatherings,
  `the-gathering-2027`, camps, experiences, quests…). First call `GET /holons/{parent}/creatable`,
  which lists the classes allowed under that parent, each with its journeys, `default_step` and
  required info fields (e.g. `timezone` for gatherings). `journey`/`step` set the holon's own stage
  (omit them for the class default). Some classes are refused with `class_not_creatable`, because
  they're made elsewhere (Asks, Coherence events, outreach networks/lists, tenants). Duplicates →
  `409` unless `allow_duplicate`.
  - Without `metis_class`/`parent_id`, `POST /holons` creates a top-level **Organisation**. A name or link that
    already exists returns `409` naming the existing ids and writes nothing (#240).
  - `POST /camps` creates a **Camp** under `parent_id`. **`journey` is required at runtime even
    though the schema doesn't mark it** — for a 2026 gathering it's `pt-2026-camps` (step
    `selling` for a published camp; `GET /holons/{parent}/journeys?object_kind=holon` lists what's
    offered). Same name or same link under the same parent → `409` (#488).
  - `POST /experiences` creates an **Experience** under an existing Camp/Gathering. It takes
    `links` but does **not** refuse duplicates: look up first.
- **Finding a holon by an external source:** `GET /holons?class=…&parent=…&link=<url>&link_key=source`
  matches a link value exactly (the `#fragment` counts). Store the source URL in `links.source`
  when creating. `links` on `/holons/{id}/update` is a **full replace** — merge into the existing
  links, or you delete ones a human added.
- **Logos:** `POST /holons/{id}/logo`, multipart file field `logo` (jpeg/png/gif/webp, ≤5 MB).
  No URL form: download the image first.
- **Removing a camp or experience from the public site:** move its relationship to the
  `cancelled` step (`POST /relationships/{id}/update` with `step_slug` + `note`). Both the
  `pt-2026-camps` (Camp) and `experience-programme` journeys have one, not public. Moving back to
  a public step restores it. There is no delete.
- **Host orgs of a camp:** relationship camp → org on `26-camp-lead`, step `active`, via
  `POST /holons/{camp_id}/relationships:bulk-add` (safe to re-run: an existing pair returns
  `already_present`).
- **Quests, missions and actions:** create a mission with `POST /holons`
  (`metis_class: mission`, `parent_id` the quest) and an action with `POST /actions`
  (`parent_id` the quest or mission; text goes in `description_html`). Actions can't hold
  child actions. To assign, move or date one, use `POST /holons/{id}/lifecycle/update` with a
  required `note` plus `responsible_person_id`, `step_slug` or `follow_up_after`. Check who
  may be assigned with `GET /holons/{id}/responsible-options`. Omitting
  `responsible_person_id` on create assigns the caller.
  - `POST /actions` takes `journey_slug` but no due date: set `follow_up_after` afterwards. The
    journeys it accepts are listed by `GET /holons/{quest_id}/creatable`.
  - To change an action's journey, send `journey_slug` **with** `step_slug` to
    `lifecycle/update`. Rename with `name` on `POST /holons/{id}/update`.
  - List them with `GET /holons?class=quest` (or `mission`, `action`); `metis_class=` returns
    `400` there. The web page is `/overview/holon/{id}/`.
  - **The API can't move one to another parent** (checked 2026-11-27, requested in
    METIS-pub#851). In the web app, the action's side panel on the quest's Actions tab has
    "In … ▾" (`POST /app/audax/holon/{id}/move/`, form field `to` = parent id, with the CSRF
    token). It offered only the action's own quest and that quest's missions.
- **METIS autolinks `word.Word` in descriptions** (e.g. "world.In" became a link to
  `http://world.In`). Put a space after sentence ends in text you send, and compare
  descriptions as text, not HTML, since METIS adds markup on save.

- **`POST /holons` replies `{"holon": {...}}`.** The id is `reply["holon"]["id"]`. Reading
  `reply["id"]` raises KeyError even though the record was created. Check before retrying.
  To add missions/actions, use the `metis-create-work` skill (plan, approval, then create).
