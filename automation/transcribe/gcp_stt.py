"""Google Cloud STT (chirp_3) with diarization, reusing METIS's implementation.

Third transcription path, after the hosted pyannoteAI stage (50-hour trial quota,
depleted 2026-08-14) and local WhisperX. Used because chirp_3 accepts up to
1 hour per file with diarization, and every remaining video is under 57 minutes.

The heavy lifting is METIS's `metis_apps/coherence/chirp_transcribe.py`, imported
by path rather than reimplemented: it already handles FLAC extraction, GCS
staging, BatchRecognize, polling and cleanup, and encodes hard-won facts about
chirp_3 (served from the `us`/`eu` multi-regions only, requiring a matching
`us-speech.googleapis.com` endpoint).

IMPORTANT — timings are estimates. chirp_3 diarization runs without word time
offsets (enabling them would drop the limit to 20 minutes), so the response has
no timestamps. METIS estimates each turn's offset from word position across the
known duration, and this module spreads words evenly inside their turn. Speaker
attribution is real; the clock is approximate.
"""
import base64
import importlib.util
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from .preflight import OUTPUT_ROOT, REPO_ROOT

WORK_DIR = OUTPUT_ROOT / "work"
CHIRP_MODULE = Path("/Users/vvorski/dev/METIS/metis_apps/coherence/chirp_transcribe.py")
MAX_SPEAKERS = 12  # panels in this corpus run large; METIS defaults to 6


@dataclass
class Segment:
    """A speaker-attributed utterance. Mirrors METIS's ParsedSegment, minus the
    Django-oriented person_id, so this module's parsing stays testable offline."""

    text: str
    offset_ms: int
    speaker_tag: int


def _load_chirp():
    """Import METIS's chirp module by path. Its google imports are lazy and it has
    no Django dependency at module level, so it loads standalone."""
    if not CHIRP_MODULE.exists():
        raise RuntimeError(f"METIS chirp module not found at {CHIRP_MODULE}")
    spec = importlib.util.spec_from_file_location("chirp_transcribe", CHIRP_MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _config():
    load_dotenv(REPO_ROOT / ".env")
    raw = os.environ.get("GOOGLE_STT_CREDENTIALS_B64")
    bucket = os.environ.get("GOOGLE_STT_BUCKET")
    if not raw or not bucket:
        raise RuntimeError("GOOGLE_STT_CREDENTIALS_B64 and GOOGLE_STT_BUCKET required in .env")
    return json.loads(base64.b64decode(raw)), bucket


def segments_to_pipeline_shape(segments, duration_s):
    """Convert speaker segments into this pipeline's (words, turns).

    Each turn runs from its own offset to the next segment's offset (last one to
    the end of the recording). Words are spread evenly inside their turn so that
    merge.assign_speakers, which matches on word midpoint, attributes every word
    back to the speaker it actually came from.
    """
    usable = [s for s in segments if (s.text or "").strip()]
    if not usable:
        return [], []

    turns, words = [], []
    for i, seg in enumerate(usable):
        start = seg.offset_ms / 1000.0
        end = usable[i + 1].offset_ms / 1000.0 if i + 1 < len(usable) else float(duration_s)
        if end <= start:  # degenerate estimate; give it a nominal slice
            end = start + 0.1
        turns.append({"start": start, "end": end,
                      "speaker": f"SPEAKER_{seg.speaker_tag:02d}"})

        tokens = seg.text.split()
        if not tokens:
            continue
        step = (end - start) / len(tokens)
        for j, tok in enumerate(tokens):
            words.append({"word": tok, "start": start + j * step,
                          "end": start + (j + 1) * step, "score": 1.0})
    return words, turns


def _duration_seconds(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(path)],
                       capture_output=True, text=True, timeout=120)
    return float(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else None


def transcribe(video_id, audio_path, max_speakers=MAX_SPEAKERS):
    """Run chirp_3 batch recognition with diarization. Returns (words, turns)."""
    chirp = _load_chirp()
    credentials, bucket = _config()
    duration_s = _duration_seconds(audio_path)
    if duration_s is None:
        raise RuntimeError(f"could not read duration of {audio_path}")

    parsed = chirp.transcribe_recording(
        recording_abs_path=str(Path(audio_path).resolve()),
        credentials_info=credentials,
        bucket=bucket,
        conversation_id=video_id,   # only used to namespace the GCS staging prefix
        max_speakers=max_speakers,
    )
    segments = [Segment(text=p.text, offset_ms=p.offset_ms, speaker_tag=p.speaker_tag)
                for p in parsed]
    return segments_to_pipeline_shape(segments, duration_s)


def _transcribe_in_process(video_id, audio_path):
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    out = WORK_DIR / f"{video_id}.gcp.json"
    words, turns = transcribe(video_id, audio_path)
    out.write_text(json.dumps({"words": words, "turns": turns,
                               "timings": "estimated (chirp_3 diarization has no word offsets)"}))
    return out


def transcribe_to_file(video_id, audio_path):
    """Transcribe in a *fresh subprocess*, one per video.

    The gRPC client leaves background threads and file descriptors behind, and
    after a few files in the same process, ffprobe/ffmpeg calls start failing
    ("could not read duration", "ffmpeg audio extraction failed") on audio that
    is provably fine. Process isolation costs an interpreter start per video and
    removes the failure entirely.
    """
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    out = WORK_DIR / f"{video_id}.gcp.json"
    if out.exists():
        return out
    r = subprocess.run(
        [os.sys.executable, "-m", "automation.transcribe.gcp_stt", video_id, str(audio_path)],
        capture_output=True, text=True, timeout=5400, cwd=str(REPO_ROOT))
    if r.returncode != 0 or not out.exists():
        tail = (r.stderr or "").strip().splitlines()
        raise RuntimeError(tail[-1] if tail else "gcp subprocess failed")
    return out


if __name__ == "__main__":
    import sys as _sys
    _transcribe_in_process(_sys.argv[1], _sys.argv[2])
