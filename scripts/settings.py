#!/usr/bin/env python3
"""Read and write the user's preferences in settings/my_preferences.md.

The file is plain Markdown, one "- Setting name: value" line per setting, so a person can read
and edit it by hand. It is git-ignored. Setting names match without regard to case, spacing
or punctuation ("meeting link", "Meeting-Link" and "Meeting link" are the same setting).

    python3 scripts/settings.py get "Meeting link"     # prints the value; exit 1 if not set
    python3 scripts/settings.py set "Meeting link" "http://example.com/room"
    python3 scripts/settings.py list
    python3 scripts/settings.py path
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETTINGS_DIR = ROOT / "settings"
PREFERENCES = SETTINGS_DIR / "my_preferences.md"
HEADER = (
    "# My preferences\n\n"
    "One line per setting: `- Setting name: value`. Edit a line here, or ask Claude to change it.\n"
    "This file stays on your computer and is never committed.\n\n"
)
LINE = re.compile(r"^\s*[-*]\s+([^:]+?)\s*:\s*(.*?)\s*$")


def normalise(name):
    return " ".join(re.findall(r"[a-z0-9]+", name.lower()))


def read_lines(path=None):
    path = path or PREFERENCES
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []


def entries(path=None):
    """Return [(label, value)] for every setting line, in file order."""
    found = []
    for line in read_lines(path):
        match = LINE.match(line)
        if match:
            found.append((match.group(1), match.group(2)))
    return found


def get(name, path=None):
    """Return the value, or None when the setting is missing or empty."""
    wanted = normalise(name)
    for label, value in entries(path):
        if normalise(label) == wanted and value:
            return value
    return None


def set_value(name, value, path=None):
    """Replace the setting's line or append it. Never leaves two lines for one setting."""
    path = path or PREFERENCES
    value = " ".join(str(value).split())
    if not normalise(name) or not value:
        raise ValueError("a setting needs a name and a value")
    wanted = normalise(name)
    lines = read_lines(path)
    out, done = [], False
    for line in lines:
        match = LINE.match(line)
        if match and normalise(match.group(1)) == wanted:
            if not done:
                out.append(f"- {match.group(1)}: {value}")
                done = True
            continue  # drop a duplicate line for the same setting
        out.append(line)
    if not done:
        if not lines:
            out = HEADER.rstrip("\n").splitlines() + [""]
        while lines and out and out[-1] == "":
            out.pop()
        out.append(f"- {' '.join(name.split()).capitalize()}: {value}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("get").add_argument("name")
    put = commands.add_parser("set")
    put.add_argument("name")
    put.add_argument("value")
    commands.add_parser("list")
    commands.add_parser("path")
    args = parser.parse_args(argv)

    if args.command == "get":
        value = get(args.name)
        if value is None:
            return 1
        print(value)
    elif args.command == "set":
        try:
            set_value(args.name, args.value)
        except ValueError as error:
            print(error, file=sys.stderr)
            return 2
        print(f"{args.name}: saved")
    elif args.command == "list":
        for label, value in entries():
            print(f"{label}: {value}")
    else:
        print(PREFERENCES)
    return 0


if __name__ == "__main__":
    sys.exit(main())
