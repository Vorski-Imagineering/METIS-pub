"""Paced YouTube audio retrieval with truncation guards."""
import random
import subprocess
import time

from .preflight import OUTPUT_ROOT

AUDIO_DIR = OUTPUT_ROOT / "audio"

# Pacing constants, set from observed throttling rather than guesswork.
# 2026-08-14: an 8s mean produced HTTP 403 on 13 of the first 36 videos, with
# four consecutive failures. Sustained bulk needs a far longer gap than a
# handful of one-off fetches does.
DEFAULT_MEAN_S = 45.0
DEFAULT_MIN_S = 10.0
BURST_SIZE = 20          # videos between long breaks
BURST_BREAK_MEAN_S = 420.0   # ~7 min, because failures clustered rather than spread


def is_burst_boundary(count, size=BURST_SIZE):
    """True when `count` videos have been processed and a long break is due."""
    return count > 0 and count % size == 0


def burst_break():
    """A long, randomised pause between batches. Returns the seconds slept."""
    return human_delay(mean_seconds=BURST_BREAK_MEAN_S, minimum=BURST_BREAK_MEAN_S / 2)


def human_delay(mean_seconds=DEFAULT_MEAN_S, minimum=DEFAULT_MIN_S):
    """Sleep an exponentially-distributed interval. Returns the seconds slept.

    Exponential, not uniform: real human request gaps are mostly short with an
    occasional long one, and a constant interval is itself a machine fingerprint.
    A burst of unpaced requests got this IP throttled on 2026-08-14.
    """
    delay = minimum + random.expovariate(1.0 / max(mean_seconds - minimum, 0.1))
    time.sleep(delay)
    return delay


def _run(cmd, timeout=1800):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def probe_duration(url):
    """Return (duration_seconds, detail). duration is None when unavailable."""
    r = _run(["yt-dlp", "--skip-download", "--no-warnings", "--print", "%(duration)s", url],
             timeout=120)
    text = r.stdout.strip().splitlines()
    if r.returncode != 0 or not text or not text[0].isdigit():
        err = (r.stderr or "").strip().splitlines()
        return None, (err[-1] if err else "probe failed")
    return int(text[0]), "ok"


def _ffprobe_duration(path):
    r = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
              "-of", "default=nw=1:nk=1", str(path)], timeout=120)
    if r.returncode != 0:
        return None
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def verify_duration(path, expected_s, tolerance_s=30):
    """Guard against silent truncation: a partial download otherwise looks like success."""
    actual = _ffprobe_duration(path)
    if actual is None:
        return False, "ffprobe failed to read duration"
    if expected_s and abs(actual - expected_s) > tolerance_s:
        return False, f"duration mismatch: got {actual:.0f}s, expected {expected_s}s"
    return True, f"{actual:.0f}s"


def fetch_audio(video_id, url):
    """Download audio as 16 kHz mono wav. Returns the path. Raises RuntimeError on failure."""
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    dest = AUDIO_DIR / f"{video_id}.wav"
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    r = _run([
        "yt-dlp", "-x", "--audio-format", "wav", "--no-playlist", "--no-progress",
        "--postprocessor-args", "ExtractAudio:-ac 1 -ar 16000",
        "-o", str(AUDIO_DIR / f"{video_id}.%(ext)s"), url,
    ])
    if r.returncode != 0 or not dest.exists():
        tail = (r.stderr or "").strip().splitlines()
        raise RuntimeError(tail[-1] if tail else "yt-dlp failed")
    return dest
