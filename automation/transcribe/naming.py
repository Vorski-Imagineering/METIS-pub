"""Put real names on SPEAKER_00 labels using text we already have.

Voiceprint enrolment (see enroll.py) needs a labelled sample of every person
before it can recognise anyone. These recordings instead name their own
speakers out loud -- people introduce themselves, hosts hand over by name, and
the YouTube description usually lists the panel. That evidence is free and
already on disk, so this module packages it for a language model to resolve and
stores the resulting label -> name mapping alongside the transcripts.

Nothing here rewrites a transcript. The mapping lives in its own file and is
applied at export time, so a bad guess is corrected by editing one small JSON
and re-exporting rather than by re-running the pipeline.
"""
import json
import re

from .preflight import OUTPUT_ROOT

NAMES_DIR = OUTPUT_ROOT / "speakers"

# Phrases that tend to sit next to a name: self-introductions, handovers and
# thanks. Deliberately loose -- a false positive costs a line of context, a
# false negative loses the only mention of someone's name in the whole file.
CUE = re.compile(
    r"\b(?:my name is|i'm|i am|this is|over to you|over to|hand(?:ing)? (?:it )?over"
    r"|passing (?:it )?to|welcome|thank you|thanks|introduce|joining us|with us)\b",
    re.IGNORECASE,
)


def speaker_stats(turns):
    """Per-speaker turn count and speaking time, most talkative first."""
    stats = {}
    for t in turns:
        s = stats.setdefault(t["speaker"], {"speaker": t["speaker"], "turns": 0,
                                            "seconds": 0.0, "first_start": t["start"]})
        s["turns"] += 1
        s["seconds"] += max(t["end"] - t["start"], 0.0)
    return sorted(stats.values(), key=lambda s: -s["seconds"])


def _clip(text, limit):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit].rstrip() + "..."


def cue_lines(turns, max_cues=30, clip=180):
    """Turns containing a naming cue, each tagged with who speaks next.

    The next speaker matters: "over to you, Audrey" identifies the *following*
    voice, not the one saying it. Without that link the strongest signal in a
    facilitated conversation is unusable.
    """
    out = []
    for i, t in enumerate(turns):
        if not CUE.search(t["text"]):
            continue
        nxt = turns[i + 1]["speaker"] if i + 1 < len(turns) else None
        out.append({"speaker": t["speaker"], "text": _clip(t["text"], clip), "next": nxt})
        if len(out) >= max_cues:
            break
    return out


def build_evidence(entry, turns, max_cues=30, desc_chars=1500):
    """Compact, human-readable packet: everything needed to name the speakers.

    Kept small on purpose -- full transcripts across the corpus run to hundreds
    of thousands of words, while the naming signal is concentrated in the
    description, the opening turns and the cue lines.
    """
    lines = [
        f"VIDEO: {entry['video_id']}",
        f"TITLE: {entry.get('title', '')}",
        f"PUBLISHED: {entry.get('published', '')}",
    ]
    desc = (entry.get("description") or "").strip()
    if desc:
        lines += ["DESCRIPTION:", _clip(desc, desc_chars)]
    lines.append("SPEAKERS:")
    for s in speaker_stats(turns):
        lines.append(f"  {s['speaker']}: {s['turns']} turns, {int(s['seconds'])}s, "
                     f"first at {int(s['first_start'])}s")
    lines.append("FIRST WORDS OF EACH SPEAKER:")
    seen = set()
    for t in turns:
        if t["speaker"] in seen:
            continue
        seen.add(t["speaker"])
        lines.append(f"  {t['speaker']}: {_clip(t['text'], 220)}")
    lines.append("NAMING CUES (-> next = who speaks immediately after):")
    for c in cue_lines(turns, max_cues=max_cues):
        nxt = f"  -> next: {c['next']}" if c["next"] else ""
        lines.append(f"  {c['speaker']}: {c['text']}{nxt}")
    return "\n".join(lines)


def names_path(video_id):
    return NAMES_DIR / f"{video_id}.json"


def save_names(video_id, mapping, notes=None):
    """Persist a label -> name mapping. Empty names mean 'unidentified'."""
    NAMES_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"video_id": video_id,
               "speakers": {k: v for k, v in mapping.items() if v},
               "notes": notes or ""}
    tmp = names_path(video_id).with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    tmp.replace(names_path(video_id))
    return payload


def load_names(video_id):
    path = names_path(video_id)
    if not path.exists():
        return {}
    return json.loads(path.read_text()).get("speakers", {})


def apply_names(turns, mapping):
    """Return turns with a display name, falling back to the raw label."""
    return [{**t, "speaker_name": mapping.get(t["speaker"], t["speaker"])} for t in turns]
