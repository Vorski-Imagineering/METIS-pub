#!/usr/bin/env python3
"""Render a Daybook day file as one self-contained HTML page.

    python3 automation/daybook/dayplan_html.py [--date YYYY-MM-DD] [--out PATH] [--preview PLAN.json]

Reads `$DAYBOOK_DIR/days/<date>.md` (default `~/Documents/Daybook`, default date today)
and writes HTML (default: stdout). The page shows the blocks in time order with each
action's tick state, whatever is in Plan but has no block, the Not today list and the
done/log lines. Nothing is sent anywhere; the file holds the whole day.

`--preview` draws a plan that is not saved yet. PLAN.json is the `commit-plan` payload, plus an
optional "goal". It is applied to a temporary copy of the day; the Daybook folder is not written.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

APP = "https://app.the-gathering.earth"
ID = re.compile(r"\(#(\d+)\)")
# One accent per weekday: greens from spring yellow-green (Mon) to blue-green (Fri), purples for the weekend.
DAY_COLORS = ["#5f8f10", "#3f9226", "#1f8244", "#0f6b57", "#0a4f4f", "#8453d6", "#4a1f85"]


def daybook_root() -> Path:
    return Path(os.environ.get("DAYBOOK_DIR") or Path.home() / "Documents" / "Daybook")


def day_file(day: str) -> Path:
    return daybook_root() / "days" / f"{day}.md"


def preview_copy(day: str, plan_path: Path, target: Path) -> None:
    """Copy what the day's plan depends on into `target`, then save the proposed plan there.

    The real `commit-plan` does the saving, so a preview has the same validation, names and
    line format as the saved page. Raises ValueError with its message if the payload is bad.
    """
    root = daybook_root()
    files = [f for f in root.glob("*") if f.is_file()] + [f for d in ("learned", "weeks") for f in root.glob(f"{d}/*")]
    files += [day_file(day), root / "days" / f"{day}.proposal.json", root / "log" / f"{day}.jsonl"]
    for source in files:
        if source.is_file():
            dest = target / source.relative_to(root)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest)
    payload = json.loads(plan_path.read_text(encoding="utf-8"))
    goal = payload.pop("goal", None)
    env = dict(os.environ, DAYBOOK_DIR=str(target))
    cli = str(Path(__file__).resolve().parent / "daybook.py")
    steps = [("commit-plan", payload)] + ([("goal", {"goal": goal})] if goal is not None else [])
    for command, body in steps:
        run = subprocess.run([sys.executable, cli, command, "--date", day], input=json.dumps(body),
                             capture_output=True, text=True, encoding="utf-8", env=env)
        if run.returncode:
            raise ValueError(f"{command} rejected the preview: {run.stdout.strip() or run.stderr.strip()}")
        missing = json.loads(run.stdout).get("overdue_missing")
        if missing:
            print(f"Overdue actions not on the page: {', '.join(map(str, missing))}", file=sys.stderr)


def sections(text: str) -> dict:
    out, name = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip()
            out[name] = []
        elif name is not None and line.strip():
            out[name].append(line)
    return out


def clean(name: str) -> str:
    name = re.sub(r"https?://\S+", "", name)
    return ID.sub("", name).strip(" :-")


def parse_items(lines):
    """Plan or Not today lines -> {id: {name, done, note}}, in file order."""
    items = {}
    for line in lines:
        m = ID.search(line)
        if not m:
            continue
        body = re.sub(r"^- (\[[ xX]\] )?", "", line)
        head, _, note = body.partition("): ") if "): " in body else (body, "", "")
        items[int(m.group(1))] = {
            "name": clean(head),
            "done": line.startswith("- [x]") or line.startswith("- [X]"),
            "note": note.strip(),
        }
    return items


def parse_blocks(lines):
    blocks = []
    for line in lines:
        m = re.match(r"- (\d\d:\d\d)\S(\d\d:\d\d): (.*)", line)
        if m:
            blocks.append({"start": m.group(1), "end": m.group(2),
                           "ids": [int(i) for i in ID.findall(m.group(3))]})
    return sorted(blocks, key=lambda b: b["start"])


def load_times(day: str) -> dict:
    """{action_id: {"est": minutes or None, "took": minutes or None}} from the day's event log.

    `took` is the `actual_min` (or `wall_min`) given when the action was recorded done, else
    the time between its `started` and `finished` events. An action without either has no
    `took`: the page never guesses it from when the action was created.
    """
    path = day_file(day).parent.parent / "log" / f"{day}.jsonl"
    times = {}
    if not path.exists():
        return times
    started = {}
    for line in path.read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        i, kind = e.get("action_id"), e.get("kind")
        if not isinstance(i, int):
            continue
        t = times.setdefault(i, {"est": None, "took": None, "at": None})
        if kind == "estimate_changed" and e.get("minutes") is not None:
            t["est"] = e["minutes"]
        elif kind == "time_estimated":
            # A reconstructed figure (not measured). A measured `finished` time always wins.
            if not t.get("exact"):
                t["took"], t["approx"] = e.get("minutes"), True
        elif kind == "started":
            started[i] = e["ts"]
            if e.get("estimate_min") is not None:
                t["est"] = e["estimate_min"]
        elif kind == "finished":
            t["at"] = e["ts"]
            m = e.get("actual_min") or e.get("wall_min")
            if m is None and i in started:
                from datetime import datetime
                m = round((datetime.fromisoformat(e["ts"]) - datetime.fromisoformat(started[i])).total_seconds() / 60)
            if m is not None:
                t["took"], t["approx"], t["exact"] = m, False, True
    return times


def minutes(m) -> str:
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60:02d}" if m % 60 else f"{m // 60} h"


def load_dues(day: str) -> dict:
    """{action_id: ISO date or None} as `propose` last read them for this day."""
    path = day_file(day).parent / f"{day}.proposal.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {i["action_id"]: i.get("due") for key in ("overdue", "today", "not_today") for i in data.get(key, [])}


def due_text(due, day: str) -> str:
    """The action's current date, as the page writes it under the name."""
    if not due:
        return "no date"
    when, today = date.fromisoformat(due[:10]), date.fromisoformat(day)
    late = (today - when).days
    if late == 0:
        return "due today"
    text = f"due {when.day} {when.strftime('%b')}"
    return f"{text} · {late} day{'s' if late > 1 else ''} late" if late > 0 else text


def due_class(due, day: str) -> str:
    """Colour steps with lateness: 1-2 days, 3-6, a week or more. Future and undated stay quiet."""
    if not due:
        return "due"
    late = (date.fromisoformat(day) - date.fromisoformat(due[:10])).days
    if late < 0:
        return "due"
    if late == 0:
        return "due now"
    return f"due late{1 if late < 3 else 2 if late < 7 else 3}"


def due_small(i, dues: dict, day: str) -> str:
    return f'<small class="{due_class(dues[i], day)}">{due_text(dues[i], day)}</small>' if i in dues else ""


def lookup_where(ids, dues=None) -> dict:
    """{action_id: ["Holon", "Quest", "Mission"]} read from METIS (names, top first).

    Follows each action's parent chain, up through its mission and quest to the holon. Each parent is
    read once. Needs credentials; on any failure the page is drawn without locations (a line on
    stderr says so) rather than not at all. Pass `dues` to also collect each action's current
    date into it.
    """
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
        import metis_api
        out, cache = {}, {}
        with metis_api.session(metis_api.read_credentials()) as (token, _person):
            def holon(hid):
                if hid not in cache:
                    cache[hid] = metis_api.call(f"/holons/{hid}", token)
                return cache[hid]
            for i in ids:
                if dues is not None:
                    dues[i] = (holon(i).get("lifecycle") or {}).get("follow_up_after")
                names, parent = [], holon(i).get("parent_id")
                for _ in range(5):
                    if not parent:
                        break
                    p = holon(parent)
                    names.insert(0, p.get("name") or "?")
                    if p.get("type") not in ("mission", "quest"):
                        break
                    parent = p.get("parent_id")
                out[i] = names
        return out
    except Exception as e:  # network, credentials, schema: the page still renders
        print(f"Locations not shown: {e}", file=sys.stderr)
        return {}


def where_text(names) -> str:
    return " › ".join(names)


def item_li(i, it, times=None, where=None, due=""):
    cls = " done" if it["done"] else ""
    box = "✓" if it["done"] else ""
    t = (times or {}).get(i) or {}
    bits = []
    if t.get("est") is not None:
        bits.append(f'est {minutes(t["est"])}')
    if it["done"] and t.get("took") is not None:
        over = t["est"] is not None and t["took"] > t["est"]
        bits.append(f'<b class="{"over" if over else "took"}">took {minutes(t["took"])}</b>')
    elif it["done"]:
        bits.append('<b class="unknown">took ? min</b>')
    dur = f'<span class="dur">{" · ".join(bits)}</span>' if bits else ""
    wh = f'<small class="wh">{html.escape(where_text(where))}</small>' if where else ""
    ctl = (f'<span class="box" aria-hidden="true">{box}</span>' if it["done"] else
           f'<button type="button" class="box tick" role="checkbox" aria-checked="false" '
           f'aria-label="Mark done on this page">{box}</button>')
    return (f'<li class="item{cls}" data-id="{i}">{ctl}'
            f'<span class="main">{wh}<a href="{APP}/me/?open=action:{i}" target="_blank" rel="noopener">'
            f'{html.escape(it["name"])}</a>{"" if it["done"] else due}</span>{dur}<span class="id">#{i}</span></li>')


def render(day: str, text: str, where=None, preview=False, dues=None) -> str:
    where = where or {}
    dues = {**load_dues(day), **(dues or {})}  # a live read from METIS wins over the proposal's
    sec = sections(text)
    plan = parse_items(sec.get("Plan", []))
    later = parse_items(sec.get("Not today", []))
    blocks = parse_blocks(sec.get("Blocks", []))
    times = load_times(day)
    goal_lines = [re.sub(r"^- ", "", l).strip() for l in sec.get("Goal", [])]
    goal = (f'<aside class="goal"><span class="gl">Goal for today</span>'
            f'<p>{html.escape(goal_lines[0])}</p></aside>') if goal_lines else ""
    log = [clean(re.sub(r"^- ", "", l)) for l in sec.get("Log", []) if l.startswith("- ")]
    placed = {i for b in blocks for i in b["ids"]}
    unplaced = [i for i in plan if i not in placed]
    done_n = sum(1 for it in plan.values() if it["done"])
    _d = date.fromisoformat(day)
    title = f"{_d:%A} {_d.day} {_d:%B}"

    parts = []
    for b in blocks:
        todo = [i for i in b["ids"] if i in plan and not plan[i]["done"]]
        if not todo:
            continue
        its = "".join(item_li(i, plan[i], times, where.get(i), due_small(i, dues, day)) for i in todo)
        parts.append(
            f'<section class="block" data-start="{b["start"]}" data-end="{b["end"]}">'
            f'<div class="when"><span class="t">{b["start"]}</span><span class="t end">{b["end"]}</span></div>'
            f'<div class="what">'
            f'<ul>{its}</ul></div></section>')
    loose = [i for i in unplaced if not plan[i]["done"]]
    if loose:
        groups = {}
        for i in loose:  # one group per Holon › Quest › Mission, in the order the plan first names them
            groups.setdefault(where_text(where.get(i) or []), []).append(i)
        its = "".join(
            (f'<h3 class="grp">{html.escape(g)}</h3>' if g else (f'<h3 class="grp">No mission known</h3>' if where else ""))
            + f'<ul>{"".join(item_li(i, plan[i], times, where.get(i), due_small(i, dues, day)) for i in ids)}</ul>'
            for g, ids in groups.items())
        parts.append(f'<section class="block loose"><div class="when"><span class="t">No slot</span></div>'
                     f'<div class="what">{its}</div></section>')
    if not parts:
        parts.append('<p class="empty">Nothing left to do on today\'s plan.</p>')

    done_ids = sorted((i for i, it in plan.items() if it["done"]),
                      key=lambda i: (times.get(i, {}).get("at") or "~"))
    known = [(i, times[i]["took"]) for i in done_ids if times.get(i, {}).get("took")]
    total = sum(m for _, m in known)
    top = max((m for _, m in known), default=1)
    donesec = ""
    if done_ids:
        strip = "".join(
            f'<i style="flex:{m}" class="seg s{n % 4}" title="{html.escape(plan[i]["name"])}: {minutes(m)}"></i>'
            for n, (i, m) in enumerate(known))
        rows = []
        for i in done_ids:
            t = times.get(i, {})
            took = t.get("took")
            name = html.escape(plan[i]["name"])
            if took:
                over = t.get("est") is not None and took > t["est"]
                est = f'<span class="est">est {minutes(t["est"])}</span>' if t.get("est") is not None else ""
                bar = (f'<span class="track"><span class="fill{" over" if over else ""}" '
                       f'style="width:{max(2, round(100 * took / top))}%"></span></span>')
                rows.append(f'<li class="drow"><a href="{APP}/me/?open=action:{i}" target="_blank" rel="noopener">{name}</a>'
                            f'<span class="mins">{"~" if t.get("approx") else ""}{minutes(took)}</span>{bar}{est}</li>')
            else:
                rows.append(f'<li class="drow nodata"><a href="{APP}/me/?open=action:{i}" target="_blank" rel="noopener">{name}</a>'
                            f'<span class="mins">time not recorded</span></li>')
        donesec = (f'<h2>Done today</h2><p class="sum">{minutes(total) if total else "0 min"} across '
                   f'{len(known)} of {len(done_ids)} done items{" (~ = estimated, not measured)" if any(times[i].get("approx") for i, _ in known) else ""}</p>'
                   + (f'<div class="strip" aria-hidden="true">{strip}</div>' if known else "")
                   + f'<ul class="dlist">{"".join(rows)}</ul>')
    tomorrow = ""
    if later:
        rows = "".join(
            f'<li class="item"><span class="box" aria-hidden="true"></span>'
            f'<a href="{APP}/me/?open=action:{i}" target="_blank" rel="noopener">{html.escape(it["name"])}</a>'
            f'<span class="id">#{i}</span>'
            + (f'<span class="why">{due_small(i, dues, day)}</span>' if i in dues else "")
            + (f'<span class="why">{html.escape(it["note"])}</span>' if it["note"] else "") + "</li>"
            for i, it in later.items())
        tomorrow = f'<h2>Moved off today</h2><ul class="plain">{rows}</ul>'
    logh = ""
    if log:
        logh = ('<h2>Log</h2><ul class="log">' +
                "".join(f"<li>{html.escape(l)}</li>" for l in log) + "</ul>")

    day_color = DAY_COLORS[date.fromisoformat(day).weekday()]
    state = "Preview, not saved · " if preview else ""
    return TEMPLATE.format(state=state, title=html.escape(title), day=day, day_color=day_color, done=done_n, total=len(plan),
                           goal=goal, blocks="".join(parts), donesec=donesec, tomorrow=tomorrow, log=logh)


TEMPLATE = """<title>Day plan</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
/* Layout: a time rail on the left, one card per block. The block that is on now gets the accent. */
:root {{
  --bg: color-mix(in srgb, var(--day) 24%, #ffffff); --surface: #ffffff; --fg: #1d2326; --muted: #4a555a; --line: #dcdfdb;
  --day: {day_color}; --accent: var(--day); --accent-soft: color-mix(in srgb, var(--day) 16%, var(--surface)); --done: #8b9590; --shade: #1d2326;
  --font-ui: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-num: "JetBrains Mono", ui-monospace, "SF Mono", Menlo, monospace;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: color-mix(in srgb, var(--day) 32%, #0e1112); --surface: #1c2225; --fg: #e8ecea; --muted: #9aa5a1; --line: #2c3437;
  --accent: color-mix(in srgb, var(--day) 55%, white); --accent-soft: color-mix(in srgb, var(--day) 30%, var(--surface)); --done: #6c7773; --shade: #000000; color-scheme: dark; }} }}
:root[data-theme="dark"] {{
  --bg: color-mix(in srgb, var(--day) 32%, #0e1112); --surface: #1c2225; --fg: #e8ecea; --muted: #9aa5a1; --line: #2c3437;
  --accent: color-mix(in srgb, var(--day) 55%, white); --accent-soft: color-mix(in srgb, var(--day) 30%, var(--surface)); --done: #6c7773; --shade: #000000; color-scheme: dark; }}
body {{ background: var(--bg); color: var(--fg); font-family: var(--font-ui); font-size: 15px; line-height: 1.45;
  padding-block: 28px 48px; padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px)); }}
main {{ max-width: 780px; margin: 0 auto; }}
header {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 16px; margin-bottom: 20px; }}
h1 {{ font-size: 26px; margin: 0; letter-spacing: -0.01em; text-wrap: balance; }}
.sub {{ color: var(--muted); font-variant-numeric: tabular-nums; }}
.bar {{ flex-basis: 100%; height: 6px; background: var(--line); border-radius: 3px; overflow: hidden; }}
.bar i {{ display: block; height: 100%; background: var(--accent); width: calc(100% * {done} / max({total}, 1)); }}
.goal {{ background: var(--day); color: #fff; border-radius: 8px; padding: 14px 18px; margin: 0 0 4px; }}
.goal .gl {{ font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; color: #fff; opacity: .85; font-weight: 600; }}
.goal p {{ margin: 4px 0 0; font-size: 20px; font-weight: 600; line-height: 1.35; text-wrap: balance; }}
h2 {{ font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); margin: 32px 0 10px; }}
.block {{ display: grid; grid-template-columns: 64px minmax(0, 1fr); gap: 12px; margin-bottom: 10px; }}
.when {{ display: flex; flex-direction: column; font-family: var(--font-num); font-size: 13px; color: var(--muted); padding-top: 12px; }}
.t.end {{ opacity: .6; }}
.what {{ background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 10px 14px; min-width: 0; }}
.what {{ background: color-mix(in srgb, var(--surface), var(--shade) calc(var(--k, 0) * 7%)); }}
.block.now .what {{ background: var(--accent-soft); border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent); }}
.block.now .when {{ color: var(--accent); font-weight: 600; }}
.block.past .what {{ opacity: .75; }}
.meta {{ display: flex; justify-content: flex-end; font-size: 12px; color: var(--muted); min-height: 16px; }}
ul {{ list-style: none; margin: 4px 0 0; padding: 0; }}
.item {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px; padding: 5px 0; }}
.item + .item {{ border-top: 1px solid var(--line); }}
.box {{ flex: none; width: 16px; height: 16px; border: 1.5px solid var(--muted); border-radius: 4px; font-size: 12px; line-height: 13px;
  text-align: center; align-self: center; color: #fff; }}
.item.done .box {{ background: var(--accent); border-color: var(--accent); }}
button.box {{ padding: 0; background: none; font: inherit; font-size: 12px; cursor: pointer; }}
button.box:hover {{ border-color: var(--accent); }}
.item.local a {{ color: var(--done); text-decoration: line-through; }}
.item .main {{ flex: 1 1 14em; min-width: 0; display: flex; flex-direction: column; gap: 1px; }}
.item a {{ color: inherit; text-decoration: none; min-width: 0; }}
.due {{ font-size: 11px; color: var(--muted); font-variant-numeric: tabular-nums; align-self: flex-start; }}
.due.now {{ color: var(--fg); font-weight: 600; }}
/* Only the date line is coloured, on its own chip so it stays readable on shaded blocks. */
.due.late1, .due.late2, .due.late3 {{ --late: #805b00; color: var(--late); font-weight: 600; padding: 0 6px; border-radius: 4px;
  background: color-mix(in srgb, var(--late) 9%, var(--surface)); }}
.due.late2 {{ --late: #a63f0e; }}
.due.late3 {{ --late: #ffffff; color: #fff; background: #a8123a; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) .due.late1 {{ --late: #e6bd5c; }}
  :root:not([data-theme="light"]) .due.late2 {{ --late: #f59a68; }} }}
:root[data-theme="dark"] .due.late1 {{ --late: #e6bd5c; }}
:root[data-theme="dark"] .due.late2 {{ --late: #f59a68; }}
.wh {{ font-size: 11px; color: var(--muted); letter-spacing: 0.01em; }}
.grp {{ font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--accent); margin: 12px 0 2px; }}
.grp:first-child {{ margin-top: 0; }}
.item a:hover {{ text-decoration: underline; }}
.item.done a {{ color: var(--done); text-decoration: line-through; }}
.id {{ font-family: var(--font-num); font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }}
.dur {{ font-family: var(--font-num); font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }}
.dur b {{ font-weight: 600; color: var(--accent); }}
.dur b.unknown {{ color: var(--muted); font-weight: 400; font-style: italic; }}
.dur b.over {{ color: #b4531f; }}
:root[data-theme="dark"] .dur b.over {{ color: #e8a06b; }}
.why {{ flex-basis: 100%; padding-left: 26px; font-size: 13px; color: var(--muted); }}
.plain {{ background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 6px 14px; }}
.log {{ color: var(--muted); font-size: 13px; padding-left: 18px; list-style: disc; }}
.log li {{ padding: 2px 0; }}
@media (max-width: 480px) {{ .block {{ grid-template-columns: 1fr; gap: 4px; }} .when {{ flex-direction: row; gap: 6px; padding-top: 0; }}
  .t.end::before {{ content: "–"; }} }}
.empty {{ color: var(--muted); }}
.sum {{ margin: 0 0 8px; color: var(--muted); font-variant-numeric: tabular-nums; }}
.strip {{ display: flex; height: 14px; border-radius: 4px; overflow: hidden; gap: 2px; margin-bottom: 12px; }}
.seg {{ display: block; background: var(--accent); min-width: 3px; }}
.seg.s1 {{ opacity: .72; }} .seg.s2 {{ opacity: .5; }} .seg.s3 {{ opacity: .32; }}
.dlist {{ background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 6px 14px; }}
.drow {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 12px; align-items: baseline; padding: 7px 0; }}
.drow + .drow {{ border-top: 1px solid var(--line); }}
.drow a {{ color: inherit; text-decoration: none; min-width: 0; }}
.drow a:hover {{ text-decoration: underline; }}
.mins {{ font-family: var(--font-num); font-size: 13px; font-variant-numeric: tabular-nums; text-align: right; }}
.track {{ grid-column: 1; height: 8px; background: var(--line); border-radius: 4px; overflow: hidden; align-self: center; }}
.fill {{ display: block; height: 100%; background: var(--accent); border-radius: 4px; }}
.fill.over {{ background: #b4531f; }}
:root[data-theme="dark"] .fill.over {{ background: #e8a06b; }}
.est {{ font-family: var(--font-num); font-size: 12px; color: var(--muted); text-align: right; }}
.drow.nodata .mins {{ color: var(--muted); font-style: italic; font-family: var(--font-ui); }}
</style>
<main>
<header><h1>{title}</h1><span class="sub">{state}<span id="donen" data-base="{done}" data-total="{total}">{done}</span> of {total} done</span><div class="bar"><i id="barfill"></i></div></header>
{goal}
<h2>To do</h2>
<div id="blocks">{blocks}</div>
{donesec}
{tomorrow}
{log}
</main>
<script>
(function () {{
  var DAY = "{day}";
  function mark() {{
    var now = new Date(), today = now.toISOString().slice(0, 10) === DAY || now.getFullYear() + "-" +
      String(now.getMonth() + 1).padStart(2, "0") + "-" + String(now.getDate()).padStart(2, "0") === DAY;
    var hhmm = String(now.getHours()).padStart(2, "0") + ":" + String(now.getMinutes()).padStart(2, "0");
    var upcoming = 0, hasNow = false;
    document.querySelectorAll(".block[data-start]").forEach(function (b) {{
      b.classList.remove("now", "past"); b.style.removeProperty("--k");
      if (!today) return;
      var s = b.dataset.start, e = b.dataset.end;
      var wraps = e <= s;  // a block that runs past midnight, such as 23:50-00:35
      var inside = wraps ? (hhmm >= s || hhmm < e) : (hhmm >= s && hhmm < e);
      if (!wraps && hhmm >= e) b.classList.add("past");
      else if (inside) {{ b.classList.add("now"); hasNow = true; }}
      else {{ upcoming += 1; b.style.setProperty("--k", Math.min(upcoming - (hasNow ? 0 : 1), 4)); }}
    }});
  }}
  mark(); setInterval(mark, 60000);
  // Ticks made on this page are kept in this browser only; the day file is changed by asking Claude to record the action.
  var KEY = "dayplan-ticks-" + DAY, ticks = {{}};
  try {{ ticks = JSON.parse(localStorage.getItem(KEY) || "{{}}"); }} catch (e) {{}}
  function paint() {{
    var n = document.getElementById("donen"), base = +n.dataset.base, total = +n.dataset.total, extra = 0;
    document.querySelectorAll("li.item[data-id]").forEach(function (li) {{
      var b = li.querySelector("button.tick"); if (!b) return;
      var on = !!ticks[li.dataset.id]; if (on) extra += 1;
      li.classList.toggle("local", on); b.setAttribute("aria-checked", on); b.textContent = on ? "✓" : "";
      b.style.background = on ? "var(--accent)" : ""; b.style.borderColor = on ? "var(--accent)" : "";
    }});
    n.textContent = base + extra;
    document.getElementById("barfill").style.width = (100 * (base + extra) / Math.max(total, 1)) + "%";
  }}
  document.addEventListener("click", function (e) {{
    var b = e.target.closest && e.target.closest("button.tick"); if (!b) return;
    var id = b.closest("li.item").dataset.id;
    if (ticks[id]) delete ticks[id]; else ticks[id] = 1;
    try {{ localStorage.setItem(KEY, JSON.stringify(ticks)); }} catch (e) {{}}
    paint();
  }});
  paint();
}})();
</script>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--date", default=date.today().isoformat())
    ap.add_argument("--out")
    ap.add_argument("--preview", type=Path, help="commit-plan JSON to draw without saving it")
    ap.add_argument("--no-locations", action="store_true", help="don't read quest and mission names from METIS")
    args = ap.parse_args()
    if not args.preview:
        return draw(args)
    original = os.environ.get("DAYBOOK_DIR")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            preview_copy(args.date, args.preview, Path(tmp))
            os.environ["DAYBOOK_DIR"] = tmp
            return draw(args)
        except (OSError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1
        finally:
            if original is None:
                os.environ.pop("DAYBOOK_DIR", None)
            else:
                os.environ["DAYBOOK_DIR"] = original


def draw(args) -> int:
    path = day_file(args.date)
    if not path.exists():
        print(f"No day file for {args.date} at {path}. Run the daybook-morning skill first.", file=sys.stderr)
        return 1
    text = path.read_text()
    plan = parse_items(sections(text).get("Plan", []))
    todo = [] if args.no_locations else [i for i, it in plan.items() if not it["done"]]
    later = list(parse_items(sections(text).get("Not today", [])))
    dues = {}
    where = {} if args.no_locations or not todo + later else lookup_where(todo + later, dues)
    page = render(args.date, text, where, preview=bool(args.preview), dues=dues)
    if args.out:
        Path(args.out).write_text(page)
        print(args.out)
    else:
        print(page)
    return 0


if __name__ == "__main__":
    sys.exit(main())
