"""METIS calls for Daybook, built on the shared scripts/metis_api.py client.

Every function takes an authenticated token. IDs (holder, inbox, person, journey)
come from the Daybook config, never from this file.

Capture is safe to retry with the identical spec: if the action already exists
(same name in the same quest, or the same source link in any quest), the steps that did not
apply last time are completed, and nothing is created twice.
"""

import difflib
import json
import re
import sys
from html import unescape
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from metis_api import REQUEST_ERRORS, call  # noqa: E402

APP = "https://app.the-gathering.earth"
PEOPLE_STEPS = {"involved", "waiting-on-them", "promised-to-them"}
OUTCOMES = {"done": "done", "waiting": "waiting", "retired": "retired", "todo": "to-do", "paused": "to-do",
            "note": None}
# The Action journey's stage for "someone is working on it right now" (added 30 Nov 2026).
IN_PROGRESS = "in-progress"
START_PREFIX = "Started:"
FINISHED_STEPS = {"done", "retired"}
OUTREACH_URL = f"{APP}/all/outreach/"


def _items(resp: dict) -> list:
    return [it for g in resp.get("groups") or [] for it in g.get("items") or []]


def _error_text(error: Exception) -> str:
    if isinstance(error, HTTPError):
        with error:
            try:
                detail = json.loads(error.read().decode("utf-8", "replace"))
            except (ValueError, OSError):
                detail = {}
        return f"HTTP {error.code}: {detail.get('message') or detail.get('code') or error.reason}"
    return f"{type(error).__name__}: {error}"


def _conflict_ids(error: HTTPError) -> list:
    with error:
        try:
            return json.loads(error.read().decode("utf-8", "replace")).get("existing_holon_ids") or []
        except (ValueError, OSError, AttributeError):
            return []


def _filter(key: str, value: str) -> str:
    return f"info_field={key}:{quote(str(value), safe='')}"


def _open_actions(token: str, commitment_ids=()) -> tuple:
    """The caller's open actions, and the calendar-grouped response they came from.

    `commitment_ids` come from the local commitments file. The list is capped at 100 after
    ordering (undated last), so a commitment missing from it is read on its own: an undated
    promise must never fall off the bottom. Finished or deleted ones are left out.
    """
    open_resp = call("/actions?responsible=me&group=calendar", token)
    merged = _items(open_resp)
    seen = {a["id"] for a in merged}
    for aid in commitment_ids:
        if aid in seen:
            continue
        try:
            a = _holon_as_action(token, aid)
        except HTTPError as error:
            if error.code not in (403, 404):
                raise
            error.close()
            continue
        if not a.get("finished"):
            seen.add(aid)
            merged.append(a)
    return merged, open_resp


def _finished(token: str, since: date) -> tuple:
    """Actions the caller finished since `since` (UTC), retired ones left out, and the response."""
    resp = call(f"/actions?responsible=me&finished=all&finished_since={since.isoformat()}", token)
    # Retired is a finished step too, but dropping work is not a win.
    return [a for a in _items(resp) if a.get("finished_at") and a.get("step_slug") != "retired"], resp


def local_date(stamp):
    """Interpret API timestamps in the local calendar, with UTC for naive values."""
    if not stamp:
        return None
    try:
        moment = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone().date()


def _outreach_item(row: dict) -> dict:
    label = row["action_type"].replace("_", " ").capitalize()
    scheduled = local_date(row.get("scheduled_for"))
    return {
        "id": f"outreach:{row['id']}",
        "name": f"{label} · {row['target_person_name']}",
        "quest_name": "Outreach",
        "url": OUTREACH_URL,
        "follow_up_after": scheduled.isoformat() if scheduled else None,
        "scheduled_for": row.get("scheduled_for"),
        "outreach_status": row["status"],
        "finished_at": row.get("completed_at"),
    }


def _outreach_work(token: str, since: date) -> tuple:
    """Read the actor's queue. Completion dates are independent of creation and schedule."""
    open_items, done, seen, offset = [], [], set(), 0
    while True:
        try:
            page = call(f"/outreach/actions?limit=200&offset={offset}", token)
        except HTTPError as error:
            if error.code != 403 or offset:
                raise
            error.close()
            return [], [], "Outreach access is unavailable for this METIS account."
        for row in page["items"]:
            if row["id"] in seen:
                continue
            seen.add(row["id"])
            if row["status"] == "done":
                finished = local_date(row.get("completed_at"))
                if finished and finished >= since:
                    done.append(_outreach_item(row))
            elif row["status"] != "cancelled":
                open_items.append(_outreach_item(row))
        if not page["has_more"]:
            return open_items, done, None
        offset += page["limit"]


def outreach_detail(token: str, action_id: str) -> dict:
    row = call(f"/outreach/actions/{action_id.partition(':')[2]}", token)
    return _outreach_item(row)


def snapshot(token: str, cfg: dict, today: date, commitment_ids=()) -> dict:
    merged, open_resp = _open_actions(token, commitment_ids)
    done, done_resp = _finished(token, today)
    outreach_open, outreach_done, outreach_error = _outreach_work(token, today)
    outreach_done = [a for a in outreach_done if local_date(a["finished_at"]) == today]
    return {
        "open": merged + outreach_open,
        "open_total": open_resp.get("total"),
        "outreach_open_total": len(outreach_open),
        "outreach_error": outreach_error,
        "outreach_done_today": outreach_done,
        "done_today_ids": [a["id"] for a in done + outreach_done],
        "truncated": bool(open_resp.get("truncated")),
        "open_truncated": bool(open_resp.get("truncated")),
        "done_truncated": bool(done_resp.get("truncated")),
    }


def week_snapshot(token: str, cfg: dict, since: date, commitment_ids=(), focus_quests=()) -> dict:
    """What the weekly review needs from METIS: finished and open actions, and the quests to
    review for focus (the holder's quests and quests with open work, plus the local focus
    quests, given as dicts {quest_id, name}, when METIS listed neither)."""
    merged, open_resp = _open_actions(token, commitment_ids)
    done, done_resp = _finished(token, since)
    quests, seen = [], set()
    sources = [f"/quests?held_by={cfg['holder_id']}", "/quests?filter=mine"]
    for path in sources:
        try:
            items = call(path, token).get("items") or []
        except HTTPError as error:
            # held_by answers 400 when the holder has no quest the caller can see.
            if error.code != 400 or "held_by" not in path:
                raise
            error.close()
            items = []
        for q in items:
            if q["id"] not in seen:
                seen.add(q["id"])
                quests.append(q)
    for f in focus_quests:
        if f["quest_id"] not in seen:
            seen.add(f["quest_id"])
            quests.append({"id": f["quest_id"], "name": f.get("name")})
    outreach_open, outreach_done, outreach_error = _outreach_work(token, since)
    return {"open": merged + outreach_open, "done": done + outreach_done, "quests": quests,
            "outreach_error": outreach_error,
            "open_truncated": bool(open_resp.get("truncated")), "done_truncated": bool(done_resp.get("truncated"))}


def _bulk_add(token: str, cfg: dict, action_id: int, people: list) -> dict:
    items = [{"person_id": p["person_id"], "step_slug": p["step"]} for p in people]
    resp = call(f"/holons/{action_id}/memberships:bulk-add", token,
                body={"journey": cfg["people_journey"], "items": items})
    if resp.get("errors"):
        problems = [f"person {i.get('person_id')}: {i.get('error')}" for i in resp.get("items") or []
                    if i.get("outcome") == "error"]
        raise ValueError("could not link " + "; ".join(problems or ["some people"]))
    return resp


def _check_people(people: list) -> None:
    for p in people:
        if p.get("step") not in PEOPLE_STEPS or not isinstance(p.get("person_id"), int):
            raise ValueError(f"each person needs an integer person_id and a step in {sorted(PEOPLE_STEPS)}")


def link_people(token: str, cfg: dict, action_id: int, people: list) -> dict:
    _check_people(people)
    return _bulk_add(token, cfg, action_id, people)


def _holon_as_action(token: str, holon_id: int) -> dict:
    """One action read through GET /holons/{id}, in the shape of an /actions item.

    It has no `people`: relinking someone who is already linked is harmless, because
    bulk-add answers `already_present`.
    """
    h = call(f"/holons/{holon_id}", token)
    life = h.get("lifecycle") or {}
    return {"id": h.get("id", holon_id), "name": h.get("name"),
            "url": f"{APP}/{h['slug']}/about/" if h.get("slug") else None,
            "info_fields": h.get("info_fields") or {}, "step_slug": life.get("step_slug"),
            "type_slug": h.get("type"), "journey_slug": life.get("journey_slug"),
            "follow_up_after": life.get("follow_up_after"), "finished": life.get("finished") is True}


def _find_existing(token: str, parent_id: int, name: str, ids: list):
    # /actions stops at 100 items, and a quest keeps every finished action, so look in
    # the open ones first, then all, then read the conflicting holon itself.
    for finished in ("open", "all"):
        for a in _items(call(f"/actions?parent_id={parent_id}&finished={finished}&responsible=any", token)):
            if (ids and a["id"] in ids) or (not ids and (a.get("name") or "").lower() == name.lower()):
                return a
    if not ids:
        return None
    try:
        return _holon_as_action(token, ids[0])
    except HTTPError as error:
        if error.code == 404:
            return None
        raise


def capture_options(token: str, parent_id: int) -> dict:
    """The action classes the parent accepts and the workflows (journeys) each offers.

    Class = the `type_slug` of POST /actions (`action` or a class beneath it that the parent's class
    allows). Workflow = its `journey_slug`. METIS does not publish a class's `allowed_journeys`, so
    the workflows are the journeys that apply to the class; an omitted workflow is the class default.
    METIS still refuses any pair it does not accept (400), which `capture` reports.
    """
    parent = call(f"/holons/{parent_id}", token)
    parent_class = parent.get("type")
    allowed = set(((call(f"/classes/holon/{parent_class}", token).get("config") or {})
                   .get("allowed_child_class_slugs")) or [])
    classes = []
    for c in call("/classes?object_kind=holon", token):
        chain = [c["slug"], *(c.get("ancestors") or [])]
        if "action" not in chain or not c.get("is_active", True):
            continue
        if c["slug"] in allowed or any(a in allowed for a in chain[1:]):
            classes.append(c)
    out = []
    for c in sorted(classes, key=lambda c: (c["slug"] != "action", c["slug"])):
        found = call(f"/journeys?applies_to={quote(c['slug'])}&object_kind=holon&limit=200", token)
        workflows = [{"slug": j["slug"], "name": j.get("name"), "description": j.get("description") or "",
                      "steps": j.get("step_count")}
                     for j in found.get("items") or [] if not j.get("is_conversation")]
        out.append({"slug": c["slug"], "label": c.get("label"), "description": c.get("description") or "",
                    "workflows": workflows})
    return {"parent_id": parent_id, "parent_name": parent.get("name"), "parent_class": parent_class,
            "classes": out}


def _unavailable(options: dict, type_slug: str, journey_slug, why: str) -> dict:
    """Say what the parent does not offer and the nearest thing it does."""
    names = [c["slug"] for c in options["classes"]]
    nearest = {}
    if type_slug not in names:
        nearest["class"] = difflib.get_close_matches(type_slug, names, n=1, cutoff=0.6) or names[:1]
    else:
        cls = next(c for c in options["classes"] if c["slug"] == type_slug)
        flows = [w["slug"] for w in cls["workflows"]]
        nearest["workflow"] = difflib.get_close_matches(journey_slug or "", flows, n=1, cutoff=0.6) or flows[:1]
    return {"status": "unavailable", "error": why, "requested": {"class": type_slug, "workflow": journey_slug},
            "nearest": nearest, "options": options["classes"]}


def _check_choice(token: str, parent: int, type_slug: str, journey_slug):
    """None when the parent offers this class and workflow, else the `unavailable` answer."""
    options = capture_options(token, parent)
    cls = next((c for c in options["classes"] if c["slug"] == type_slug), None)
    where = f"'{options['parent_name']}' ({options['parent_class']})"
    if cls is None:
        return None, _unavailable(options, type_slug, journey_slug, f"{where} does not accept '{type_slug}' actions.")
    if journey_slug and journey_slug not in [w["slug"] for w in cls["workflows"]]:
        return None, _unavailable(options, type_slug, journey_slug,
                                  f"'{type_slug}' actions have no '{journey_slug}' workflow under {where}.")
    return options, None


def _choice(spec: dict) -> tuple:
    """(class, workflow) the caller asked for, either may be None."""
    out = []
    for key in ("type_slug", "journey_slug"):
        value = spec.get(key)
        if value is not None and (not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value)):
            raise ValueError(f"{key} must be a slug such as 'action' or 'publish-a-post'")
        out.append(value)
    if out[1] and not out[0]:
        out[0] = "action"  # a workflow without a class means the plain action class
    return tuple(out)


def _differs(existing: dict, type_slug, journey_slug) -> bool:
    return bool((type_slug and existing.get("type_slug") not in (None, type_slug))
                or (journey_slug and existing.get("journey_slug") not in (None, journey_slug)))


def _steps(action_id: int, spec: dict, existing=None) -> list:
    """The writes after create, as (number, kind, path, body). With `existing`, only what's missing."""
    have_fields = (existing or {}).get("info_fields") or {}
    have_people = {(p.get("id"), p.get("step_slug")) for p in (existing or {}).get("people") or []}
    steps = []
    # A commitment is the user's own marker, kept in the local commitments file, not here.
    fields = {k: spec[k] for k in ("source_link",) if spec.get(k)}
    if existing:
        fields = {k: v for k, v in fields.items() if have_fields.get(k) != v}
    if fields:
        steps.append((2, f"/holons/{action_id}/update", {"info_fields": fields}))
    people = [p for p in spec.get("people") or [] if (p["person_id"], p["step"]) not in have_people]
    if people:
        steps.append((3, "people", people))
    want_wait = bool(spec.get("waiting")) and (existing or {}).get("step_slug") != "waiting"
    want_due = spec.get("due") and (not existing or (existing.get("follow_up_after") or "")[:10] != spec["due"])
    want_note = spec.get("note") and not existing
    if want_wait or want_due or want_note:
        life = {"note": spec.get("note") or "Captured by Daybook"}
        if want_wait:
            life["step_slug"] = "waiting"
        if want_due:
            life["follow_up_after"] = spec["due"]
        steps.append((4, f"/holons/{action_id}/lifecycle/update", life))
    return steps


def _apply(token: str, cfg: dict, action_id: int, steps: list):
    """Run the steps; return (completed numbers, failure dict or None)."""
    done = []
    for number, path, payload in steps:
        try:
            if path == "people":
                _bulk_add(token, cfg, action_id, payload)
            else:
                call(path, token, body=payload)
        except ValueError as error:
            return done, {"failed_step": number, "error": str(error)}
        except REQUEST_ERRORS as error:
            return done, {"failed_step": number, "error": _error_text(error)}
        done.append(number)
    return done, None


def _duplicate(token: str, cfg: dict, existing: dict, spec: dict) -> dict:
    finished = (bool(existing.get("finished_at")) or existing.get("finished") is True
                or existing.get("step_slug") in FINISHED_STEPS)
    out = {"status": "duplicate", "action_id": existing.get("id"), "url": existing.get("url"),
           "step_slug": existing.get("step_slug"), "finished": finished, "completed": []}
    if existing.get("type_slug") or existing.get("journey_slug"):
        out.update(type_slug=existing.get("type_slug"), journey_slug=existing.get("journey_slug"))
    if _differs(existing, *_choice(spec)):
        # Never convert someone's existing action: say so and let the user decide.
        out["requested_differs"] = True
    if finished or existing.get("id") is None:
        return out
    completed, failure = _apply(token, cfg, existing["id"], _steps(existing["id"], spec, existing))
    out["completed"] = completed
    if failure:
        out.update(status="partial", **failure)
    return out


def rich_text(text) -> str:
    """Turn a description into tidy rich-text HTML for METIS.

    HTML that already has block tags (<p>, <ul>, <h3>, ...) is kept as it is. Anything else is read
    as light Markdown: blank lines split paragraphs, lines starting `- ` or `* ` become a bullet
    list (two more spaces of indent nest it), `1. ` lines a numbered list, `## ` a heading,
    `**bold**`, `*italic*` and `[text](https://...)` links. Never one run-on paragraph.
    """
    text = (text or "").strip()
    if not text:
        return ""
    if re.search(r"<(p|ul|ol|h[1-6]|blockquote|pre)[\s>]", text, re.I):
        return text

    def inline(t):
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        return re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)

    out, stack = [], []  # stack: open list tags, one per nesting level

    def close_lists(depth=0):
        while len(stack) > depth:
            out.append(f"</li></{stack.pop()}>")

    for block in re.split(r"\n\s*\n", text):
        for raw in block.split("\n"):
            line = raw.rstrip()
            m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
            if m:
                depth = len(m.group(1).replace("\t", "  ")) // 2 + 1
                tag = "ol" if m.group(2)[0].isdigit() else "ul"
                if depth > len(stack):
                    while len(stack) < depth:
                        out.append(f"<{tag}><li>")
                        stack.append(tag)
                else:
                    close_lists(depth)
                    out.append("</li><li>")
                out.append(inline(m.group(3)))
                continue
            close_lists()
            h = re.match(r"^(#{1,3})\s+(.*)$", line)
            if h:
                n = min(len(h.group(1)) + 2, 4)
                out.append(f"<h{n}>{inline(h.group(2))}</h{n}>")
            elif line.strip():
                out.append(f"<p>{inline(line.strip())}</p>")
        close_lists()
    html = "".join(out)
    return html.replace("<ul><li></li><li>", "<ul><li>").replace("<ol><li></li><li>", "<ol><li>")


def capture(token: str, cfg: dict, spec: dict) -> dict:
    name = (spec.get("name") or "").strip()
    if not name:
        raise ValueError("an action needs a name: its next step")
    _check_people(spec.get("people") or [])
    owner = spec.get("responsible_person_id")
    if owner is not None and (not isinstance(owner, int) or isinstance(owner, bool)):
        raise ValueError("responsible_person_id must be an integer Person id")
    parent = spec.get("parent_id") or cfg["inbox_quest_id"]
    type_slug, journey_slug = _choice(spec)
    if type_slug:
        _, refused = _check_choice(token, parent, type_slug, journey_slug)
        if refused:
            return refused
        if spec.get("dry_run"):
            return {"status": "preview", "parent_id": parent, "name": name, "class": type_slug,
                    "workflow": journey_slug, "due": spec.get("due")}
    if spec.get("source_link") and not spec.get("allow_duplicate"):
        # In every quest, not only `parent`: the action may have moved out of the Inbox since.
        same = _items(call("/actions?finished=all&responsible=any&" + _filter("source_link", spec["source_link"]),
                           token))
        if same:
            return _duplicate(token, cfg, same[0], spec)
    body = {"parent_id": parent, "type_slug": type_slug or "action", "name": name}
    if journey_slug:
        body["journey_slug"] = journey_slug
    description = spec.get("description_html") or spec.get("description")
    if description:
        body["description_html"] = rich_text(description)
    if owner is not None and owner != cfg.get("person_id"):
        # Work for someone else: they are accountable, and it leaves the user's own list.
        body["responsible_person_id"] = owner
    if spec.get("allow_duplicate"):
        body["allow_duplicate"] = True
    try:
        created = call("/actions", token, body=body)
    except HTTPError as error:
        if error.code != 409:
            raise
        existing = _find_existing(token, parent, name, _conflict_ids(error))
        if existing is None:
            return {"status": "duplicate", "action_id": None, "url": None, "finished": False, "completed": [],
                    "error": "METIS says it exists, but it could not be found in that quest"}
        return _duplicate(token, cfg, existing, spec)
    action_id = created["id"]
    url = f"{APP}/{created['slug']}/about/" if created.get("slug") else None
    chosen = {}
    if type_slug:
        # Read back what METIS actually made, so a silent fallback to the default workflow shows.
        actual_class = created.get("type") or created.get("type_slug")
        actual_flow = (created.get("lifecycle") or {}).get("journey_slug")
        if actual_class is None or actual_flow is None:
            again = _holon_as_action(token, action_id)
            actual_class, actual_flow = again["type_slug"], again["journey_slug"]
        chosen = {"class": actual_class, "workflow": actual_flow}
    completed, failure = _apply(token, cfg, action_id, _steps(action_id, spec))
    if failure:
        return {"status": "partial", "action_id": action_id, "url": url, "completed": completed, **chosen, **failure}
    if type_slug and (chosen["class"] != type_slug or (journey_slug and chosen["workflow"] != journey_slug)):
        return {"status": "partial", "action_id": action_id, "url": url, "completed": completed, **chosen,
                "failed_step": "verify",
                "error": f"asked for {type_slug}/{journey_slug or 'default'}, METIS made "
                         f"{chosen['class']}/{chosen['workflow']}"}
    return {"status": "created", "action_id": action_id, "url": url, **chosen}


def record(token: str, action_id: int, outcome: str, note: str, due=None) -> dict:
    if outcome not in OUTCOMES:
        raise ValueError(f"outcome must be one of {sorted(OUTCOMES)}")
    body = {"note": note}
    if OUTCOMES[outcome]:
        body["step_slug"] = OUTCOMES[outcome]
    if due:
        body["follow_up_after"] = due
    return call(f"/holons/{action_id}/lifecycle/update", token, body=body)


def start(token: str, action_id: int, note: str, current_step) -> dict:
    """Mark a work session's start: move to In progress with the note, or only add the note when it
    is already there. A refused move still leaves the note, so every start is on the record."""
    if current_step == IN_PROGRESS:
        call(f"/holons/{action_id}/lifecycle/update", token, body={"note": note})
        return {"moved": False, "step_slug": IN_PROGRESS}
    try:
        call(f"/holons/{action_id}/lifecycle/update", token, body={"note": note, "step_slug": IN_PROGRESS})
        return {"moved": True, "step_slug": IN_PROGRESS}
    except HTTPError as error:
        if error.code != 400:
            raise
        reason = _error_text(error)
    call(f"/holons/{action_id}/lifecycle/update", token, body={"note": note})
    return {"moved": False, "step_slug": current_step, "move_error": reason}


def _plain(html_text) -> str:
    text = re.sub(r"<[^>]+>", " ", html_text or "")
    return re.sub(r"\s+", " ", unescape(text)).strip()


def action_brief(token: str, action_id: int, people_journey: str = "action-people") -> dict:
    """What action-start shows: the action, where it lives (organisation › quest › mission),
    its people and their steps, and its latest notes (earlier starts included)."""
    h = call(f"/holons/{action_id}", token)
    life = h.get("lifecycle") or {}
    where, parent = [], h.get("parent_id")
    for _ in range(5):
        if not parent:
            break
        p = call(f"/holons/{parent}", token)
        where.insert(0, {"id": p["id"], "name": p.get("name"), "type": p.get("type")})
        if p.get("type") not in ("mission", "quest"):
            break
        parent = p.get("parent_id")
    people = [{"person_id": m["person"]["id"], "name": m["person"].get("name"), "step": m.get("step_slug")}
              for m in call(f"/holons/{action_id}/memberships?limit=50", token).get("items") or []
              if m.get("journey_slug") == people_journey and m.get("person")]
    notes = []
    for n in call(f"/holons/{action_id}/notes?limit=10", token).get("items") or []:
        body = (n.get("body") or "").split("\n\n— via API")[0].strip()
        if body and not body.startswith(tuple(p for p in SYSTEM_NOTE_PREFIXES if p != START_PREFIX)):
            notes.append({"body": body, "created_at": n.get("created_at")})
    text = _plain(h.get("description"))
    return {"action_id": action_id, "name": h.get("name"), "type": h.get("type"),
            "url": f"{APP}/{h['slug']}/about/" if h.get("slug") else None,
            "step_slug": life.get("step_slug"), "due": (life.get("follow_up_after") or "")[:10] or None,
            "description": text or None, "done_when": text if "done when" in text.lower() else None,
            "where": where, "people": people, "notes": notes[:3]}


# Collaborators: the people a quest or mission is for or done with, linked through the
# Collaborators journey (offered on Quest and Mission, set up on 29 Nov 2026). An update
# to one person covers every quest and mission they are on, plus any action naming them.
COLLABORATOR_JOURNEY = "collaborators"
COLLABORATOR_STEP = "collaborator"
WORK_TYPES = ("quest", "mission")


def link_collaborators(token: str, holon_id: int, person_ids: list) -> dict:
    if not person_ids or not all(type(i) is int for i in person_ids):
        raise ValueError("collaborators needs a list of integer person ids")
    items = [{"person_id": i, "step_slug": COLLABORATOR_STEP} for i in person_ids]
    resp = call(f"/holons/{holon_id}/memberships:bulk-add", token,
                body={"journey": COLLABORATOR_JOURNEY, "items": items})
    if resp.get("errors"):
        problems = [f"person {i.get('person_id')}: {i.get('error')}" for i in resp.get("items") or []
                    if i.get("outcome") == "error"]
        raise ValueError("could not link " + "; ".join(problems or ["some people"]))
    return resp


def _memberships(token: str, person_id: int) -> list:
    out, offset = [], 0
    while True:
        page = call(f"/people/{person_id}/memberships?limit=200&offset={offset}", token)
        out += page.get("items") or []
        if not page.get("has_more") or not page.get("items"):
            return out
        offset += len(page["items"])


def _is_done(a: dict) -> bool:
    return a.get("step_slug") == "done"


def _is_open(a: dict) -> bool:
    return a.get("step_slug") not in FINISHED_STEPS


def _brief(a: dict, person_id: int, me: int) -> dict:
    step = next((p.get("step_slug") for p in a.get("people") or [] if p.get("id") == person_id), None)
    return {"action_id": a["id"], "name": a.get("name"), "url": a.get("url"),
            "mission_name": a.get("mission_name"), "step_slug": a.get("step_slug"),
            "journey": a.get("journey_name"),
            "responsible_person_id": a.get("responsible_person_id"),
            "due": (a.get("follow_up_after") or "")[:10] or None,
            "finished_on": str(local_date(a["finished_at"])) if a.get("finished_at") else None,
            "mine": a.get("responsible_person_id") == me,
            "their_step": step}


SYSTEM_NOTE_PREFIXES = ("Action created", "Bulk API", "Captured by Daybook", "Mission created", "Quest created",
                        START_PREFIX)


def _done_note(token: str, action_id: int):
    """The newest note someone wrote on a finished action (what was actually done), or None.

    An action is named as its next step, so its name can undersell the result; the note
    written when it was finished says what came of it."""
    for n in call(f"/holons/{action_id}/notes?limit=10", token).get("items") or []:
        body = (n.get("body") or "").split("\n\n— via API")[0].strip()
        if body and not body.startswith(SYSTEM_NOTE_PREFIXES):
            return body
    return None


def collaborator_view(token: str, cfg: dict, person_id: int, since) -> dict:
    """Everything shared with one person, for an update: their quests and missions with what
    is open and what was done on or after `since` (a date, or None for everything), what they
    are waiting on from the user and the user from them, and linked actions outside those quests."""
    me = cfg.get("person_id")
    person = call(f"/people/{person_id}", token)
    work = [m["holon"] for m in _memberships(token, person_id)
            if m.get("journey_slug") == COLLABORATOR_JOURNEY and (m.get("holon") or {}).get("type") in WORK_TYPES]
    linked_ids = {h["id"] for h in work}
    seen, quests, truncated = set(), [], False
    # Quests first: a quest's actions include its missions', so a mission under a linked quest is covered.
    for h in sorted(work, key=lambda h: h["type"] != "quest"):
        if h["type"] == "mission" and h.get("parent_id") in linked_ids:
            continue
        resp = call(f"/actions?within_id={h['id']}&finished=all&responsible=any&group=quest", token)
        truncated |= bool(resp.get("truncated"))
        acts = [a for a in _items(resp) if a["id"] not in seen]
        seen.update(a["id"] for a in acts)
        quests.append({
            "holon_id": h["id"], "name": h.get("name"), "type": h["type"],
            "url": f"{APP}/{h['slug']}/" if h.get("slug") else None,
            "done_since": [_brief(a, person_id, me) for a in acts if _is_done(a) and a.get("finished_at")
                           and (since is None or local_date(a["finished_at"]) >= since)],
            "open": [_brief(a, person_id, me) for a in acts if _is_open(a)],
        })
    resp = call(f"/actions?person={person_id}&finished=all&group=quest", token)
    truncated |= bool(resp.get("truncated"))
    linked = _items(resp)

    def on_step(step):
        return [_brief(a, person_id, me) for a in linked if _is_open(a)
                and any(p.get("id") == person_id and p.get("step_slug") == step for p in a.get("people") or [])]
    outside = [a for a in linked if a["id"] not in seen]
    result = {
        "person": {"id": person.get("id", person_id), "name": person.get("name"),
                   "email": (person.get("contact") or {}).get("email")},
        "quests": quests,
        "promised_to_them": on_step("promised-to-them"),
        "waiting_on_them": on_step("waiting-on-them"),
        "other_open": [_brief(a, person_id, me) for a in outside if _is_open(a)],
        "other_done_since": [_brief(a, person_id, me) for a in outside if _is_done(a) and a.get("finished_at")
                             and (since is None or local_date(a["finished_at"]) >= since)],
        "truncated": truncated,
    }
    for item in [a for q in quests for a in q["done_since"]] + result["other_done_since"]:
        item["done_note"] = _done_note(token, item["action_id"])
    return result
