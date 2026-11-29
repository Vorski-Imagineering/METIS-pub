"""The private Daybook folder: day files, the event log, learned rules and config.

The folder lives outside the repository ($DAYBOOK_DIR, default ~/Documents/Daybook)
because it holds personal material: plans, energy, diary and what the agent learns.
"""

import json
import os
import re
from datetime import date, datetime
from pathlib import Path

SECTIONS = ("Plan", "Not today", "Blocks", "Log", "Energy", "Review", "Diary", "Learnings")

EVENT_KINDS = {
    "proposed", "chosen", "dropped", "started", "finished", "skipped", "deferred",
    "waiting", "energy", "captured", "sweep_accepted", "sweep_rejected", "day_rating",
    "learning", "focus_changed",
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


ACTION_EVENT_KINDS = {"proposed", "chosen", "dropped", "started", "finished", "skipped", "deferred", "waiting"}


def _valid_event(event) -> bool:
    if not isinstance(event, dict) or event.get("kind") not in EVENT_KINDS:
        return False
    aid = event.get("action_id")
    if event["kind"] in ACTION_EVENT_KINDS and not (isinstance(aid, int) and not isinstance(aid, bool)):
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
            raise ValueError(f"a {kind} event needs an integer action_id")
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
