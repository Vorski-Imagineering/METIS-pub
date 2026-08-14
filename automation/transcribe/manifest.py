"""Manifest: the single source of truth for what exists and which stages have run."""
import base64
import json
import os
import re

from dotenv import load_dotenv

from .preflight import OUTPUT_ROOT, REPO_ROOT

MANIFEST_PATH = OUTPUT_ROOT / "manifest.json"
SPREADSHEET_ID = "1GKbmiNWGs-bgoLcDBa1bGHIwUwAwK72XUSU72lZikww"
WORKSHEET = "For Corpus"
STAGES = ("fetch", "asr", "diarize", "merge")

_VIDEO_ID = re.compile(r"(?:v=|youtu\.be/|/live/|/shorts/|/embed/)([A-Za-z0-9_-]{11})")


def parse_video_id(url):
    """Extract an 11-char YouTube ID from any common URL form. None if absent."""
    if not url:
        return None
    m = _VIDEO_ID.search(url)
    return m.group(1) if m else None


def build_entries(rows):
    """Build manifest entries from sheet rows: [#, blank, Title, Link, Published, Description]."""
    entries = {}
    for row in rows:
        cells = list(row) + [""] * (6 - len(row))
        vid = parse_video_id(cells[3].strip())
        if not vid:
            continue
        entries[vid] = {
            "video_id": vid,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "title": cells[2].strip(),
            "published": cells[4].strip(),
            "sheet_row": cells[0].strip(),
            "description": cells[5].strip(),
            "duration_s": None,
            "stages": {s: "pending" for s in STAGES},
            "errors": {},
        }
    return entries


def mark(entries, video_id, stage, status, error=None, **extra):
    """Set a stage's status; record error text or arbitrary metadata on the entry."""
    entry = entries[video_id]
    entry["stages"][stage] = status
    if error is not None:
        entry["errors"][stage] = str(error)[:500]
    else:
        entry["errors"].pop(stage, None)
    entry.update(extra)


def load_manifest():
    if not MANIFEST_PATH.exists():
        return {}
    return json.loads(MANIFEST_PATH.read_text())


def save_manifest(entries):
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(entries, indent=1, ensure_ascii=False))
    tmp.replace(MANIFEST_PATH)  # atomic: a killed run never leaves a half-written manifest


def fetch_sheet_rows():
    """Read the corpus tab. Requires GOOGLE_SERVICE_ACCOUNT_B64 in .env."""
    import gspread
    from google.oauth2.service_account import Credentials

    load_dotenv(REPO_ROOT / ".env")
    info = json.loads(base64.b64decode(os.environ["GOOGLE_SERVICE_ACCOUNT_B64"]))
    creds = Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
    ws = gspread.authorize(creds).open_by_key(SPREADSHEET_ID).worksheet(WORKSHEET)
    return [r for r in ws.get_all_values()[1:] if any(c.strip() for c in r)]


def sync_from_sheet():
    """Merge sheet contents into the existing manifest without losing stage progress."""
    existing = load_manifest()
    fresh = build_entries(fetch_sheet_rows())
    for vid, entry in fresh.items():
        if vid in existing:
            entry["stages"] = existing[vid]["stages"]
            entry["errors"] = existing[vid]["errors"]
            entry["duration_s"] = existing[vid].get("duration_s")
        existing[vid] = entry
    save_manifest(existing)
    return existing
