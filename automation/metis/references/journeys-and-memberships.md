# METIS — journeys and memberships

Read with the main `metis` skill. Notes for creating journeys, offering them on holons, and placing or moving people.

- **Excluding someone from an Outreach invitation roster:** On the `outreach-list-candidate`
  journey, move that list membership to `excluded` via `POST /memberships/{id}/update`.
  This preserves the intake notes and history. Filter out `excluded` memberships when
  counting recipients. The list’s total membership count still includes them.

- **Verifying an exact note on a membership:** `POST /memberships/{id}/update` adds
  a `— via API` footer to the stored note. Ignore that footer when comparing the
  note with the submitted text or checking for a prior successful write.

- **Creating a journey: the API can't, the browser can.** `/api/v1/journeys` is read-only
  (write endpoints requested in METIS-pub#850; re-check the live schema), so use the web journey
  editor in whichever browser this device is set to use. The agent's tab can be
  `document.hidden`: typed text doesn't land, and htmx forms (Add Step) send nothing ("Transition
  was aborted") yet clear the input, so it looks like it worked. Instead, drive it with
  `javascript_tool`:
  1. `/journey/new/?app={app_slug}` (e.g. `audax`; without `?app=` the form's hidden `app`
     field is empty). The page's first form is the search box. In the second, set
     `class_pk` (Person = `5`, Action = `69`), `name` and `slug` (it isn't auto-filled from
     script), then `form.requestSubmit()`. This is a plain POST and redirects to
     `/app/metis/journey/{pk}/`. **Note the pk**.
  2. Steps: `await fetch('/journey/{pk}/step/create/', {method:'POST', body: FormData{csrfmiddlewaretoken, title}, headers:{'X-CSRFToken':csrf,'HX-Request':'true'}})`,
     one at a time in order. The slug comes from the title (`Bought Ticket` → `bought-ticket`).
     New steps always go **last**.
  3. Reorder: POST `/journey/{pk}/step/reorder/` with FormData `step_ids[]` (the step PKs from
     `.step-row[data-step-id]`, in the new order) and an `X-CSRFToken` header. It returns 204.
  4. Verify with `GET /journeys/{slug}`. The editor page stays stale until reloaded.
- **Marking a step Finished** (lists of open work leave it out): staff only, in Django admin at
  `/admin/core/journeystep/{step_pk}/change/`, checkbox `flag_finished` (the step pk is in the
  editor's `/journey-step/{pk}/…` links). Set an empty `config` to `{}` or the save is refused,
  with a `200` and an `.errornote` in the page. Confirm in the step's `config_flags` from
  `GET /journeys/{slug}`.
- **Letting a type use a journey** (e.g. actions): on `/journey/{pk}/configuration/`,
  "+ Add to a type" has two forms posting to `/journey/{pk}/uses/add/`: `way=runs_on` (the
  holon's own stage, as for quests, missions and actions) and `way=offered` (people and links),
  each with `class_pk`. This changes the choices on **every** holon of that type, so confirm
  first. Verify an action journey with `GET /holons/{quest_id}/creatable`.
- **Listing journeys:** `GET /journeys?limit=500` returns `422`; page with `limit=100` and
  `offset`. List items carry `step_count`, not steps: read `GET /journeys/{slug}` for those.
- **Offering a new person journey on one holon:** `POST /holons/{id}/update` with
  `journey_ids: [pk, …]` + `note` (global edit access). This is a **full replace of the
  directly assigned journeys**, so first list
  `GET /holons/{id}/journeys?object_kind=person` and `?object_kind=holon`, then keep every
  item with `offered_by: "holon"` (`"class"` items come from the class catalog and are
  unaffected). Afterwards the journey shows `offered_by: "holon"`. Confirm with the
  bogus-person bulk-add probe below. Its body is `{"journey": slug, "items": [{"person_id": …}]}`
  (the journey goes at the top level, not per item).
- **`relationships:bulk-add` → `journey_not_offered`:** holon journeys are offered by *class*
  (`GET /holons/{id}/journeys?object_kind=holon` shows `offered_by`). Holons of the same
  gathering can carry different classes (e.g. 2022 Portugal camps are split between
  `camp_pt_legacy` and `camp`), so a journey used on sibling links may be refused. The API
  can't change a holon's class — that's a web-app fix. Don't substitute another journey, and
  don't use `journey_ids` on `/holons/{id}/update` as a workaround: it's a full replace, and
  journey PKs aren't exposed.
- **Checking whether a journey is valid on a given holon, without side effects:** call
  `memberships:bulk-add` with a bogus `person_id` (e.g. `999999999`). The response
  distinguishes cleanly: `"Journey is not allowed on this Holon"` (journey invalid there) vs
  `"Person not found"` (journey is fine, your real person_id will work). Much faster than
  guessing and creating throwaway records.
- **Moving a person to a different Journey on the same Holon** (e.g. "move everyone on
  Journey A to Journey B"): `memberships:bulk-add` only *creates* new memberships — it is
  not a move and leaves the old membership in place. The actual move is
  `POST /memberships/{membership_id}/update` with `journey_slug` + `step_slug` set (mutually
  exclusive with `advance_step`). This reassigns the existing membership in place — no
  duplicate row, no separate delete step needed. `step_slug` must be an active step on the
  *target* journey (fetch via `GET /journeys/{slug}` to pick one); the call 400s if the person
  already has another membership on that target journey for the same holon.
- **Adding a Person to two holons at once:** `POST /people`'s `membership` field only accepts
  one holon. Create the Person with the primary membership + note, then call
  `POST /holons/{other_holon_id}/memberships:bulk-add` for the same `person_id` to add the second.
- **2027 gatherings share journeys through the `the-gathering-2027` class ("Gathering 2027").**
  It has the Local Gathering fields and offers `2027-person` (sign-up pipeline: To invite →
  To contact → In conversation → Signed up, plus Cold) along with the shared Outreach, TG Team,
  Collaborator, Camp (`pt-2026-camps`), Org Outreach and Gathering on the public site
  journeys. Create a new 2027 gathering with this class (`POST /holons` with
  `metis_class: "the-gathering-2027"`, `parent_id: 1`), not plain `local_gathering` or a
  per-country class. The web form can't do it, because it posts a fixed `local_gathering`. That way it gets every shared journey and needs no per-holon
  `journey_ids`. Some earlier 2027 gatherings predate the class and still use their own
  pipeline journeys (`cz-2026`, `pk-2027`), or `2027-person` added to the holon directly.
  Re-check with `GET /classes/holon/the-gathering-2027` before relying on this list.
- **Web pages:** use the [shared app links](../agent-reference.md#app-links) for classes, journeys and holon settings.

## Who signed up through an invite page

For `invite.the-gathering.earth/{slug}/` pages, start with `GET /holons/{id}/memberships` on the
holon the page belongs to (often the organisation, not the event experience or its quest, which can
be empty). Sign-ups are the members on the page's journey and step, e.g. Outreach → SignedUp.
Form answers (helping roles, comments) are in `GET /holons/{id}/notes`, in the notes starting
"Created through signup". A "Membership created" note can outlive a deleted test sign-up, so count
from the memberships.
