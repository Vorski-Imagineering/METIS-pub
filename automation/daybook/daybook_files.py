"""The private Daybook folder: day files, the event log, learned rules and config.

The folder lives outside the repository ($DAYBOOK_DIR, default ~/Documents/Daybook)
because it holds personal material: plans, energy, diary and what the agent learns.
"""

import json
import os
import re
from datetime import date, datetime
from pathlib import Path

SECTIONS = ("Goal", "Plan", "Not today", "Blocks", "Log", "Energy", "Review", "Diary", "Learnings")

EVENT_KINDS = {
    "proposed", "chosen", "dropped", "started", "finished", "skipped", "deferred",
    "waiting", "energy", "captured", "sweep_accepted", "sweep_rejected", "day_rating",
    "learning", "focus_changed", "commitment_changed", "estimate_changed", "update_sent",
    "paused", "replanned", "time_estimated",
}

DEFAULT_RULES = {
    "how-i-choose": (
        "# How I choose\n\n"
        "Default order, until the weekly review changes it:\n\n"
        "1. Commitments that are overdue or due today\n"
        "2. Other work that is overdue or due today\n"
        "3. Other commitments\n"
        "4. Promises to chase today\n"
        "5. Work on this week's focus quests\n"
        "6. Everything else\n"
    ),
    "time": ("# Time\n\nDefault estimate: 45 minutes per action, 10 minutes per chase.\n\n"
             "(The morning proposal reads the two numbers in the line above. Keep the wording.)\n"),
    "energy": "# Energy\n\nNo pattern recorded yet.\n",
    "sweeps": "# Sweeps\n\nNo rules yet.\n",
    "promises": "# Promises\n\nNo rules yet.\n",
}


def daybook_dir() -> Path:
    return Path(os.environ.get("DAYBOOK_DIR") or Path.home() / "Documents" / "Daybook")


def _day_file(day: date) -> Path:
    return daybook_dir() / "days" / f"{day.isoformat()}.md"


def _log_file(day: date) -> Path:
    return daybook_dir() / "log" / f"{day.isoformat()}.jsonl"


def ensure_day(day: date) -> Path:
    path = _day_file(day)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        title = f"# {day.strftime('%A')} {day.day} {day.strftime('%B %Y')}\n"
        body = "".join(f"\n## {name}\n" for name in SECTIONS)
        path.write_text(title + body, encoding="utf-8")
    return path


def append_section(day: date, section: str, lines: list) -> None:
    if section not in SECTIONS:
        raise ValueError(f"unknown section {section!r}; use one of {', '.join(SECTIONS)}")
    path = ensure_day(day)
    rows = path.read_text(encoding="utf-8").split("\n")
    heading = f"## {section}"
    new = [str(line) for line in lines]
    if heading not in rows:
        while rows and rows[-1] == "":
            rows.pop()
        rows += ["", heading] + new + [""]
    else:
        start = rows.index(heading) + 1
        end = next((i for i in range(start, len(rows)) if rows[i].startswith("## ")), len(rows))
        insert_at = end
        while insert_at > start and rows[insert_at - 1] == "":
            insert_at -= 1
        rows[insert_at:insert_at] = new
    path.write_text("\n".join(rows), encoding="utf-8")


def section_lines(day: date, section: str) -> list:
    """The lines currently under a section heading (empty when missing)."""
    rows = ensure_day(day).read_text(encoding="utf-8").split("\n")
    heading = f"## {section}"
    if heading not in rows:
        return []
    start = rows.index(heading) + 1
    end = next((i for i in range(start, len(rows)) if rows[i].startswith("## ")), len(rows))
    return [r for r in rows[start:end] if r.strip()]


def read_sections(day: date):
    """Every section's non-blank lines, without creating the file; None when the day has no file."""
    path = _day_file(day)
    if not path.exists():
        return None
    out, current = {}, None
    for row in path.read_text(encoding="utf-8").split("\n"):
        if row.startswith("## "):
            current = row[3:].strip()
            out.setdefault(current, [])
        elif current is not None and row.strip():
            out[current].append(row)
    return out


def replace_section(day: date, section: str, lines: list) -> None:
    """Replace everything under a section heading with `lines`."""
    if section not in SECTIONS:
        raise ValueError(f"unknown section {section!r}; use one of {', '.join(SECTIONS)}")
    path = ensure_day(day)
    rows = path.read_text(encoding="utf-8").split("\n")
    heading = f"## {section}"
    if heading not in rows:
        append_section(day, section, lines)
        return
    start = rows.index(heading) + 1
    end = next((i for i in range(start, len(rows)) if rows[i].startswith("## ")), len(rows))
    rows[start:end] = [str(line) for line in lines] + [""]
    path.write_text("\n".join(rows), encoding="utf-8")


ACTION_EVENT_KINDS = {"proposed", "chosen", "dropped", "started", "finished", "skipped", "deferred", "waiting",
                      "paused"}
ACTION_ID_PATTERN = r"(?:\d+|outreach:[1-9]\d*)"
ACTION_ID_TAG = re.compile(rf"\(#({ACTION_ID_PATTERN})\)")


def parse_action_id(value):
    if type(value) is int:
        return value
    if isinstance(value, str) and re.fullmatch(ACTION_ID_PATTERN, value):
        return int(value) if value.isdecimal() else value
    return None


def is_action_id(value) -> bool:
    return value is not None and parse_action_id(value) == value


def tagged_action_id(line: str):
    # A name may contain a tag of its own, before the item's actual tag.
    tags = ACTION_ID_TAG.findall(line)
    return parse_action_id(tags[-1]) if tags else None


def _valid_event(event) -> bool:
    if not isinstance(event, dict) or event.get("kind") not in EVENT_KINDS:
        return False
    aid = event.get("action_id")
    if event["kind"] in ACTION_EVENT_KINDS and not is_action_id(aid):
        return False
    if event["kind"] in ("energy", "day_rating"):
        level = event.get("level")
        if not isinstance(level, (int, float)) or isinstance(level, bool):
            return False
    return True


def log_event(day: date, kind: str, **data) -> dict:
    if kind not in EVENT_KINDS:
        raise ValueError(f"unknown event kind {kind!r}")
    event = {"ts": datetime.now().astimezone().isoformat(timespec="seconds"), "kind": kind, **data}
    # Refuse what read_events would later drop, so a bad event fails now instead of vanishing.
    if not _valid_event(event):
        if kind in ACTION_EVENT_KINDS:
            raise ValueError(f"a {kind} event needs an integer action_id or outreach:<id>")
        raise ValueError(f"a {kind} event needs a numeric level")
    path = _log_file(day)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event


def read_events(day: date) -> tuple:
    path = _log_file(day)
    if not path.exists():
        return [], 0
    events, bad = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if _valid_event(event):
            events.append(event)
        else:
            bad += 1
    return events, bad


def ensure_rules() -> None:
    folder = daybook_dir() / "learned"
    folder.mkdir(parents=True, exist_ok=True)
    for stem, text in DEFAULT_RULES.items():
        path = folder / f"{stem}.md"
        if not path.exists():
            path.write_text(text, encoding="utf-8")


def write_rule(stem: str, text: str) -> tuple:
    """Replace one learned rule file; return (path, the text it replaced)."""
    if stem not in DEFAULT_RULES:
        raise ValueError(f"unknown rule {stem!r}; use one of {', '.join(DEFAULT_RULES)}")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("a rule needs its full text")
    path = daybook_dir() / "learned" / f"{stem}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    previous = path.read_text(encoding="utf-8") if path.exists() else None
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
    return path, previous


DEFAULT_ESTIMATES = {"action": 45, "chase": 10}


def estimates(rules: dict) -> dict:
    """The per-action and per-chase minutes from learned/time.md, with the defaults for what it lacks."""
    text = rules.get("time") or ""
    out, defaulted = {}, []
    for kind, minutes in DEFAULT_ESTIMATES.items():
        m = re.search(rf"(\d+)\s*min(?:ute)?s?\s+(?:per|for each|a|an)\s+{kind}", text, re.IGNORECASE)
        out[f"{kind}_min"] = int(m.group(1)) if m and int(m.group(1)) > 0 else minutes
        if not (m and int(m.group(1)) > 0):
            defaulted.append(kind)
    out["defaulted"] = defaulted
    return out


def read_rules() -> dict:
    folder = daybook_dir() / "learned"
    if not folder.exists():
        return {}
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.md"))}


def read_config() -> dict:
    path = daybook_dir() / "config.json"
    if not path.exists():
        raise FileNotFoundError(f"No Daybook config at {path}. Run daybook-setup first.")
    return json.loads(path.read_text(encoding="utf-8"))


def write_config(cfg: dict) -> None:
    path = daybook_dir() / "config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


# Focus and commitments are the user's own view of the work, not facts about it, so they
# live here and not on the shared METIS classes. Each line carries a `(#id)` tag: the METIS
# quest or action it is about. The files are meant to be read and edited by hand.

ID_TAG = re.compile(r"\(#(\d+)\)")

COMMITMENTS_HEADER = (
    "# Commitments\n\n"
    "Promises you made, one METIS action per line. Daybook puts these first and drafts an\n"
    "update when one slips. Edit freely, but keep each line's (#id) tag.\n"
)


def _line_id(line: str):
    tags = ID_TAG.findall(line)
    return int(tags[-1]) if tags else None


def _file_section(path: Path, section: str) -> list:
    if not path.exists():
        return []
    out, inside = [], False
    for row in path.read_text(encoding="utf-8").split("\n"):
        if row.startswith("## "):
            inside = row[3:].strip() == section
        elif inside and row.strip():
            out.append(row)
    return out


def _write_file_section(path: Path, header: str, section: str, lines: list) -> None:
    """Replace one section of a Markdown file, creating the file with `header` if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = path.read_text(encoding="utf-8").split("\n") if path.exists() else header.rstrip("\n").split("\n")
    heading = f"## {section}"
    new = [str(line) for line in lines]
    if heading in rows:
        start = rows.index(heading) + 1
        end = next((i for i in range(start, len(rows)) if rows[i].startswith("## ")), len(rows))
        rows[start:end] = new + [""]
    else:
        while rows and rows[-1] == "":
            rows.pop()
        rows += ["", heading] + new + [""]
    path.write_text("\n".join(rows).rstrip("\n") + "\n", encoding="utf-8")


def _tagged(lines: list) -> list:
    """(id, name) for each line that has a `(#id)` tag; the name is the text before the tag."""
    out = []
    for line in lines:
        qid = _line_id(line)
        if qid is not None:
            name = line.lstrip("-* ").rpartition(f"(#{qid})")[0].strip()
            out.append((qid, name))
    return out


def week_label(day: date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


def _week_file(label: str) -> Path:
    return daybook_dir() / "weeks" / f"{label}.md"


def read_focus(day: date) -> dict:
    """The focus quests for the week of `day`: that week's file, or the latest earlier one
    (focus carries on until a weekly review changes it)."""
    label = week_label(day)
    source = label if _week_file(label).exists() else None
    if source is None:
        folder = daybook_dir() / "weeks"
        earlier = sorted(p.stem for p in folder.glob("*-W*.md") if p.stem < label) if folder.exists() else []
        source = earlier[-1] if earlier else None
    quests = _tagged(_file_section(_week_file(source), "Focus")) if source else []
    return {"week": label, "from_week": source, "carried": source not in (None, label),
            "quests": [{"quest_id": q, "name": n} for q, n in quests]}


def write_focus(day: date, add: list, clear: list) -> dict:
    """Set the focus of the week of `day`: start from what is in force, add and clear quests.

    `add` is a list of (quest_id, name). Returns the new focus and what changed."""
    current = read_focus(day)
    quests = {q["quest_id"]: q["name"] for q in current["quests"]}
    added = [qid for qid, _ in add if qid not in quests]
    cleared = [qid for qid in clear if qid in quests]
    for qid in clear:
        quests.pop(qid, None)
    for qid, name in add:
        quests[qid] = name or quests.get(qid) or "quest"
    label = current["week"]
    monday = date.fromisocalendar(*day.isocalendar()[:2], 1)
    header = f"# Week {label} (from Monday {monday.day} {monday.strftime('%B %Y')})\n"
    _write_file_section(_week_file(label), header, "Focus", [f"- {n} (#{q})" for q, n in quests.items()])
    return {"week": label, "quests": [{"quest_id": q, "name": n} for q, n in quests.items()],
            "added": added, "cleared": cleared}


def _commitments_file() -> Path:
    return daybook_dir() / "commitments.md"


def read_commitments() -> dict:
    """Open commitments by action id: {id: {"name", "line"}}."""
    lines = _file_section(_commitments_file(), "Open")
    return {aid: {"name": name, "line": line} for (aid, name), line in
            zip(_tagged(lines), [ln for ln in lines if _line_id(ln) is not None])}


def set_commitments(day: date, add: list, clear: list) -> dict:
    """Add commitments as dicts {action_id, name, to} and clear action ids. Returns what changed."""
    current = read_commitments()
    lines = {aid: c["line"] for aid, c in current.items()}
    added = []
    for c in add:
        aid = c["action_id"]
        if aid in lines:
            continue
        to = f": to {c['to']}" if c.get("to") else ""
        lines[aid] = f"- {c.get('name') or 'action'} (#{aid}){to}, since {day.isoformat()}"
        added.append(aid)
    cleared = [aid for aid in clear if lines.pop(aid, None) is not None]
    _write_file_section(_commitments_file(), COMMITMENTS_HEADER, "Open", list(lines.values()))
    return {"added": added, "cleared": cleared, "open": sorted(lines)}


ESTIMATES_HEADER = (
    "# Estimates\n\n"
    "How long you expect an action to take, one METIS action per line. The day plan uses these\n"
    "instead of the default in learned/time.md. Edit freely, but keep each line's (#id) tag and\n"
    "its minutes (\"120 min\").\n"
)
MINUTES = re.compile(r"(\d+)\s*min", re.IGNORECASE)


def _estimates_file() -> Path:
    return daybook_dir() / "estimates.md"


def read_estimates() -> dict:
    """Per-action estimates by action id: {id: {"name", "minutes"}}. Lines without minutes are skipped."""
    out = {}
    for line in _file_section(_estimates_file(), "Actions"):
        aid = tagged_action_id(line)
        tail = line.rpartition(f"(#{aid})")[2] if aid is not None else ""
        m = MINUTES.search(tail)
        if aid is not None and m and int(m.group(1)) > 0:
            name = line.lstrip("-* ").rpartition(f"(#{aid})")[0].strip()
            out[aid] = {"name": name, "minutes": int(m.group(1))}
    return out


def set_estimates(add: list, clear: list) -> dict:
    """Set estimates as dicts {action_id, minutes, name} and clear action ids. Returns what changed."""
    current = read_estimates()
    rows = {aid: (e["name"], e["minutes"]) for aid, e in current.items()}
    changed = []
    for e in add:
        aid, minutes = e["action_id"], e["minutes"]
        name = e.get("name") or (rows.get(aid) or ("action",))[0]
        if rows.get(aid) != (name, minutes):
            changed.append(aid)
        rows[aid] = (name, minutes)
    cleared = [aid for aid in clear if rows.pop(aid, None) is not None]
    _write_file_section(_estimates_file(), ESTIMATES_HEADER, "Actions",
                        [f"- {n} (#{aid}): {m} min" for aid, (n, m) in rows.items()])
    return {"set": changed, "cleared": cleared, "estimates": {aid: m for aid, (_, m) in rows.items()}}


# Talking to an agent counts as working. activity_hook.py writes one line per prompt.
ACTIVITY_GAP_MIN = 30   # a silence longer than this ends a working span
ACTIVITY_TAIL_MIN = 5   # a span lasts this long after its last prompt


def read_activity(day: date) -> list:
    """The day's prompt times, sorted, as aware datetimes. Bad lines are skipped."""
    path = daybook_dir() / "activity" / f"{day.isoformat()}.jsonl"
    out = []
    if path.exists():
        for row in path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(datetime.fromisoformat(json.loads(row)["ts"]))
            except (ValueError, KeyError, TypeError):
                continue
    return sorted(out)


def activity_spans(times: list) -> dict:
    """Working spans from prompt times: a gap over ACTIVITY_GAP_MIN starts a new span."""
    from datetime import timedelta
    spans = []
    for t in times:
        if spans and (t - spans[-1][1]).total_seconds() <= ACTIVITY_GAP_MIN * 60:
            spans[-1][1] = t
        else:
            spans.append([t, t])
    tail = timedelta(minutes=ACTIVITY_TAIL_MIN)
    out = [{"start": a.strftime("%H:%M"), "end": (b + tail).strftime("%H:%M"),
            "minutes": int((b + tail - a).total_seconds() // 60)} for a, b in spans]
    return {"prompts": len(times), "first": out[0]["start"] if out else None,
            "last": times[-1].strftime("%H:%M") if times else None,
            "spans": out, "working_min": sum(s["minutes"] for s in out)}


UPDATES_HEADER = (
    "# Updates\n\n"
    "When each collaborator last got an update from you, one person per line. The next\n"
    "update covers what moved since that date. Edit freely, but keep each line's (#id) tag.\n"
)
UPDATE_DATE = re.compile(r":\s*(\d{4}-\d{2}-\d{2})")


def _updates_file() -> Path:
    return daybook_dir() / "updates.md"


def read_updates() -> dict:
    """Last update sent, by person id: {id: {"name", "date"}} (date is a `date`, or None)."""
    out = {}
    for line in _file_section(_updates_file(), "Sent"):
        pid = _line_id(line)
        if pid is None:
            continue
        name = line.lstrip("-* ").rpartition(f"(#{pid})")[0].strip()
        found = UPDATE_DATE.search(line.rpartition(f"(#{pid})")[2])
        out[pid] = {"name": name, "date": date.fromisoformat(found.group(1)) if found else None}
    return out


def set_update(person_id: int, name: str, day: date) -> dict:
    """Record that `person_id` got an update on `day`. Returns the previous date, if any."""
    current = read_updates()
    previous = (current.get(person_id) or {}).get("date")
    current[person_id] = {"name": name or (current.get(person_id) or {}).get("name") or "person", "date": day}
    lines = [f"- {u['name']} (#{pid}): {u['date'].isoformat() if u['date'] else ''}"
             for pid, u in sorted(current.items(), key=lambda kv: kv[1]["name"].lower())]
    _write_file_section(_updates_file(), UPDATES_HEADER, "Sent", lines)
    return {"person_id": person_id, "date": day.isoformat(),
            "previous": previous.isoformat() if previous else None}
