# METIS agent reference

## App links

Use the app page when showing someone a METIS record or guiding them through a task.

| What | App page |
|---|---|
| A holon (organisation, quest, camp…) | `https://app.the-gathering.earth/{slug}/` (get the slug from `GET /holons/{id}`) |
| Its journeys and settings | `https://app.the-gathering.earth/{slug}/settings/`, Journeys section |
| A person | `https://app.the-gathering.earth/person/{id}/` (the Person's integer ID; not `/people/`) |
| A journey's steps, flags and members | `https://app.the-gathering.earth/all/journeys/{id}/` (get the ID from the holon's Journeys links) |
| Classes | `https://app.the-gathering.earth/all/settings/classes/` |

Use Django admin only for a change the app and API cannot make, and tell the user that admin is staff-only.

## Verify API capabilities

Before saying a METIS capability, field or filter is missing or broken, check the following and report what you checked. Use the same checks to verify claims about production from another agent.

1. Fetch the [live schema](https://app.the-gathering.earth/api/v1/openapi.json) for the check. It can change during a session. Read the full endpoint entry, including the endpoint description, every parameter description, and the full response schema with nested and referenced objects.
2. Inspect every key in a real response, using `list(item.keys())` or equivalent. Inspect nested values such as `config_flags` before parsing them. Keep credentials and session tokens out of output.
3. Check how the API responds to the query parameter. An accepted parameter is supported, and changed results show its effect. For an unknown parameter, METIS returns `400 validation_error` and lists the parameters the endpoint accepts. Check for typos.
4. Check the [API playbook](../../docs-pub/api/v1-PLAYBOOK.md) and the relevant app screen. For class and journey settings, start with the app links above. An operation may be available through the app even if the API has no matching endpoint.

If the evidence is inconclusive, say what you couldn't find and which checks you ran.

If the checks confirm it is missing, offer to file an API request on `Vorski-Imagineering/METIS-pub`
(see `AGENTS.md` → Fix it yourself → When METIS is the limit), then finish what the API allows.
