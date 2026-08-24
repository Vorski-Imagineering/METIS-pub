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

# Capitalised mid-sentence but never a person in this corpus.
_NOT_A_NAME = {
    "Yeah", "Okay", "Sorry", "Hello", "Yes", "The", "And", "But", "For", "This",
    "That", "You", "We", "They", "There", "Here", "What", "How", "Why", "Who",
    "When", "Where", "Which", "Not", "All", "Very", "Really", "Just", "Also",
    "Still", "Sure", "Kind", "Sort", "Going", "Doing", "Working", "Looking",
    "Living", "Coming", "Bringing", "Trying", "Being", "Saying", "Sharing",
    "Thinking", "Listening", "Meeting", "Starting", "Something", "Someone",
    "Anything", "Everyone", "Everything", "Nothing", "Gathering", "Tribes",
    "Tribe", "Camp", "Camps", "Regeneration", "Regenerative", "Questioning",
    "Great", "Good", "Amazing", "Beautiful", "Cool", "Nice", "Thanks", "Thank",
    "More", "Most", "Some", "Many", "Much", "Like", "From", "With", "About",
    "Today", "Tomorrow", "Week", "Year", "Guys", "Land", "Story", "Project",
    "Actually", "Basically", "Literally", "Totally", "Absolutely", "Already",
    "Gonna", "Able", "Their", "Around", "Super", "Because", "Interested",
    "Happy", "Happening", "Speaking", "Active", "Based", "Connected", "Part",
    "See", "Builders", "Logged", "Wanting", "Youtube", "Session", "Tune", "Meet",
}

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


# A capitalised word is only a name candidate mid-sentence -- sentence-initial
# capitals ("Tune in...") are grammar, not people.
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?:;\n])\s+|\s+-\s+")
_CAPWORD = re.compile(r"\b([A-Z][a-z]{2,})\b")
# "my name is X" is reliable even in the all-lowercase transcripts; the looser
# address forms are only trusted when the following word is capitalised, or
# "I'm really excited" would nominate "Really" as a participant.
_NAME_IS = re.compile(r"\b(?:my name is|i'm called|call me)\s+([A-Za-z]{3,})", re.IGNORECASE)
_ADDRESSED = re.compile(
    r"\b(?:i'm|i am|this is|thank you,?|thanks,?|welcome,?|over to,?|hand over to)\s+"
    r"([A-Z][a-z]{2,})")


def candidate_names(entry, turns):
    """Names worth checking against the transcript: description + intro phrases."""
    names = set()
    for sentence in _SENTENCE_SPLIT.split(entry.get("description") or ""):
        # Drop the first word: its capital says nothing about whether it's a name.
        names.update(m.group(1) for m in _CAPWORD.finditer(sentence.split(" ", 1)[-1]))
    for t in turns:
        for pattern in (_NAME_IS, _ADDRESSED):
            names.update(m.group(1).capitalize() for m in pattern.finditer(t["text"]))
    return {n for n in names if n not in _NOT_A_NAME}


def name_mentions(turns, names, min_count=1, max_share=0.6):
    # A real name is said by a few people; a word said by nearly everyone in the
    # room is a common word that slipped through the candidate filter.
    """Who says each name, and how often.

    The useful signal is negative: people rarely say their own name, so a
    speaker who repeatedly says "Victor" is almost certainly not Victor. That
    rules out the confusions self-introductions alone cannot.
    """
    out = {}
    for name in names:
        pattern = re.compile(rf"\b{re.escape(name)}\b", re.IGNORECASE)
        counts = {}
        for t in turns:
            n = len(pattern.findall(t["text"]))
            if n:
                counts[t["speaker"]] = counts.get(t["speaker"], 0) + n
        speakers = len({t["speaker"] for t in turns}) or 1
        if sum(counts.values()) >= min_count and len(counts) <= max(2, speakers * max_share):
            out[name] = dict(sorted(counts.items(), key=lambda kv: -kv[1]))
    return dict(sorted(out.items(), key=lambda kv: -sum(kv[1].values())))


def build_evidence(entry, turns, max_cues=30, desc_chars=3000):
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
    mentions = name_mentions(turns, candidate_names(entry, turns))
    if mentions:
        lines.append("WHO SAYS EACH NAME (a speaker almost never says their own name):")
        for name, counts in list(mentions.items())[:25]:
            lines.append(f"  {name}: " + ", ".join(f"{s}x{n}" for s, n in counts.items()))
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
