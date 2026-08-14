"""pyannoteAI hosted diarization + speaker-attributed transcription.

Replaces the local asr + diarize stages with one API call. Measured 2026-08-14 on
a 79.6 min, 13-participant recording: 85 s wall clock (56x realtime), 14 speakers,
~EUR 0.22. The local pipeline stays as the fallback for when the trial ends.

Flow, each step verified by hand against the live API:
  POST /v1/media/input {"url": "media://key"} -> {"url": <presigned>}
  PUT <presigned> with the audio bytes
  POST /v1/diarize {"url": "media://key", ...}  -> {"jobId", "status"}
  GET  /v1/jobs/{jobId} -> {"status", "output": {...}}   (v1, not v2 — v2 is list-only)
"""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request

from dotenv import load_dotenv

from .preflight import OUTPUT_ROOT, REPO_ROOT

WORK_DIR = OUTPUT_ROOT / "work"
UPLOAD_DIR = OUTPUT_ROOT / "upload"
BASE = "https://api.pyannote.ai"
NAMESPACE = "metis"
DIARIZATION_MODEL = "precision-2"
TRANSCRIPTION_MODEL = "faster-whisper-large-v3-turbo"
POLL_INTERVAL_S = 20
POLL_TIMEOUT_S = 3600


class JobFailed(RuntimeError):
    """A pyannoteAI job failed, was cancelled, or did not finish in time."""


def _api_key():
    load_dotenv(REPO_ROOT / ".env")
    key = os.environ.get("PYANNOTEAI_API_KEY")
    if not key:
        raise RuntimeError("PYANNOTEAI_API_KEY missing from .env")
    return key


def _request(method, url, payload=None, raw=None, headers=None, signed=True):
    """Call the API. `signed=False` omits the Authorization header entirely —
    required for presigned S3 PUTs, which return 400 if one is present."""
    data = raw if raw is not None else (json.dumps(payload).encode() if payload else None)
    hdrs = {}
    if signed:
        hdrs["Authorization"] = f"Bearer {_api_key()}"
    if payload is not None:
        hdrs["Content-Type"] = "application/json"
    hdrs.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read()
    except urllib.error.HTTPError as exc:  # surface the body; the status alone is useless
        detail = exc.read().decode(errors="replace")[:300]
        raise RuntimeError(f"{method} {url.split('?')[0]} -> HTTP {exc.code}: {detail}") from None
    return json.loads(body) if body else {}


def media_key(video_id):
    """Namespaced media:// key. Keys are unique per API token, so collisions are per-team."""
    return f"media://{NAMESPACE}/{video_id}.mp3"


def to_upload_audio(video_id, audio_path):
    """Transcode to 64 kbps mono mp3 for upload — ~4x smaller than 16 kHz wav,
    with no meaningful accuracy cost at speech bitrates."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPLOAD_DIR / f"{video_id}.mp3"
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(audio_path), "-ac", "1", "-ar", "16000",
         "-b:a", "64k", str(dest), "-y"],
        capture_output=True, text=True, timeout=1800)
    if r.returncode != 0 or not dest.exists():
        raise RuntimeError(f"ffmpeg failed: {(r.stderr or '')[-200:]}")
    return dest


def upload(video_id, audio_path):
    """Transcode, request a presigned URL, PUT the bytes. Returns the media:// key."""
    mp3 = to_upload_audio(video_id, audio_path)
    key = media_key(video_id)
    presigned = _request("POST", f"{BASE}/v1/media/input", payload={"url": key})["url"]
    with open(mp3, "rb") as f:
        _request("PUT", presigned, raw=f.read(), signed=False,
                 headers={"Content-Type": "audio/mpeg"})
    return key


def submit(key, num_speakers=None):
    """Create a diarization + transcription job. Returns the jobId."""
    payload = {
        "url": key,
        "model": DIARIZATION_MODEL,
        "transcription": True,
        "transcriptionConfig": {"model": TRANSCRIPTION_MODEL},
        "confidence": True,
        "turnLevelConfidence": True,
    }
    if num_speakers:
        payload["numSpeakers"] = num_speakers
    return _request("POST", f"{BASE}/v1/diarize", payload=payload)["jobId"]


def _get_job(job_id):
    return _request("GET", f"{BASE}/v1/jobs/{job_id}")


def poll_job(job_id, getter=_get_job, interval=POLL_INTERVAL_S, timeout=POLL_TIMEOUT_S):
    """Block until the job reaches a terminal state. Returns its output dict."""
    deadline = time.monotonic() + timeout
    while True:
        job = getter(job_id)
        status = job.get("status")
        if status == "succeeded":
            return job.get("output") or {}
        if status in ("failed", "canceled", "cancelled"):
            raise JobFailed(f"job {job_id} {status}")
        if time.monotonic() >= deadline:
            raise JobFailed(f"job {job_id} timed out after {timeout}s (last status: {status})")
        time.sleep(interval)


def to_pipeline_shape(output):
    """Convert an API result into this pipeline's (words, turns) shapes.

    The API's field names differ but the structure matches, so merge.py consumes
    the result unchanged. Scores are 1.0 because the API reports confidence per
    turn rather than per word.
    """
    turns = [{"start": float(s["start"]), "end": float(s["end"]), "speaker": str(s["speaker"])}
             for s in output.get("diarization", [])]
    words = [{"word": w.get("text", ""), "start": float(w["start"]), "end": float(w["end"]),
              "score": 1.0}
             for w in output.get("wordLevelTranscription", [])
             if w.get("start") is not None and w.get("end") is not None]
    return words, turns


def process_to_file(video_id, audio_path, num_speakers=None):
    """Run the full remote flow and cache the raw result. Returns the output path."""
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    out = WORK_DIR / f"{video_id}.papi.json"
    if out.exists():
        return out
    key = upload(video_id, audio_path)
    job_id = submit(key, num_speakers=num_speakers)
    result = poll_job(job_id)
    out.write_text(json.dumps({"jobId": job_id, "output": result}))
    return out
