"""Corpus-wide speaker identification by matching voice embeddings to a name library.

Diarization never identifies anyone — it returns SPEAKER_00. Because the same
people recur across many of the 142 videos, enrolling each person once and
matching by embedding names them everywhere. Without this the corpus is
searchable by content but not by person.
"""
import json
import math

from .preflight import OUTPUT_ROOT

VOICEPRINTS_PATH = OUTPUT_ROOT / "voiceprints.json"
DEFAULT_THRESHOLD = 0.65


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return 0.0 if na == 0 or nb == 0 else dot / (na * nb)


def match_speaker(embedding, voiceprints, threshold=DEFAULT_THRESHOLD):
    """Return (name, score) of the closest enrolled voice, or (None, best_score)."""
    best_name, best_score = None, -1.0
    for name, vec in voiceprints.items():
        score = cosine(embedding, vec)
        if score > best_score:
            best_name, best_score = name, score
    if best_score < threshold:
        return None, best_score
    return best_name, best_score


def add_voiceprint(voiceprints, name, embedding):
    """Enrol or reinforce a voice. Repeat enrolments average, which makes matching
    materially more robust across differing microphones and room acoustics."""
    if name in voiceprints:
        old = voiceprints[name]
        voiceprints[name] = [(o + n) / 2 for o, n in zip(old, embedding)]
    else:
        voiceprints[name] = list(embedding)


def relabel(turns, mapping):
    return [{**t, "speaker": mapping.get(t["speaker"], t["speaker"])} for t in turns]


def load_voiceprints():
    if not VOICEPRINTS_PATH.exists():
        return {}
    return json.loads(VOICEPRINTS_PATH.read_text())


def save_voiceprints(voiceprints):
    VOICEPRINTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    VOICEPRINTS_PATH.write_text(json.dumps(voiceprints))


def identify_file(embeddings, threshold=DEFAULT_THRESHOLD):
    """Map this file's SPEAKER_xx labels to enrolled names where confident."""
    voiceprints = load_voiceprints()
    mapping, scores = {}, {}
    for label, vec in embeddings.items():
        name, score = match_speaker(vec, voiceprints, threshold)
        scores[label] = round(score, 3)
        if name:
            mapping[label] = name
    return mapping, scores
