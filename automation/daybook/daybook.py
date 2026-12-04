#!/usr/bin/env python3
"""Daybook CLI: the one tool the Daybook skills call.

Every command prints one JSON object. Commands marked (stdin) read a JSON object
from stdin. Exit codes: 0 ok, 1 error, 2 no Daybook config yet (run daybook-setup).

  init          (stdin) write config.json and seed learned/ rules
  propose       --minutes N   rank open actions into today / not today
  commit-plan   (stdin) save the agreed plan, blocks and reasons for drops
  capture       (stdin) create one action in METIS (see metis_ops.capture). Optional "type_slug"
                (class) and "journey_slug" (workflow) are checked against the parent, passed to
                METIS and read back; "dry_run": true validates without writing
  capture-options (stdin) {"parent_id": n} the action classes and workflows that parent accepts
  record        (stdin) record an outcome on an action
  link          (stdin) link people to an existing action
  note          (stdin) append lines to a section of the day file
  event         (stdin) log one event
  close         the day's review: metrics, done, planned but not done, chases due
  rule          (stdin) replace one learned/ rule file, on the user's yes
  next          the focus run's next planned item, and progress so far
  week          the weekly review: the 7 days to --date, quests to review, collaborators
  focus         (stdin) set or clear the week's focus quests (local week file), on the user's yes
  commitment    (stdin) add or clear commitments (local commitments file)
  estimate      (stdin) set or clear an action's own time estimate (local estimates file)
  activity      when you worked on --date: spans of talking to agents (local activity log)
  collaborators (stdin) link people to a quest or mission as its collaborators
  update        (stdin) what is shared with one person, since their last update, for an email
  update-sent   (stdin) record that a person got an update on --date (local updates file)
  start         (stdin) start a work session on one action: In progress in METIS, started event
  current       (stdin) this session's open start and its minutes so far (wall, active, earlier)
  left          what is left of today's plan: remaining minutes per item, blocks still ahead
"""

import argparse
import json
import re
import sys
from collections import Counter
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "scripts"))

import daybook_files as df  # noqa: E402
import metis_api  # noqa: E402
import metis_ops  # noqa: E402
import triage  # noqa: E402
from metrics import day_metrics, week_metrics  # noqa: E402

CONFIG_KEYS = ("holder_id", "inbox_quest_id", "person_id", "people_journey")
OUTCOME_EVENTS = {"done": "finished", "waiting": "waiting", "retired": "skipped", "todo": "deferred",
                  "paused": "paused"}
# Events that end a work session on an action (action-done records one of them).
SESSION_ENDS = {"finished", "waiting", "skipped", "deferred", "paused"}
LOOKBACK_DAYS = 14
BLOCK_LINE = re.compile(r"^- (\d{1,2}:\d{2})[–-](\d{1,2}:\d{2}):")
EVENT_TAG = re.compile(r"· event (\S+)\s*$")
RESERVED_EVENT_KEYS = {"ts", "day"}
# A Log line is "- <outcome> (#<id>): <name>, <note>". These outcomes settle a planned item for the
# focus run; a progress `note` does not, so the item stays next.
LOG_LINE = re.compile(rf"^- (\w+) \(#({df.ACTION_ID_PATTERN})\):")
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


def _name(known: dict, names: dict, aid) -> str:
    return names.get(aid) or (known.get(aid) or {}).get("name") or "action"


def _label(known: dict, names: dict, aid) -> str:
    """A plan line's text. It always carries `(#id)`, which is how a replan finds the ticks."""
    url = (known.get(aid) or {}).get("url") or ""
    return f"{_name(known, names, aid)} (#{aid}) {url}".rstrip()


def _action_order(aid):
    return isinstance(aid, str), aid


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
    commitments = df.read_commitments()
    focus_week = df.read_focus(day)
    with metis_session() as token:
        snap = metis_ops.snapshot(token, cfg, day, commitment_ids=list(commitments))
    focus = {q["quest_id"] for q in focus_week["quests"]}
    rules = df.read_rules()
    est = df.estimates(rules)
    own = {aid: e["minutes"] for aid, e in df.read_estimates().items()}
    est["per_action"] = len(own)
    items = [triage.from_action(a, focus, est["action_min"], est["chase_min"], set(commitments), estimates=own)
             for a in snap["open"]]
    plan = triage.plan_day(items, day, args.minutes)
    out = {
        "overdue": triage.overdue(items, day),
        "today": [i.to_dict(day) for i in plan.today],
        "not_today": [i.to_dict(day) for i in plan.not_today],
        "minutes_planned": plan.minutes_planned,
        "over_capacity": plan.over_capacity,
        "truncated": snap.get("open_truncated", snap["truncated"]),
        "open_total": snap.get("open_total"),
        "outreach_open_total": snap.get("outreach_open_total"),
        "outreach_error": snap.get("outreach_error"),
        "rules": rules,
        "estimates": est,
        "focus": focus_week,
    }
    path = _proposal_path(day)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({k: out[k] for k in ("today", "not_today", "overdue")}, indent=1), encoding="utf-8")
    for it in plan.today:
        df.log_event(day, "proposed", action_id=it.action_id, estimate_min=it.estimate_min)
    return out


def _ids(value, field: str) -> list:
    if value is None:
        return []
    if not isinstance(value, list) or not all(map(df.is_action_id, value)):
        raise UsageError(f"{field} must be a list of integer or outreach:<id> action ids")
    return value


def _action_text(value, field: str) -> dict:
    if not isinstance(value, dict):
        raise UsageError(f"{field} must map action ids to text")
    result = {df.parse_action_id(k): str(v) for k, v in value.items()}
    if None in result:
        raise UsageError(f"{field} must map action ids to text")
    return result


def _plan_state(events: list) -> dict:
    """Each action's latest planning state: proposed, chosen or dropped."""
    state = {}
    for e in events:
        if e["kind"] == "proposed":
            state.setdefault(e["action_id"], "proposed")
        elif e["kind"] in ("chosen", "dropped"):
            state[e["action_id"]] = e["kind"]
    return state


def _proposed_overdue(day) -> list:
    """The ids `propose` last reported as overdue for this day."""
    path = _proposal_path(day)
    if not path.exists():
        return []
    return [i["action_id"] for i in json.loads(path.read_text(encoding="utf-8")).get("overdue", [])]


def cmd_commit_plan(args, day):
    # Validate everything before writing anything, so a bad call leaves the day untouched.
    body = _stdin()
    today_ids = _ids(body.get("today"), "today")
    later_ids = _ids(body.get("not_today"), "not_today")
    reasons = _action_text(body.get("reasons") or {}, "reasons")
    names = _action_text(body.get("names") or {}, "names")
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
    ticked = {df.tagged_action_id(line) for line in df.section_lines(day, "Plan") if line.startswith("- [x]")}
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
    for aid in sorted((a for a, s in state.items() if a not in today_ids and s != "dropped"), key=_action_order):
        df.log_event(day, "dropped", action_id=aid, reason=reasons.get(aid))
    settled = {df.parse_action_id(m.group(2)) for m in map(LOG_LINE.match, df.section_lines(day, "Log"))
               if m and m.group(1) in SETTLING_OUTCOMES}
    shown = set(today_ids) | set(later_ids) | settled
    return {"overdue_missing": [i for i in _proposed_overdue(day) if i not in shown],
            "saved": str(df.ensure_day(day)), "today": today_ids, "not_today": later_ids, "blocks": len(blocks),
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
    if result["status"] in ("preview", "unavailable"):
        return result  # nothing was written
    df.log_event(day, "captured", action_id=result.get("action_id"), status=result["status"],
                 source=spec.get("source_link"))
    if spec.get("commitment") and isinstance(result.get("action_id"), int) and not result.get("finished"):
        changed = df.set_commitments(day, [{"action_id": result["action_id"], "name": spec.get("name"),
                                            "to": spec.get("promised_to")}], [])
        if changed["added"]:
            df.log_event(day, "commitment_changed", action_id=result["action_id"], commitment=True)
        result["commitment"] = True
    return result


def cmd_capture_options(args, day):
    """The action classes and workflows the parent (default: the Inbox) accepts."""
    body = _stdin()
    cfg = df.read_config()
    parent = body.get("parent_id") or cfg["inbox_quest_id"]
    if not isinstance(parent, int) or isinstance(parent, bool):
        raise UsageError("parent_id must be an integer holon id")
    with metis_session() as token:
        return metis_ops.capture_options(token, parent)


def cmd_record(args, day):
    body = _stdin()
    df.read_config()
    aid, outcome, note = body.get("action_id"), body.get("outcome"), body.get("note") or ""
    if not df.is_action_id(aid) or outcome not in metis_ops.OUTCOMES:
        raise UsageError(f"record needs an integer or outreach:<id> action_id and an outcome in {sorted(metis_ops.OUTCOMES)}")
    outreach = isinstance(aid, str)
    if outreach and (outcome == "waiting" or body.get("due")):
        raise UsageError("Use the Outreach queue to reschedule. Use todo to defer it in Daybook.")
    result = None
    if not outreach or outcome in ("done", "retired"):
        with metis_session() as token:
            if outreach:
                result = metis_ops.outreach_detail(token, aid)
                required = "done" if outcome == "done" else "cancelled"
                if result["outreach_status"] != required:
                    raise UsageError(f"Outreach action {aid} currently shows {result['outreach_status']}. "
                                     f"Record this outcome once Outreach shows {required}.")
            else:
                result = metis_ops.record(token, aid, outcome, note, body.get("due"))
    if outcome in OUTCOME_EVENTS:
        extra = {k: body[k] for k in ("actual_min", "wall_min", "estimate_min", "due", "help")
                 if body.get(k) is not None}
        df.log_event(day, OUTCOME_EVENTS[outcome], action_id=aid, **extra)
    known = _proposal(day)
    line = _plan_line(day, aid)
    name = (known.get(aid) or {}).get("name") or (line and _plan_name(line, aid)) or "action"
    df.append_section(day, "Log", [f"- {outcome} (#{aid}): {name}, {note}".rstrip(", ")])
    ticked = outcome == "done" and _tick(day, aid)
    # A kept or dropped promise is no longer open.
    kept = not outreach and outcome in ("done", "retired") and bool(df.set_commitments(day, [], [aid])["cleared"])
    if kept:
        df.log_event(day, "commitment_changed", action_id=aid, commitment=False)
    # A finished action's estimate has done its job; the log keeps it.
    if outcome in ("done", "retired") and aid in df.read_estimates() and df.set_estimates([], [aid])["cleared"]:
        df.log_event(day, "estimate_changed", action_id=aid, minutes=None)
    return {"action_id": aid, "outcome": outcome, "ticked": ticked, "commitment_cleared": kept, "metis": result}


def _plan_line(day: date, aid):
    return next((line for line in df.section_lines(day, "Plan")
                 if line.startswith("- [") and df.tagged_action_id(line) == aid), None)


def _plan_name(line: str, aid) -> str:
    return line[6:].rpartition(f" (#{aid})")[0].strip()


def _tick(day: date, aid) -> bool:
    """Tick the plan line of a done action. False when it isn't in today's plan."""
    lines = df.section_lines(day, "Plan")
    new = ["- [x]" + line[5:] if line.startswith("- [ ]") and df.tagged_action_id(line) == aid else line for line in lines]
    if new == lines:
        return False
    df.replace_section(day, "Plan", new)
    return True


def cmd_next(args, day):
    planned = [(line, df.tagged_action_id(line)) for line in df.section_lines(day, "Plan") if line.startswith("- [")]
    settled = {df.parse_action_id(m.group(2)) for m in map(LOG_LINE.match, df.section_lines(day, "Log"))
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
        if isinstance(aid, str):
            with metis_session() as token:
                current = metis_ops.outreach_detail(token, aid)
            out["next"].update(_ref(current), outreach_status=current["outreach_status"],
                               scheduled_for=current["scheduled_for"])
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


def cmd_goal(args, day):
    """Set the one goal for the day, or clear it with an empty string. Shown at the top of the plan."""
    body = _stdin()
    goal = body.get("goal")
    if not isinstance(goal, str):
        raise UsageError('goal needs {"goal": "text"}; use "" to clear it')
    goal = " ".join(goal.split())
    df.replace_section(day, "Goal", [goal] if goal else [])
    return {"goal": goal or None}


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


def _brief(a: dict, known: dict, aid, today: date, commitment_ids=frozenset()) -> dict:
    """What the day close needs about one action: who it is for and whether it is a promise."""
    if a is None:
        return {"action_id": aid, "name": (known.get(aid) or {}).get("name"),
                "url": (known.get(aid) or {}).get("url"),
                "quest_name": (known.get(aid) or {}).get("quest_name"), "found": False}
    item = triage.from_action(a, set(), commitment_ids=commitment_ids)
    return {"action_id": aid, "name": item.name, "url": item.url, "quest_name": item.quest_name,
            "step_slug": item.step_slug, "due": item.due.isoformat() if item.due else None,
            "chase_due": item.step_slug == "waiting" and item.due is not None and item.due <= today,
            "commitment": item.commitment, "waiting_on": item.waiting_on,
            "promised_to": [p.get("name") for p in a.get("people") or [] if p.get("step_slug") == "promised-to-them"],
            "found": True, "outreach_status": item.outreach_status, "scheduled_for": item.scheduled_for}


def cmd_close(args, day):
    cfg = df.read_config()
    commitments = set(df.read_commitments())
    with metis_session() as token:
        snap = metis_ops.snapshot(token, cfg, day, commitment_ids=sorted(commitments))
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
        "activity": df.activity_spans(df.read_activity(day)),
        "done_today_ids": sorted(done, key=_action_order),
        "outreach_done_today": [_ref(a) for a in snap.get("outreach_done_today", [])],
        "outreach_error": snap.get("outreach_error"),
        "planned_not_done": [_brief(open_by_id.get(a), known, a, day, commitments) for a in chosen if a not in done],
        # Promises to chase whose date has come, planned or not.
        "chase_due": [_brief(a, known, a["id"], day, commitments) for a in snap["open"]
                      if a.get("step_slug") == "waiting" and a.get("follow_up_after")
                      and a["follow_up_after"][:10] <= day.isoformat()],
        "truncated": snap.get("done_truncated", snap["truncated"]),
        "malformed_log_lines": bad,
    }


WEEK_DAYS = 7
PERSON_LISTS = {"waiting-on-them": "waiting_on_them", "promised-to-them": "promised_to_them"}


def _ref(a: dict) -> dict:
    return {"action_id": a["id"], "name": a.get("name"), "url": a.get("url"), "quest_name": a.get("quest_name")}


def _not_today_reasons(lines: list) -> dict:
    """The reason written after each `Not today` line's `(#id)` tag (and its url), by id."""
    out = {}
    for line in lines:
        aid = df.tagged_action_id(line)
        if aid is None:
            continue
        tag = f"(#{aid})"
        reason = line[line.rindex(tag) + len(tag):].partition(": ")[2].strip()
        if reason:
            out[aid] = reason
    return out


def _collaborators(done: list, open_actions: list) -> list:
    """Each person linked to work done this week or still open, with what is shared with them."""
    people = {}

    def entry(p):
        key = p.get("id") or p.get("name")
        return people.setdefault(key, {"person_id": p.get("id"), "name": p.get("name"), "done_this_week": [],
                                       "promised_to_them": [], "waiting_on_them": [], "involved_open": []})

    for a in done:
        for p in a.get("people") or []:
            entry(p)["done_this_week"].append(_ref(a))
    for a in open_actions:
        due = (a.get("follow_up_after") or "")[:10] or None
        for p in a.get("people") or []:
            entry(p)[PERSON_LISTS.get(p.get("step_slug"), "involved_open")].append(dict(_ref(a), due=due))

    def size(e):
        return sum(len(e[k]) for k in ("done_this_week", "promised_to_them", "waiting_on_them", "involved_open"))
    return sorted(people.values(), key=lambda e: (-size(e), e["name"] or ""))


def _quests(snap: dict, cfg: dict, done: list, focus_ids=frozenset()) -> list:
    out = []
    for q in snap["quests"]:
        out.append({
            "quest_id": q["id"], "name": q.get("name"), "focus": q["id"] in focus_ids,
            "inbox": q["id"] == cfg.get("inbox_quest_id"), "stage": q.get("stage"),
            "done_this_week": sum(1 for a in done if a.get("quest_id") == q["id"]),
            "open_mine": sum(1 for a in snap["open"] if a.get("quest_id") == q["id"]),
            "done": q.get("done"), "total": q.get("total"), "overdue": q.get("overdue"),
            "next_due": q.get("next_due"), "last_moved": q.get("last_moved"),
        })
    return sorted(out, key=lambda q: (not q["focus"], -q["done_this_week"], -q["open_mine"], q["name"] or ""))


def cmd_week(args, day):
    cfg = df.read_config()
    days = [day - timedelta(days=n) for n in range(WEEK_DAYS - 1, -1, -1)]
    focus_week = df.read_focus(day)
    commitments = df.read_commitments()
    with metis_session() as token:
        # A day early: finished_since counts from UTC midnight, and the days here are local.
        snap = metis_ops.week_snapshot(token, cfg, days[0] - timedelta(days=1),
                                       commitment_ids=list(commitments), focus_quests=focus_week["quests"])
    done_by_day = {d: set() for d in days}
    done = []
    for a in snap["done"]:
        finished_on = metis_ops.local_date(a["finished_at"])
        if finished_on in done_by_day:
            done_by_day[finished_on].add(a["id"])
            done.append(a)
    names = {a["id"]: a.get("name") for a in snap["open"] + done}
    per_day, dropped, learnings, planned_days, bad_total = [], [], [], Counter(), 0
    for d in days:
        events, bad = df.read_events(d)
        bad_total += bad
        sections = df.read_sections(d)
        for aid, item in _proposal(d).items():
            names.setdefault(aid, item.get("name"))
        per_day.append({"date": d.isoformat(), "weekday": d.strftime("%A"), "logged": bool(events),
                        "day_file": sections is not None, **day_metrics(events, done_by_day[d]),
                        "diary": (sections or {}).get("Diary", [])})
        state = _plan_state(events)
        planned_days.update(aid for aid, s in state.items() if s == "chosen")
        written = _not_today_reasons((sections or {}).get("Not today", []))
        logged = {e["action_id"]: e.get("reason") for e in events if e["kind"] == "dropped"}
        # Dropped from the proposal, or put in Not today with a reason (no event when never proposed).
        not_chosen = {a for a, s in state.items() if s == "dropped"} | {a for a in written if state.get(a) != "chosen"}
        for aid in sorted(not_chosen, key=_action_order):
            dropped.append({"date": d.isoformat(), "action_id": aid, "name": names.get(aid),
                            "reason": written.get(aid) or logged.get(aid)})
        lines = (sections or {}).get("Learnings")
        if lines is None:
            lines = [e["text"] for e in events if e["kind"] == "learning" and e.get("text")]
        learnings += [{"date": d.isoformat(), "text": line} for line in lines]
    done_ids = {a["id"] for a in done}
    return {
        "start": days[0].isoformat(), "end": days[-1].isoformat(),
        "week": week_metrics(per_day),
        "days": per_day,
        "dropped": dropped,
        "dropped_reasons": Counter(r["reason"].strip().lower() for r in dropped if r["reason"]).most_common(),
        # Planned on two or more days: often too big, or not really wanted.
        "replanned": [{"action_id": aid, "name": names.get(aid), "days_planned": n, "done": aid in done_ids}
                      for aid, n in planned_days.most_common() if n >= 2],
        "learnings": learnings,
        "done": [_ref(a) for a in done],
        "quests": _quests(snap, cfg, done, {q["quest_id"] for q in focus_week["quests"]}),
        "focus": focus_week,
        "commitments": [{"action_id": aid, "name": c["name"]} for aid, c in commitments.items()],
        "collaborators": _collaborators(done, snap["open"]),
        "outreach_open_by_status": Counter(a["outreach_status"] for a in snap["open"] if "outreach_status" in a),
        "rules": df.read_rules(),
        "truncated": {"open": snap["open_truncated"], "done": snap["done_truncated"]},
        "outreach_error": snap.get("outreach_error"),
        "malformed_log_lines": bad_total,
    }


def _named(values, key: str, label: str, *, outreach=False) -> list:
    """A list of ids, or of {key: id, "name": ...} dicts, as (id, name) pairs."""
    if values is None:
        return []
    if not isinstance(values, list):
        raise UsageError(f"{label} must be a list")
    out = []
    for v in values:
        if isinstance(v, dict):
            v, name = v.get(key), v.get("name")
        else:
            name = None
        if type(v) is not int and not (outreach and isinstance(v, str) and df.parse_action_id(v) == v):
            kind = "integer or outreach:<id>" if outreach else "integer"
            raise UsageError(f"{label} needs {kind} ids (or objects with {key})")
        out.append((v, name))
    return out


def cmd_focus(args, day):
    """Set the focus quests of the week of --date. Pass the Monday of the week being planned."""
    body = _stdin()
    df.read_config()
    on, off = _named(body.get("set"), "quest_id", "set"), [q for q, _ in _named(body.get("clear"), "quest_id", "clear")]
    if not on and not off:
        raise UsageError("focus needs quests in set or clear")
    if {q for q, _ in on} & set(off):
        raise UsageError("a quest cannot be in both set and clear")
    result = df.write_focus(day, on, off)
    for qid in result["added"]:
        df.log_event(day, "focus_changed", quest_id=qid, focus=True, week=result["week"])
    for qid in result["cleared"]:
        df.log_event(day, "focus_changed", quest_id=qid, focus=False, week=result["week"])
    return result


def cmd_commitment(args, day):
    """Add commitments ({action_id, name, to}) or clear them (action ids) in the local file."""
    body = _stdin()
    df.read_config()
    add = body.get("set") or []
    if not isinstance(add, list) or not all(isinstance(c, dict) for c in add):
        raise UsageError("set must be a list of {action_id, name, to}")
    for c in add:
        if not isinstance(c.get("action_id"), int) or isinstance(c.get("action_id"), bool):
            raise UsageError("each commitment needs an integer action_id")
    off = [a for a, _ in _named(body.get("clear"), "action_id", "clear")]
    if not add and not off:
        raise UsageError("commitment needs set or clear")
    result = df.set_commitments(day, add, off)
    for aid in result["added"]:
        df.log_event(day, "commitment_changed", action_id=aid, commitment=True)
    for aid in result["cleared"]:
        df.log_event(day, "commitment_changed", action_id=aid, commitment=False)
    return result


def cmd_activity(args, day):
    """Working spans for --date from the activity log the prompt hook writes. Reads only."""
    return {"date": day.isoformat(), **df.activity_spans(df.read_activity(day))}


def cmd_estimate(args, day):
    """Set ({action_id, minutes, name}) or clear (action ids) an action's own estimate."""
    body = _stdin()
    df.read_config()
    add = body.get("set") or []
    if not isinstance(add, list) or not all(isinstance(e, dict) for e in add):
        raise UsageError("set must be a list of {action_id, minutes, name}")
    for e in add:
        aid, minutes = e.get("action_id"), e.get("minutes")
        if not df.is_action_id(aid) or (type(aid) is int and aid <= 0):
            raise UsageError("each estimate needs a positive integer or outreach:<id> action_id")
        if type(minutes) is not int or minutes <= 0:
            raise UsageError("each estimate needs positive integer minutes")
    off = [a for a, _ in _named(body.get("clear"), "action_id", "clear", outreach=True)]
    if not add and not off:
        raise UsageError("estimate needs set or clear")
    result = df.set_estimates(add, off)
    minutes = {e["action_id"]: e["minutes"] for e in add}
    for aid in result["set"]:
        df.log_event(day, "estimate_changed", action_id=aid, minutes=minutes[aid])
    for aid in result["cleared"]:
        df.log_event(day, "estimate_changed", action_id=aid, minutes=None)
    return result


UPDATE_FIRST_DAYS = 14  # a first update covers the last two weeks


def _person_id(body: dict) -> int:
    pid = body.get("person_id")
    if type(pid) is not int:
        raise UsageError("needs an integer person_id")
    return pid


def cmd_collaborators(args, day):
    body = _stdin()
    df.read_config()
    hid, add = body.get("holon_id"), body.get("add")
    if type(hid) is not int or not isinstance(add, list):
        raise UsageError("collaborators needs an integer holon_id and an add list of person ids")
    with metis_session() as token:
        result = metis_ops.link_collaborators(token, hid, add)
    return {"holon_id": hid, "metis": result}


def cmd_update(args, day):
    body = _stdin()
    cfg = df.read_config()
    pid = _person_id(body)
    last = (df.read_updates().get(pid) or {}).get("date")
    if body.get("since"):
        since = date.fromisoformat(body["since"])
    else:
        since = last or day - timedelta(days=UPDATE_FIRST_DAYS)
    with metis_session() as token:
        view = metis_ops.collaborator_view(token, cfg, pid, since)
    return {"since": since.isoformat(), "last_update": last.isoformat() if last else None,
            "first_update": last is None, **view}


def cmd_update_sent(args, day):
    body = _stdin()
    df.read_config()
    pid = _person_id(body)
    result = df.set_update(pid, body.get("name"), day)
    df.log_event(day, "update_sent", person_id=pid)
    return result


def _now():
    return datetime.now().astimezone()


def _estimate(day: date, aid):
    own = df.read_estimates().get(aid)
    return own["minutes"] if own else (_proposal(day).get(aid) or {}).get("estimate_min")


def _blocks(day: date) -> list:
    out = []
    for line in df.section_lines(day, "Blocks"):
        m = BLOCK_LINE.match(line)
        if m:
            tag = EVENT_TAG.search(line)
            out.append({"start": m.group(1).zfill(5), "end": m.group(2).zfill(5),
                        "action_ids": [df.parse_action_id(x.group(1)) for x in df.ACTION_ID_TAG.finditer(line)],
                        "event_id": tag.group(1) if tag else None})
    return out


def cmd_start(args, day):
    """Start a work session on one Audax action (action-start)."""
    body = _stdin()
    cfg = df.read_config()
    aid, intent = body.get("action_id"), (body.get("intent") or "").strip()
    if isinstance(aid, str) and df.is_action_id(aid):
        raise UsageError("Outreach items are worked in the Outreach queue: " + metis_ops.OUTREACH_URL)
    if type(aid) is not int or aid <= 0:
        raise UsageError("start needs a positive integer action_id")
    note = f"{metis_ops.START_PREFIX} {intent or 'work session'}"
    with metis_session() as token:
        brief = metis_ops.action_brief(token, aid, cfg.get("people_journey") or "action-people")
        moved = metis_ops.start(token, aid, note, brief.get("step_slug"))
    line = _plan_line(day, aid)
    block = next((b for b in _blocks(day) if aid in b["action_ids"]), None)
    estimate = _estimate(day, aid)
    meta = {k: body.get(k) for k in ("session_id", "agent", "cwd") if body.get(k)}
    df.log_event(day, "started", action_id=aid, name=brief.get("name"), estimate_min=estimate,
                 block_start=block["start"] if block else None, **meta)
    df.append_section(day, "Log", [f"- started (#{aid}): {brief.get('name') or 'action'}, {intent}".rstrip(", ")])
    commitment = df.read_commitments().get(aid)
    return {**brief, **moved, "planned": line is not None, "ticked": bool(line and line.startswith("- [x]")),
            "block": block, "estimate_min": estimate, "commitment": commitment, "started": _now().strftime("%H:%M")}


def _recent_events(day: date) -> list:
    """The last LOOKBACK_DAYS of events, oldest first, in the order they were written."""
    out = []
    for back in range(LOOKBACK_DAYS, -1, -1):
        out += df.read_events(day - timedelta(days=back))[0]
    return out


def _active_min(start, end, prompts) -> int:
    """Minutes between start and end, leaving out silences longer than ACTIVITY_GAP_MIN."""
    total, prev = 0.0, start
    for t in [p for p in prompts if start < p < end] + [end]:
        gap = (t - prev).total_seconds()
        if gap <= df.ACTIVITY_GAP_MIN * 60:
            total += gap
        prev = t
    return int(total // 60)


def cmd_current(args, day):
    """The open work session action-done closes: by session id, else working folder, else the newest."""
    body = _stdin()
    df.read_config()
    events = _recent_events(day)
    open_starts = []
    for i, e in enumerate(events):
        if e["kind"] == "started" and not any(x["kind"] in SESSION_ENDS and x.get("action_id") == e["action_id"]
                                              for x in events[i + 1:]):
            open_starts.append(e)
    if body.get("session_id"):
        open_starts = [e for e in open_starts if e.get("session_id") == body["session_id"]]
    elif body.get("cwd"):
        open_starts = [e for e in open_starts if e.get("cwd") == body["cwd"]] or open_starts
    if not open_starts:
        raise UsageError("no open work session found: start one with action-start, or name the action")
    e = open_starts[-1]
    aid = e["action_id"]
    started = datetime.fromisoformat(e["ts"])
    now = _now()
    prompts = df.read_activity(started.date()) + (df.read_activity(now.date()) if now.date() != started.date() else [])
    idx = events.index(e)
    mine = [x for x in events[:idx] if x.get("action_id") == aid]
    line = _plan_line(day, aid)
    return {"action_id": aid, "name": e.get("name") or (line and _plan_name(line, aid)) or "action",
            "started": started.strftime("%Y-%m-%d %H:%M"), "session_id": e.get("session_id"),
            "wall_min": int((now - started).total_seconds() // 60), "active_min": _active_min(started, now, prompts),
            "earlier_min": sum(x.get("actual_min") or 0 for x in mine if x["kind"] == "paused"),
            "sessions": 1 + sum(x["kind"] == "started" for x in mine),
            "estimate_min": e.get("estimate_min") or _estimate(day, aid), "block_start": e.get("block_start"),
            "other_open": [x["action_id"] for x in open_starts[:-1]]}


def cmd_left(args, day):
    """What is left of today's plan, for action-done's re-plan."""
    df.read_config()
    events = df.read_events(day)[0]
    settled = {df.parse_action_id(m.group(2)) for m in map(LOG_LINE.match, df.section_lines(day, "Log"))
               if m and m.group(1) in SETTLING_OUTCOMES}
    left = []
    for line in df.section_lines(day, "Plan"):
        aid = df.tagged_action_id(line)
        if not line.startswith("- [ ]") or aid is None or aid in settled:
            continue
        est = _estimate(day, aid)
        spent = sum(e.get("actual_min") or 0 for e in events if e["kind"] == "paused" and e.get("action_id") == aid)
        left.append({"action_id": aid, "name": _plan_name(line, aid), "estimate_min": est, "spent_min": spent,
                     "remaining_min": max(0, est - spent) if est else None})
    now = _now().strftime("%H:%M")
    return {"now": now, "left": left, "left_min": sum(i["remaining_min"] or 0 for i in left),
            "unestimated": [i["action_id"] for i in left if i["remaining_min"] is None],
            "blocks": [b for b in _blocks(day) if b["end"] > now]}


COMMANDS = {
    "init": cmd_init, "propose": cmd_propose, "commit-plan": cmd_commit_plan, "capture": cmd_capture,
    "capture-options": cmd_capture_options,
    "record": cmd_record, "link": cmd_link, "note": cmd_note, "goal": cmd_goal, "event": cmd_event, "close": cmd_close,
    "rule": cmd_rule, "next": cmd_next, "week": cmd_week, "focus": cmd_focus,
    "commitment": cmd_commitment, "estimate": cmd_estimate, "activity": cmd_activity,
    "collaborators": cmd_collaborators, "update": cmd_update, "update-sent": cmd_update_sent,
    "start": cmd_start, "current": cmd_current, "left": cmd_left,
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
