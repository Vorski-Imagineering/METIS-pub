"""Export transcripts as plain .txt files named after the conversation.

The pipeline works in YouTube video IDs because that is the only identifier
that is stable and collision-free. A directory of `bmN7Ru0WOM0.md` is useless
to a human reading the corpus, so this stage renames on the way out: date first
so the folder sorts chronologically, then the title, then the speaker-named
text.
"""
import json
import re
import unicodedata
from collections import Counter

from .merge import TRANSCRIPT_DIR, _hhmmss
from .naming import apply_names, load_names
from .preflight import OUTPUT_ROOT

EXPORT_DIR = OUTPUT_ROOT / "txt"
MAX_TITLE = 110

# Reserved on one filesystem or another, plus the ones that make shell quoting
# miserable. Replaced rather than dropped so words don't run together.
_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def safe_title(title):
    title = unicodedata.normalize("NFC", title or "").strip()
    title = _UNSAFE.sub("-", title)
    title = re.sub(r"\s+", " ", title).strip(" .-")
    if len(title) > MAX_TITLE:
        title = title[:MAX_TITLE].rsplit(" ", 1)[0].rstrip(" .-") + "..."
    return title or "untitled"


def base_name(entry):
    date = (entry.get("published") or "undated")[:10]
    return f"{date} {safe_title(entry.get('title'))}"


def assign_filenames(entries):
    """Map video_id -> filename, disambiguating repeats with the video ID.

    Several conversations in the corpus share a title (recurring series), so a
    title-only name would silently overwrite. The ID is appended only to the
    ones that actually clash, keeping the common case clean.
    """
    counts = Counter(base_name(e) for e in entries)
    names = {}
    for e in entries:
        base = base_name(e)
        suffix = f" [{e['video_id']}]" if counts[base] > 1 else ""
        names[e["video_id"]] = f"{base}{suffix}.txt"
    return names


def to_text(entry, turns):
    named = apply_names(turns, load_names(entry["video_id"]))
    speakers = list(dict.fromkeys(t["speaker_name"] for t in named))
    header = [
        entry.get("title", entry["video_id"]),
        f"Published: {entry.get('published', 'unknown')}",
        f"Source:    {entry['url']}",
        f"Speakers:  {', '.join(speakers) if speakers else 'none detected'}",
        "",
        "-" * 78,
        "",
    ]
    body = []
    for t in named:
        body.append(f"[{_hhmmss(t['start'])}] {t['speaker_name']}")
        body.append(t["text"])
        body.append("")
    return "\n".join(header + body).rstrip() + "\n"


def export_all(entries):
    """Write one .txt per transcript that exists on disk. Returns paths written."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    filenames = assign_filenames(entries)
    written = []
    for entry in entries:
        src = TRANSCRIPT_DIR / f"{entry['video_id']}.json"
        if not src.exists():
            continue
        turns = json.loads(src.read_text()).get("turns", [])
        path = EXPORT_DIR / filenames[entry["video_id"]]
        path.write_text(to_text(entry, turns))
        written.append(path)
    return written
