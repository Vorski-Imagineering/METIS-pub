#!/usr/bin/env python3
"""Record that the user is working: one line per prompt they send to an agent.

Run as a UserPromptSubmit hook (Claude Code, Codex). Talking to an agent counts as working;
silence counts as not working. Each prompt appends one JSON line to
$DAYBOOK_DIR/activity/YYYY-MM-DD.jsonl (default ~/Documents/Daybook):

    {"ts": "2026-11-29T12:04:11+00:00", "agent": "claude", "session": "abc", "project": "METIS-pub"}

It never stores what the user typed. It never fails the prompt: any error is swallowed.
Usage: activity_hook.py [agent-name]   (reads the hook's JSON on stdin)
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path


def main() -> None:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        payload = {}
    now = datetime.now().astimezone()
    folder = Path(os.environ.get("DAYBOOK_DIR") or Path.home() / "Documents" / "Daybook") / "activity"
    folder.mkdir(parents=True, exist_ok=True)
    cwd = payload.get("cwd") or os.getcwd()
    line = {
        "ts": now.isoformat(timespec="seconds"),
        "agent": sys.argv[1] if len(sys.argv) > 1 else "agent",
        "session": payload.get("session_id"),
        "project": Path(cwd).name if cwd else None,
    }
    with (folder / f"{now.date().isoformat()}.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 - a logging hook must never block the user's prompt
        pass
    sys.exit(0)
