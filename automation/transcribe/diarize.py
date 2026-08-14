"""pyannote diarization: segmentation -> embedding -> clustering over the whole file.

Whole-file clustering is deliberate. Splitting a long recording and diarizing the
pieces yields speaker labels that do not correspond across chunks, because the
clustering step is per-file. This is the exact limitation that made METIS's
chirp_3 integration refuse recordings over 60 minutes.
"""
import json
import os

import numpy as np
from dotenv import load_dotenv

from .preflight import OUTPUT_ROOT, REPO_ROOT

WORK_DIR = OUTPUT_ROOT / "work"
PIPELINE_NAME = "pyannote/speaker-diarization-3.1"
EMBEDDING_NAME = "pyannote/embedding"
MIN_TURN_S = 2.0  # shorter turns give unstable voiceprints

_pipeline = None
_inference = None


def _hf_token():
    load_dotenv(REPO_ROOT / ".env")
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise RuntimeError("HF_TOKEN missing from .env — required for gated pyannote models")
    return token


def _load_pipeline():
    global _pipeline
    if _pipeline is None:
        from pyannote.audio import Pipeline
        _pipeline = Pipeline.from_pretrained(PIPELINE_NAME, use_auth_token=_hf_token())
    return _pipeline


def merge_adjacent(turns, gap_s=0.5):
    """Collapse consecutive turns from the same speaker separated by <= gap_s."""
    merged = []
    for t in sorted(turns, key=lambda x: x["start"]):
        if (merged and merged[-1]["speaker"] == t["speaker"]
                and t["start"] - merged[-1]["end"] <= gap_s):
            merged[-1] = {**merged[-1], "end": t["end"]}
        else:
            merged.append(dict(t))
    return merged


def diarize(audio_path, min_speakers=None, max_speakers=None):
    """Return [{"start","end","speaker"}] for the whole file, sorted by start time."""
    kwargs = {}
    if min_speakers is not None:
        kwargs["min_speakers"] = min_speakers
    if max_speakers is not None:
        kwargs["max_speakers"] = max_speakers
    annotation = _load_pipeline()(str(audio_path), **kwargs)
    turns = [{"start": float(seg.start), "end": float(seg.end), "speaker": str(label)}
             for seg, _track, label in annotation.itertracks(yield_label=True)]
    return merge_adjacent(turns)


def _load_inference():
    global _inference
    if _inference is None:
        from pyannote.audio import Inference, Model
        model = Model.from_pretrained(EMBEDDING_NAME, use_auth_token=_hf_token())
        _inference = Inference(model, window="whole")
    return _inference


def speaker_embeddings(audio_path, turns):
    """Mean embedding per speaker label. Feeds corpus-wide identification.

    Retaining these vectors is the whole reason for running pyannote locally:
    hosted APIs return labels and discard the embeddings, which makes
    cross-file speaker identification impossible.
    """
    from pyannote.core import Segment

    inference = _load_inference()
    per_speaker = {}
    for t in turns:
        if t["end"] - t["start"] < MIN_TURN_S:
            continue
        vec = inference.crop(str(audio_path), Segment(t["start"], t["end"]))
        per_speaker.setdefault(t["speaker"], []).append(np.asarray(vec).reshape(-1))
    return {spk: np.mean(np.vstack(vecs), axis=0).tolist()
            for spk, vecs in per_speaker.items() if vecs}


def diarize_to_file(video_id, audio_path):
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    out = WORK_DIR / f"{video_id}.diar.json"
    if out.exists():
        return out
    turns = diarize(audio_path)
    payload = {"turns": turns, "embeddings": speaker_embeddings(audio_path, turns)}
    out.write_text(json.dumps(payload))
    return out
