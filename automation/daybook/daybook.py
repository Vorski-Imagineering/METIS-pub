#!/usr/bin/env python3
"""Daybook CLI: the one tool the Daybook skills call.

Every command prints one JSON object. Commands marked (stdin) read a JSON object
from stdin. Exit codes: 0 ok, 1 error, 2 no Daybook config yet (run daybook-setup).

  init          (stdin) write config.json and seed learned/ rules
  propose       --minutes N   rank open actions into today / not today
  commit-plan   (stdin) save the agreed plan, blocks and reasons for drops
  capture       (stdin) create one action in METIS (see metis_ops.capture)
  record        (stdin) record an outcome on an action
  link          (stdin) link people to an existing action
  note          (stdin) append lines to a section of the day file
  event         (stdin) log one event
  close         the day's review: metrics, done, planned but not done, chases due
  rule          (stdin) replace one learned/ rule file, on the user's yes
  next          the focus run's next planned item, and progress so far
"""

import argparse
import json
import re
import sys
from contextlib import contextmanager
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "scripts"))

import daybook_files as df  # noqa: E402
import metis_api  # noqa: E402
import metis_ops  # noqa: E402
import triage  # noqa: E402
from metrics import day_metrics  # noqa: E402

CONFIG_KEYS = ("holder_id", "inbox_quest_id", "person_id", "people_journey")
OUTCOME_EVENTS = {"done": "finished", "waiting": "waiting", "retired": "skipped", "todo": "deferred"}
ID_TAG = re.compile(r"\(#(\d+)\)")
EVENT_TAG = re.compile(r"· event (\S+)\s*$")
RESERVED_EVENT_KEYS = {"ts", "day"}
# A Log line is "- <outcome> (#<id>): <name>, <note>". These outcomes settle a planned item for the
# focus run; a progress `note` does not, so the item stays next.
LOG_LINE = re.compile(r"^- (\w+) \(#(\d+)\):")
SETTLING_OUTCOMES = {"done", "waiting", "todo", "retired"}


class UsageError(Exception):
    pass


@contextmanager
def metis_session():
    with metis_api.session(metis_api.read_credentials()) as (token, _person):
        yield token


def _stdin() -> dict:
    try:
        body = json.load(sys.stdin)
    except ValueError as error:
        raise UsageError(f"stdin is not valid JSON: {error}")
    if not isinstance(body, dict):
        raise UsageError("stdin must be a JSON object")
    return body


def _proposal_path(day: date) -> Path:
    return df.daybook_dir() / "days" / f"{day.isoformat()}.proposal.json"


def _proposal(day: date) -> dict:
    path = _proposal_path(day)
    if not path.exists():
        return {}
    items = json.loads(path.read_text(encoding="utf-8"))
    return {i["action_id"]: i for i in items.get("today", []) + items.get("not_today", [])}


def _name(known: dict, names: dict, aid: int) -> str:
    return names.get(aid) or (known.get(aid) or {}).get("name") or "action"


def _label(known: dict, names: dict, aid: int) -> str:
    """A plan line's text. It always carries `(#id)`, which is how a replan finds the ticks."""
    url = (known.get(aid) or {}).get("url") or ""
    return f"{_name(known, names, aid)} (#{aid}) {url}".rstrip()


def _tagged_id(line: str):
    # The last tag: a name may itself contain "(#887)", but the id tag comes after it.
    tags = ID_TAG.findall(line)
    return int(tags[-1]) if tags else None


def cmd_init(args, day):
    cfg = _stdin()
    missing = [k for k in CONFIG_KEYS if k not in cfg]
    if missing:
        raise UsageError(f"config needs {', '.join(missing)}")
    df.write_config({k: cfg[k] for k in CONFIG_KEYS})
    df.ensure_rules()
    return df.read_config()


def cmd_propose(args, day):
    cfg = df.read_config()
    with metis_session() as token:
        snap = metis_ops.snapshot(token, cfg, day)
    focus = set(snap["focus_quest_ids"])
    rules = df.read_rules()
    est = df.estimates(rules)
    plan = triage.plan_day([triage.from_action(a, focus, est["action_min"], est["chase_min"]) for a in snap["open"]],
                           day, args.minutes)
    out = {
        "today": [i.to_dict(day) for i in plan.today],
        "not_today": [i.to_dict(day) for i in plan.not_today],
        "minutes_planned": plan.minutes_planned,
        "over_capacity": plan.over_capacity,
        "truncated": snap.get("open_truncated", snap["truncated"]),
        "open_total": snap.get("open_total"),
        "rules": rules,
        "estimates": est,
    }
    path = _proposal_path(day)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"today": out["today"], "not_today": out["not_today"]}, indent=1), encoding="utf-8")
    for it in plan.today:
        df.log_event(day, "proposed", action_id=it.action_id, estimate_min=it.estimate_min)
    return out


def _ids(value, field: str) -> list:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(i, int) and not isinstance(i, bool) for i in value):
        raise UsageError(f"{field} must be a list of action ids (integers)")
    return value


def _plan_state(events: list) -> dict:
    """Each action's latest planning state: proposed, chosen or dropped."""
    state = {}
    for e in events:
        if e["kind"] == "proposed":
            state.setdefault(e["action_id"], "proposed")
        elif e["kind"] in ("chosen", "dropped"):
            state[e["action_id"]] = e["kind"]
    return state


def cmd_commit_plan(args, day):
    # Validate everything before writing anything, so a bad call leaves the day untouched.
    body = _stdin()
    today_ids = _ids(body.get("today"), "today")
    later_ids = _ids(body.get("not_today"), "not_today")
    try:
        reasons = {int(k): str(v) for k, v in (body.get("reasons") or {}).items()}
    except (TypeError, ValueError, AttributeError):
        raise UsageError("reasons must map action ids to text")
    try:
        names = {int(k): str(v) for k, v in (body.get("names") or {}).items()}
    except (TypeError, ValueError, AttributeError):
        raise UsageError("names must map action ids to text")
    blocks = body.get("blocks") or []
    if not isinstance(blocks, list) or not all(isinstance(b, dict) and "start" in b and "end" in b for b in blocks):
        raise UsageError("each block needs start and end")
    for b in blocks:
        _ids(b.get("action_ids"), "block action_ids")
        if b.get("event_id") is not None and not (isinstance(b["event_id"], str)
                                                   and re.fullmatch(r"\S+", b["event_id"])):
            raise UsageError("a block's event_id must be the calendar event's id, as text")
    known = _proposal(day)
    events, _ = df.read_events(day)
    state = _plan_state(events)

    # A re-run (midday replan) replaces the plan; items already ticked stay ticked.
    ticked = {_tagged_id(line) for line in df.section_lines(day, "Plan") if line.startswith("- [x]")}
    old_event_ids = [m.group(1) for m in map(EVENT_TAG.search, df.section_lines(day, "Blocks")) if m]
    plan_lines = [f"- [{'x' if i in ticked else ' '}] {_label(known, names, i)}" for i in today_ids]
    df.replace_section(day, "Plan", plan_lines)
    df.replace_section(day, "Not today", [f"- {_label(known, names, i)}" + (f": {reasons[i]}" if i in reasons else "")
                                          for i in later_ids])
    df.replace_section(day, "Blocks", [
        f"- {b['start']}–{b['end']}: "
        + ", ".join(f"{_name(known, names, i)} (#{i})" for i in b.get("action_ids") or [])
        + (f" · event {b['event_id']}" if b.get("event_id") else "")
        for b in blocks])
    kept = {b.get("event_id") for b in blocks}
    for aid in today_ids:
        if state.get(aid) != "chosen":
            df.log_event(day, "chosen", action_id=aid, estimate_min=(known.get(aid) or {}).get("estimate_min"))
    for aid in sorted(a for a, s in state.items() if a not in today_ids and s != "dropped"):
        df.log_event(day, "dropped", action_id=aid, reason=reasons.get(aid))
    return {"saved": str(df.ensure_day(day)), "today": today_ids, "not_today": later_ids, "blocks": len(blocks),
            # Calendar events of blocks this plan no longer has: Daybook's own, to remove on the user's yes.
            "replaced_event_ids": [e for e in old_event_ids if e not in kept]}


def cmd_link(args, day):
    body = _stdin()
    cfg = df.read_config()
    aid, people = body.get("action_id"), body.get("people")
    if not isinstance(aid, int) or not isinstance(people, list):
        raise UsageError("link needs an integer action_id and a people list")
    with metis_session() as token:
        result = metis_ops.link_people(token, cfg, aid, people)
    return {"action_id": aid, "metis": result}


def cmd_capture(args, day):
    spec = _stdin()
    cfg = df.read_config()
    with metis_session() as token:
        result = metis_ops.capture(token, cfg, spec)
    df.log_event(day, "captured", action_id=result.get("action_id"), status=result["status"],
                 source=spec.get("source_link"))
    return result


def cmd_record(args, day):
    body = _stdin()
    df.read_config()
    aid, outcome, note = body.get("action_id"), body.get("outcome"), body.get("note") or ""
    if not isinstance(aid, int) or outcome not in metis_ops.OUTCOMES:
        raise UsageError(f"record needs an integer action_id and an outcome in {sorted(metis_ops.OUTCOMES)}")
    with metis_session() as token:
        result = metis_ops.record(token, aid, outcome, note, body.get("due"))
    if outcome in OUTCOME_EVENTS:
        extra = {k: body[k] for k in ("actual_min", "estimate_min", "due") if body.get(k) is not None}
        df.log_event(day, OUTCOME_EVENTS[outcome], action_id=aid, **extra)
    known = _proposal(day)
    line = _plan_line(day, aid)
    name = (known.get(aid) or {}).get("name") or (line and _plan_name(line, aid)) or "action"
    df.append_section(day, "Log", [f"- {outcome} (#{aid}): {name}, {note}".rstrip(", ")])
    ticked = outcome == "done" and _tick(day, aid)
    return {"action_id": aid, "outcome": outcome, "ticked": ticked, "metis": result}


def _plan_line(day: date, aid: int):
    return next((line for line in df.section_lines(day, "Plan")
                 if line.startswith("- [") and _tagged_id(line) == aid), None)


def _plan_name(line: str, aid: int) -> str:
    return line[6:].rpartition(f" (#{aid})")[0].strip()


def _tick(day: date, aid: int) -> bool:
    """Tick the plan line of a done action. False when it isn't in today's plan."""
    lines = df.section_lines(day, "Plan")
    new = ["- [x]" + line[5:] if line.startswith("- [ ]") and _tagged_id(line) == aid else line for line in lines]
    if new == lines:
        return False
    df.replace_section(day, "Plan", new)
    return True


def cmd_next(args, day):
    planned = [(line, _tagged_id(line)) for line in df.section_lines(day, "Plan") if line.startswith("- [")]
    settled = {int(m.group(2)) for m in map(LOG_LINE.match, df.section_lines(day, "Log"))
               if m and m.group(1) in SETTLING_OUTCOMES}
    left = [(line, aid) for line, aid in planned
            if aid is not None and not line.startswith("- [x]") and aid not in settled]
    out = {"planned": len(planned), "done": sum(line.startswith("- [x]") for line, _ in planned),
           "left": len(left), "next": None}
    if left:
        line, aid = left[0]
        it = _proposal(day).get(aid) or {}
        out["next"] = {"action_id": aid, "name": it.get("name") or _plan_name(line, aid), "url": it.get("url"),
                       "quest_name": it.get("quest_name"), "waiting_on": it.get("waiting_on") or [],
                       "estimate_min": it.get("estimate_min")}
    return out


def cmd_note(args, day):
    body = _stdin()
    section, lines, level = body.get("section"), body.get("lines") or [], body.get("level")
    if section not in df.SECTIONS:
        raise UsageError(f"note needs a section in {', '.join(df.SECTIONS)}")
    if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
        raise UsageError("lines must be a list of strings, one per line")
    if level is not None and (isinstance(level, bool) or not isinstance(level, (int, float))):
        raise UsageError("level must be a number")
    df.append_section(day, section, lines)
    if section == "Energy" and level is not None:
        df.log_event(day, "energy", level=level)
    return {"section": section, "lines": len(lines)}


def cmd_event(args, day):
    body = _stdin()
    kind = body.pop("kind", None)
    reserved = sorted(RESERVED_EVENT_KEYS & set(body))
    if reserved:
        raise UsageError(f"an event cannot set {', '.join(reserved)}")
    return df.log_event(day, kind, **body)


def cmd_rule(args, day):
    body = _stdin()
    df.read_config()
    path, previous = df.write_rule(body.get("name"), body.get("text"))
    return {"rule": body.get("name"), "saved": str(path), "previous": previous}


def _brief(a: dict, known: dict, aid: int, today: date) -> dict:
    """What the day close needs about one action: who it is for and whether it is a promise."""
    if a is None:
        return {"action_id": aid, "name": (known.get(aid) or {}).get("name"),
                "url": (known.get(aid) or {}).get("url"), "found": False}
    item = triage.from_action(a, set())
    return {"action_id": aid, "name": item.name, "url": item.url, "quest_name": item.quest_name,
            "step_slug": item.step_slug, "due": item.due.isoformat() if item.due else None,
            "chase_due": item.step_slug == "waiting" and item.due is not None and item.due <= today,
            "commitment": item.commitment, "waiting_on": item.waiting_on,
            "promised_to": [p.get("name") for p in a.get("people") or [] if p.get("step_slug") == "promised-to-them"],
            "found": True}


def cmd_close(args, day):
    cfg = df.read_config()
    with metis_session() as token:
        snap = metis_ops.snapshot(token, cfg, day)
    events, bad = df.read_events(day)
    done = set(snap["done_today_ids"])
    open_by_id = {a["id"]: a for a in snap["open"]}
    known = _proposal(day)
    chosen = []
    for e in events:
        if e["kind"] == "chosen" and e.get("action_id") not in chosen:
            chosen.append(e["action_id"])
        elif e["kind"] == "dropped" and e.get("action_id") in chosen:
            chosen.remove(e["action_id"])
    return {
        "metrics": day_metrics(events, done),
        "done_today_ids": sorted(done),
        "planned_not_done": [_brief(open_by_id.get(a), known, a, day) for a in chosen if a not in done],
        # Promises to chase whose date has come, planned or not.
        "chase_due": [_brief(a, known, a["id"], day) for a in snap["open"]
                      if a.get("step_slug") == "waiting" and a.get("follow_up_after")
                      and a["follow_up_after"][:10] <= day.isoformat()],
        "truncated": snap.get("done_truncated", snap["truncated"]),
        "malformed_log_lines": bad,
    }


COMMANDS = {
    "init": cmd_init, "propose": cmd_propose, "commit-plan": cmd_commit_plan, "capture": cmd_capture,
    "record": cmd_record, "link": cmd_link, "note": cmd_note, "event": cmd_event, "close": cmd_close,
    "rule": cmd_rule, "next": cmd_next,
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=sorted(COMMANDS))
    parser.add_argument("--date", type=date.fromisoformat, default=None, help="YYYY-MM-DD, default today")
    parser.add_argument("--minutes", type=int, default=360, help="free minutes for propose")
    args = parser.parse_args()
    day = args.date or date.today()
    try:
        out, status = COMMANDS[args.command](args, day), 0
    except FileNotFoundError as error:
        out, status = {"error": str(error)}, 2
    except (UsageError, ValueError, KeyError) as error:
        out, status = {"error": str(error)}, 1
    except metis_api.REQUEST_ERRORS + (metis_api.HTTPError,) as error:
        out, status = {"error": f"METIS call failed: {error}"}, 1
    print(json.dumps(out, ensure_ascii=False, default=str))
    return status


if __name__ == "__main__":
    sys.exit(main())
