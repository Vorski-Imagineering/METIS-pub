"""Join word-level timings to speaker turns and render human-readable transcripts."""
import json

from .preflight import OUTPUT_ROOT

TRANSCRIPT_DIR = OUTPUT_ROOT / "transcripts"


def _hhmmss(seconds):
    s = int(seconds)
    if s >= 3600:
        return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"
    return f"{s // 60:02d}:{s % 60:02d}"


def assign_speakers(words, turns):
    """Tag each word with the speaker whose turn contains its midpoint.

    Midpoint rather than start: a word straddling a speaker change belongs to
    whoever was talking for most of it. Words outside every turn (gaps, music)
    fall back to the nearest turn by distance.
    """
    out = []
    for w in words:
        mid = (w["start"] + w["end"]) / 2
        speaker = "UNKNOWN"
        if turns:
            containing = next((t for t in turns if t["start"] <= mid <= t["end"]), None)
            if containing:
                speaker = containing["speaker"]
            else:
                nearest = min(turns,
                              key=lambda t: min(abs(mid - t["start"]), abs(mid - t["end"])))
                speaker = nearest["speaker"]
        out.append({**w, "speaker": speaker})
    return out


def group_into_turns(words):
    """Collapse consecutive words by the same speaker into readable turns."""
    turns = []
    for w in words:
        if turns and turns[-1]["speaker"] == w["speaker"]:
            turns[-1]["end"] = w["end"]
            turns[-1]["words"].append(w["word"].strip())
        else:
            turns.append({"speaker": w["speaker"], "start": w["start"], "end": w["end"],
                          "words": [w["word"].strip()]})
    for t in turns:
        t["text"] = " ".join(t.pop("words")).strip()
    return turns


def to_markdown(entry, turns):
    lines = [
        f"# {entry['title']}",
        "",
        f"- **Source:** {entry['url']}",
        f"- **Published:** {entry.get('published', 'unknown')}",
        f"- **Video ID:** `{entry['video_id']}`",
        f"- **Speakers detected:** {len({t['speaker'] for t in turns})}",
        "",
        "---",
        "",
    ]
    for t in turns:
        lines.append(f"**{t['speaker']}** [{_hhmmss(t['start'])}]")
        lines.append("")
        lines.append(t["text"])
        lines.append("")
    return "\n".join(lines)


def write_outputs(entry, words, turns):
    """Write both machine-readable JSON and human-readable Markdown."""
    TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    vid = entry["video_id"]
    tagged = assign_speakers(words, turns)
    grouped = group_into_turns(tagged)
    (TRANSCRIPT_DIR / f"{vid}.json").write_text(json.dumps(
        {"video_id": vid, "title": entry["title"], "url": entry["url"],
         "published": entry.get("published"), "turns": grouped, "words": tagged},
        ensure_ascii=False))
    (TRANSCRIPT_DIR / f"{vid}.md").write_text(to_markdown(entry, grouped))
    return grouped
