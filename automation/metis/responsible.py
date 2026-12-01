#!/usr/bin/env python3
"""Everything one person is responsible for in METIS, as clickable Markdown.

    python3 automation/metis/responsible.py <person id> [--finished]

Actions come from GET /actions?responsible=<id> (what they OWN, not what they are merely
linked to) and are grouped by quest, then mission. Quests and missions they are responsible
for are listed first. --finished adds done and retired actions.
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import metis_api as m  # noqa: E402

WEB = "https://app.the-gathering.earth"


def esc(text):
    return str(text).replace("\\", "\\\\").replace("|", "\\|").replace("[", "\\[").replace("]", "\\]").replace("\n", " ")


def holon_link(hid, name):
    return f"[{esc(name)}]({WEB}/holon/{hid}/)" if hid else "(none)"


DONE_STEPS = {"posted", "re-shared", "done", "retired"}


def due(day, step_slug=""):
    if not day:
        return "—"
    late = day < date.today().isoformat() and step_slug not in DONE_STEPS
    return f"{day} ⚠ overdue" if late else day


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1 or not args[0].isdigit():
        sys.exit(__doc__)
    pid = int(args[0])
    creds = m.read_credentials()
    with m.session(creds) as (token, _):
        get = lambda path: m.call(path, token)
        person = get(f"/people/{pid}")
        flt = "&finished=all" if "--finished" in sys.argv else ""
        groups = get(f"/actions?responsible={pid}{flt}")["groups"]
        actions = [a for g in groups for a in g["items"]]
        owned = []
        for q in get("/quests")["items"]:
            for kind, hid, label in [("Quest", q["id"], q["name"])] + [
                    ("Mission", x["id"], f'{q["name"]} › {x["name"]}') for x in q["missions"]]:
                lc = get(f"/holons/{hid}").get("lifecycle") or {}
                if lc.get("responsible_person_id") == pid:
                    owned.append((kind, hid, label, lc.get("step_title")))

    name = person.get("name") or f"person {pid}"
    print(f"## {esc(name)} is responsible for\n")
    print(f"{len(actions)} action(s), {len(owned)} quest/mission(s). Responsible means they own it; "
          "actions they are only linked to are not counted.\n")
    if owned:
        print("### Quests and missions\n\n| | Name | Stage |\n|---|---|---|")
        for kind, hid, label, step in owned:
            print(f"| {kind} | {holon_link(hid, label)} | {esc(step or '?')} |")
        print()
    by = {}
    for a in actions:
        by.setdefault((a["quest_id"], a["quest_name"], a["mission_id"], a["mission_name"]), []).append(a)
    for (qid, qn, mid, mn), items in sorted(by.items(), key=lambda kv: (str(kv[0][1]), str(kv[0][3]))):
        head = holon_link(qid, qn) + (f" › {holon_link(mid, mn)}" if mid else "")
        print(f"### {head}\n\n| Action | Step | Follow up |\n|---|---|---|")
        for a in sorted(items, key=lambda x: x["follow_up_after"] or "9999"):
            step = esc(a["step_title"])
            print(f"| [{esc(a['name'])}]({a['url']}) | {step} | {due(a['follow_up_after'], a['step_slug'])} |")
        print()


if __name__ == "__main__":
    main()
