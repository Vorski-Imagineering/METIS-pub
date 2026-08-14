# Corpus Transcription & Diarization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce speaker-attributed transcripts for the 142 videos in the `For Corpus` sheet, with recurring speakers identified by name across the whole corpus.

**Architecture:** A resumable, stage-based local pipeline. Each stage (fetch → ASR → align → diarize → merge → identify) reads and writes a shared JSON manifest keyed by YouTube video ID, so any stage can be re-run for any subset without redoing work. Transcription uses WhisperX (faster-whisper `large-v3-turbo`, CPU int8); diarization uses `pyannote-audio` 4.x, which clusters voice embeddings across each whole file (no chunking, therefore no speaker-identity breaks). A final enrollment stage matches per-file speaker clusters against a corpus-wide voiceprint library to replace `SPEAKER_00` with real names.

**Tech Stack:** Python 3.12, whisperx 3.8.6, torch 2.8.0, pyannote-audio 4.0.7, faster-whisper 1.2.1, yt-dlp 2026.07.04, ffmpeg, gspread.

**Spec:** This document is both spec and plan. Source data: Google Sheet `1GKbmiNWGs-bgoLcDBa1bGHIwUwAwK72XUSU72lZikww`, tab `For Corpus`.

---

## Global Constraints

- **Python 3.12 only.** The system default is 3.14.6, which the torch/CTranslate2 stack does not support. Use `/opt/homebrew/bin/python3.12`.
- **Module location:** `automation/transcribe/`, following the existing `automation/google-sheets/` pattern (`README.md`, `requirements.txt`, `*_cli.py`, local `.venv/`).
- **All generated data goes to `output/transcribe/`.** `output/` is already in `.gitignore`. Never commit audio, transcripts, manifests, or voiceprints.
- **Secrets live in `.env` only** (already gitignored). New key required: `HF_TOKEN`. Never inline a token in code, and never echo one to stdout.
- **ASR settings are fixed by measurement:** model `large-v3-turbo`, `compute_type="int8"`, `threads=10`, `batch_size=16`, `language="en"`. Measured 4.1× realtime on this M4; `large-v3` measured 2.1× and is not worth the 2× cost.
- **Every stage must be idempotent and resumable.** A stage that finds its output already present and valid skips the item.
- **YouTube pacing is mandatory.** A burst of 142 metadata probes on 2026-08-14 got this IP throttled (HTTP 403 on media, "only images available" on the web client). Every YouTube request goes through `human_delay()`. Never parallelise YouTube fetches.
- **One video is unavailable:** `IiPRvazELKs` is a scheduled live event that has not started. Expected to fail fetch; must not abort the run.
- **Corpus facts** (measured 2026-08-14): 142 rows, 142 unique video IDs, 141 with resolvable durations, 55.9 hours total, median 17 min, 10 videos over 60 min, longest 91 min.

---

## File Structure

| File | Responsibility |
|---|---|
| `automation/transcribe/requirements.txt` | Pinned dependency set |
| `automation/transcribe/README.md` | Setup, HF gating steps, CLI usage |
| `automation/transcribe/manifest.py` | Sheet → manifest, status tracking, ID parsing |
| `automation/transcribe/fetch.py` | Paced download, duration verification |
| `automation/transcribe/asr.py` | WhisperX transcription + forced alignment |
| `automation/transcribe/diarize.py` | pyannote diarization + speaker embeddings |
| `automation/transcribe/merge.py` | Word→speaker assignment, JSON/Markdown output |
| `automation/transcribe/enroll.py` | Voiceprint library, cross-file identification |
| `automation/transcribe/transcribe_cli.py` | CLI orchestration over all stages |
| `automation/transcribe/tests/` | pytest suite |
| `output/transcribe/` | manifest.json, audio/, work/, transcripts/, voiceprints.json |

---

## Task 1: Module scaffold and preflight check

**Files:**
- Create: `automation/transcribe/requirements.txt`
- Create: `automation/transcribe/README.md`
- Create: `automation/transcribe/preflight.py`
- Create: `automation/transcribe/tests/test_preflight.py`

**Interfaces:**
- Consumes: nothing
- Produces: `check_environment() -> list[tuple[str, bool, str]]` returning `(check_name, ok, detail)` triples; `OUTPUT_ROOT: Path` constant used by every later module.

- [ ] **Step 1: Write the failing test**

```python
# automation/transcribe/tests/test_preflight.py
from automation.transcribe.preflight import check_environment, OUTPUT_ROOT

def test_output_root_is_under_output_dir():
    assert OUTPUT_ROOT.as_posix().endswith("output/transcribe")

def test_check_environment_returns_named_checks():
    results = check_environment()
    names = {name for name, _ok, _detail in results}
    assert {"python", "ffmpeg", "yt-dlp", "hf_token", "whisperx"} <= names
    for name, ok, detail in results:
        assert isinstance(ok, bool)
        assert isinstance(detail, str) and detail
```

- [ ] **Step 2: Run test to verify it fails**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_preflight.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'automation.transcribe.preflight'`

- [ ] **Step 3: Create the venv and dependencies**

```bash
/opt/homebrew/bin/python3.12 -m venv automation/transcribe/.venv
automation/transcribe/.venv/bin/pip install --upgrade pip
```

```
# automation/transcribe/requirements.txt
whisperx==3.8.6
pyannote.audio==4.0.7
faster-whisper==1.2.1
torch==2.8.0
gspread==6.1.4
google-auth==2.35.0
python-dotenv==1.0.1
pytest==8.3.3
```

```bash
automation/transcribe/.venv/bin/pip install -r automation/transcribe/requirements.txt
touch automation/transcribe/__init__.py automation/transcribe/tests/__init__.py
```

- [ ] **Step 4: Write minimal implementation**

```python
# automation/transcribe/preflight.py
"""Environment checks. Run before any long job so failures surface in seconds, not hours."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = REPO_ROOT / "output" / "transcribe"


def _python_ok():
    v = sys.version_info
    ok = (v.major, v.minor) == (3, 12)
    return ok, f"{v.major}.{v.minor}.{v.micro} (need 3.12; 3.14 breaks torch/CTranslate2)"


def _binary_ok(name):
    path = shutil.which(name)
    if not path:
        return False, f"{name} not on PATH"
    try:
        out = subprocess.run([name, "-version" if name == "ffmpeg" else "--version"],
                             capture_output=True, text=True, timeout=30)
        first = (out.stdout or out.stderr).splitlines()[0]
    except Exception as exc:  # noqa: BLE001 - report, never raise, during preflight
        return False, f"{name} failed to run: {exc}"
    return True, first


def _hf_token_ok():
    load_dotenv(REPO_ROOT / ".env")
    token = os.environ.get("HF_TOKEN", "")
    if not token:
        return False, "HF_TOKEN missing from .env (needed for gated pyannote models)"
    return True, f"present ({len(token)} chars)"


def _whisperx_ok():
    try:
        import whisperx  # noqa: F401
        import torch
    except Exception as exc:  # noqa: BLE001
        return False, f"import failed: {exc}"
    return True, f"whisperx importable, torch {torch.__version__}"


def check_environment():
    """Return [(check_name, ok, detail)] for every precondition of the pipeline."""
    return [
        ("python", *_python_ok()),
        ("ffmpeg", *_binary_ok("ffmpeg")),
        ("yt-dlp", *_binary_ok("yt-dlp")),
        ("hf_token", *_hf_token_ok()),
        ("whisperx", *_whisperx_ok()),
    ]


def main():
    ok_all = True
    for name, ok, detail in check_environment():
        print(f"[{'OK ' if ok else 'FAIL'}] {name:<10} {detail}")
        ok_all &= ok
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    print(f"\noutput root: {OUTPUT_ROOT}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 5: Run test to verify it passes**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_preflight.py -v`
Expected: PASS (2 passed)

- [ ] **Step 6: Run preflight and record what fails**

Run: `automation/transcribe/.venv/bin/python -m automation.transcribe.preflight`
Expected: every check `OK` except `hf_token`, which fails until the token is added. That failure is the signal for the human step below.

- [ ] **Step 7: Document the HuggingFace gating steps in the README**

```markdown
# Corpus Transcription & Diarization

## One-time setup

1. `python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt`
2. Create a free HuggingFace account.
3. While logged in, open each model page and click **Accept**:
   - https://huggingface.co/pyannote/speaker-diarization-3.1
   - https://huggingface.co/pyannote/segmentation-3.0
   These are gated (the authors collect usage info); acceptance is free and instant.
4. Create a read token at https://huggingface.co/settings/tokens
5. Add to the repo `.env`: `HF_TOKEN=hf_...`
6. Verify: `.venv/bin/python -m automation.transcribe.preflight` — all checks OK.

The token authorises a one-time weight download (~100 MB, cached in
`~/.cache/huggingface`). No audio is ever uploaded; all inference is local.
```

- [ ] **Step 8: Commit**

```bash
git add automation/transcribe/
git commit -m "feat(transcribe): scaffold module with preflight environment checks"
```

---

## Task 2: Corpus manifest from the sheet

**Files:**
- Create: `automation/transcribe/manifest.py`
- Create: `automation/transcribe/tests/test_manifest.py`

**Interfaces:**
- Consumes: `OUTPUT_ROOT` from Task 1
- Produces:
  - `parse_video_id(url: str) -> str | None`
  - `build_entries(rows: list[list[str]]) -> dict[str, dict]`
  - `load_manifest() -> dict[str, dict]` / `save_manifest(entries: dict[str, dict]) -> None`
  - `mark(entries: dict, video_id: str, stage: str, status: str, **extra) -> None`
  - Entry shape: `{"video_id", "url", "title", "published", "sheet_row", "duration_s", "stages": {"fetch": "...", "asr": "...", "diarize": "...", "merge": "..."}, "errors": {}}`

- [ ] **Step 1: Write the failing test**

```python
# automation/transcribe/tests/test_manifest.py
from automation.transcribe.manifest import parse_video_id, build_entries, mark

def test_parse_video_id_handles_all_url_forms():
    assert parse_video_id("https://www.youtube.com/watch?v=D2LfQm6vblE") == "D2LfQm6vblE"
    assert parse_video_id("https://youtu.be/D2LfQm6vblE") == "D2LfQm6vblE"
    assert parse_video_id("https://www.youtube.com/live/D2LfQm6vblE") == "D2LfQm6vblE"
    assert parse_video_id("https://www.youtube.com/watch?v=D2LfQm6vblE&t=42s") == "D2LfQm6vblE"
    assert parse_video_id("not a url") is None

def test_build_entries_keys_by_video_id_and_keeps_metadata():
    rows = [
        ["7", "", "Questioning Regeneration", "https://www.youtube.com/watch?v=bmN7Ru0WOM0", "2024-01-24", "desc"],
        ["8", "", "Info Session", "https://www.youtube.com/watch?v=MLiJqIhH4S8", "2024-01-26", ""],
    ]
    entries = build_entries(rows)
    assert set(entries) == {"bmN7Ru0WOM0", "MLiJqIhH4S8"}
    e = entries["bmN7Ru0WOM0"]
    assert e["title"] == "Questioning Regeneration"
    assert e["published"] == "2024-01-24"
    assert e["stages"] == {"fetch": "pending", "asr": "pending", "diarize": "pending", "merge": "pending"}

def test_build_entries_skips_rows_without_a_parseable_link():
    rows = [["9", "", "No link", "", "2024-02-01", ""]]
    assert build_entries(rows) == {}

def test_mark_updates_stage_and_records_extra():
    entries = build_entries([["7", "", "T", "https://youtu.be/bmN7Ru0WOM0", "2024-01-24", ""]])
    mark(entries, "bmN7Ru0WOM0", "fetch", "done", duration_s=4800)
    assert entries["bmN7Ru0WOM0"]["stages"]["fetch"] == "done"
    assert entries["bmN7Ru0WOM0"]["duration_s"] == 4800

def test_mark_records_error_text_on_failure():
    entries = build_entries([["7", "", "T", "https://youtu.be/bmN7Ru0WOM0", "2024-01-24", ""]])
    mark(entries, "bmN7Ru0WOM0", "fetch", "error", error="Video unavailable")
    assert entries["bmN7Ru0WOM0"]["errors"]["fetch"] == "Video unavailable"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_manifest.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'automation.transcribe.manifest'`

- [ ] **Step 3: Write minimal implementation**

```python
# automation/transcribe/manifest.py
"""Manifest: the single source of truth for what exists and which stages have run."""
import base64
import json
import os
import re
from pathlib import Path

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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_manifest.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Build the real manifest and verify the count**

Run: `automation/transcribe/.venv/bin/python -c "from automation.transcribe.manifest import sync_from_sheet; e=sync_from_sheet(); print(len(e), 'entries')"`
Expected: `142 entries`. Any other number means the sheet changed — investigate before continuing.

- [ ] **Step 6: Commit**

```bash
git add automation/transcribe/manifest.py automation/transcribe/tests/test_manifest.py
git commit -m "feat(transcribe): build resumable manifest from corpus sheet"
```

---

## Task 3: Paced audio fetcher

**Files:**
- Create: `automation/transcribe/fetch.py`
- Create: `automation/transcribe/tests/test_fetch.py`

**Interfaces:**
- Consumes: `OUTPUT_ROOT`, `mark`, `load_manifest`, `save_manifest`
- Produces:
  - `human_delay(mean_seconds: float = 8.0, minimum: float = 2.0) -> float` (returns the delay it slept)
  - `probe_duration(url: str) -> tuple[int | None, str]`
  - `fetch_audio(video_id: str, url: str) -> Path`
  - `verify_duration(path: Path, expected_s: int, tolerance_s: int = 30) -> tuple[bool, str]`
  - `AUDIO_DIR = OUTPUT_ROOT / "audio"`

**Why the pacing exists:** on 2026-08-14 a burst of 142 back-to-back metadata probes triggered YouTube throttling — media requests began returning HTTP 403 and the web client reported "only images are available". Exponential (Poisson) gaps mimic human request timing; a fixed sleep is itself a machine fingerprint.

- [ ] **Step 1: Write the failing test**

```python
# automation/transcribe/tests/test_fetch.py
import random
import statistics
from pathlib import Path

import pytest

from automation.transcribe.fetch import human_delay, verify_duration

def test_human_delay_respects_minimum_and_is_exponential(monkeypatch):
    slept = []
    monkeypatch.setattr("automation.transcribe.fetch.time.sleep", slept.append)
    random.seed(1234)
    delays = [human_delay(mean_seconds=8.0, minimum=2.0) for _ in range(400)]
    assert min(delays) >= 2.0, "minimum floor violated"
    assert 6.0 < statistics.mean(delays) < 14.0, "mean far from target"
    assert len(set(round(d, 3) for d in delays)) > 300, "delays not random enough"
    assert slept == delays

def test_verify_duration_accepts_within_tolerance(tmp_path, monkeypatch):
    monkeypatch.setattr("automation.transcribe.fetch._ffprobe_duration", lambda p: 4368.4)
    ok, detail = verify_duration(Path("x.mp3"), 4368, tolerance_s=30)
    assert ok and "4368" in detail

def test_verify_duration_rejects_truncated_file(monkeypatch):
    monkeypatch.setattr("automation.transcribe.fetch._ffprobe_duration", lambda p: 1200.0)
    ok, detail = verify_duration(Path("x.mp3"), 4368, tolerance_s=30)
    assert not ok and "mismatch" in detail
```

- [ ] **Step 2: Run test to verify it fails**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_fetch.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'automation.transcribe.fetch'`

- [ ] **Step 3: Write minimal implementation**

```python
# automation/transcribe/fetch.py
"""Paced YouTube audio retrieval with truncation guards."""
import random
import subprocess
import time
from pathlib import Path

from .preflight import OUTPUT_ROOT

AUDIO_DIR = OUTPUT_ROOT / "audio"


def human_delay(mean_seconds=8.0, minimum=2.0):
    """Sleep an exponentially-distributed interval. Returns the seconds slept.

    Exponential, not uniform: real human request gaps are mostly short with an
    occasional long one, and a constant interval is a machine fingerprint.
    """
    delay = minimum + random.expovariate(1.0 / max(mean_seconds - minimum, 0.1))
    time.sleep(delay)
    return delay


def _run(cmd, timeout=1800):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def probe_duration(url):
    """Return (duration_seconds, detail). duration is None when unavailable."""
    r = _run(["yt-dlp", "--skip-download", "--no-warnings", "--print", "%(duration)s", url], timeout=120)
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_fetch.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Commit**

```bash
git add automation/transcribe/fetch.py automation/transcribe/tests/test_fetch.py
git commit -m "feat(transcribe): paced fetcher with exponential delays and truncation guard"
```

---

## Task 4: ASR and forced alignment

**Files:**
- Create: `automation/transcribe/asr.py`
- Create: `automation/transcribe/tests/test_asr.py`

**Interfaces:**
- Consumes: `OUTPUT_ROOT`
- Produces:
  - `transcribe(audio_path: Path) -> dict` with key `"words"` = `[{"word", "start", "end", "score"}]` and `"language"`
  - `WORK_DIR = OUTPUT_ROOT / "work"`; writes `work/<video_id>.asr.json`

**Measured settings — do not change without re-benchmarking:** `large-v3-turbo` at int8 with 10 threads ran 4.1× realtime on the M4; plain `large-v3` ran 2.1×. Model load is ~28 s and is paid once per process, so batch many files in one invocation rather than one process per file.

- [ ] **Step 1: Write the failing test**

```python
# automation/transcribe/tests/test_asr.py
import subprocess
from pathlib import Path

import pytest

from automation.transcribe.asr import transcribe

@pytest.fixture(scope="module")
def short_wav(tmp_path_factory):
    """30 seconds of real speech, generated from any already-fetched corpus audio."""
    src = next(Path("output/transcribe/audio").glob("*.wav"), None)
    if src is None:
        pytest.skip("no fetched audio available; run the fetch stage first")
    out = tmp_path_factory.mktemp("asr") / "short.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-ss", "60", "-t", "30",
                    "-ac", "1", "-ar", "16000", str(out), "-y"], check=True)
    return out

def test_transcribe_returns_word_level_timestamps(short_wav):
    result = transcribe(short_wav)
    assert result["language"] == "en"
    words = result["words"]
    assert len(words) > 10, "30s of speech should yield more than 10 words"
    first = words[0]
    assert set(first) >= {"word", "start", "end"}
    assert 0 <= first["start"] < first["end"] <= 31
    starts = [w["start"] for w in words]
    assert starts == sorted(starts), "word timestamps must be monotonic"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_asr.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'automation.transcribe.asr'`

- [ ] **Step 3: Write minimal implementation**

```python
# automation/transcribe/asr.py
"""WhisperX transcription plus wav2vec2 forced alignment for word-level timing."""
import json
from pathlib import Path

from .preflight import OUTPUT_ROOT

WORK_DIR = OUTPUT_ROOT / "work"
MODEL_NAME = "large-v3-turbo"
DEVICE = "cpu"
COMPUTE_TYPE = "int8"
THREADS = 10
BATCH_SIZE = 16
LANGUAGE = "en"

_model = None
_align = None


def _load_model():
    """Load once per process — model load costs ~28 s."""
    global _model
    if _model is None:
        import whisperx
        _model = whisperx.load_model(MODEL_NAME, device=DEVICE, compute_type=COMPUTE_TYPE,
                                     threads=THREADS, language=LANGUAGE)
    return _model


def _load_aligner():
    global _align
    if _align is None:
        import whisperx
        _align = whisperx.load_align_model(language_code=LANGUAGE, device=DEVICE)
    return _align


def transcribe(audio_path):
    """Transcribe and align. Returns {"language", "words": [{word,start,end,score}]}."""
    import whisperx

    audio = whisperx.load_audio(str(audio_path))
    result = _load_model().transcribe(audio, batch_size=BATCH_SIZE)
    align_model, metadata = _load_aligner()
    aligned = whisperx.align(result["segments"], align_model, metadata, audio, DEVICE,
                             return_char_alignments=False)
    words = []
    for seg in aligned["segments"]:
        for w in seg.get("words", []):
            # Alignment can fail on a token (music, cross-talk); such words carry no timing.
            if w.get("start") is None or w.get("end") is None:
                continue
            words.append({"word": w["word"], "start": float(w["start"]),
                          "end": float(w["end"]), "score": float(w.get("score", 0.0))})
    return {"language": result.get("language", LANGUAGE), "words": words}


def transcribe_to_file(video_id, audio_path):
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    out = WORK_DIR / f"{video_id}.asr.json"
    if out.exists():
        return out
    payload = transcribe(audio_path)
    out.write_text(json.dumps(payload, ensure_ascii=False))
    return out
```

- [ ] **Step 4: Run test to verify it passes**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_asr.py -v`
Expected: PASS (1 passed, ~1 minute including model load)

- [ ] **Step 5: Commit**

```bash
git add automation/transcribe/asr.py automation/transcribe/tests/test_asr.py
git commit -m "feat(transcribe): whisperx ASR with forced alignment"
```

---

## Task 5: Diarization and speaker embeddings

**Files:**
- Create: `automation/transcribe/diarize.py`
- Create: `automation/transcribe/tests/test_diarize.py`

**Interfaces:**
- Consumes: `OUTPUT_ROOT`, `HF_TOKEN` from `.env`
- Produces:
  - `diarize(audio_path: Path, min_speakers: int | None = None, max_speakers: int | None = None) -> list[dict]` → `[{"start", "end", "speaker"}]` sorted by start
  - `speaker_embeddings(audio_path: Path, turns: list[dict]) -> dict[str, list[float]]` — one mean embedding per speaker label, used by Task 7
  - writes `work/<video_id>.diar.json`

**Note on why embeddings are extracted and kept:** diarization only produces anonymous labels. Retaining the per-speaker embedding vectors is what makes corpus-wide identification (Task 7) possible; most hosted APIs discard them.

- [ ] **Step 1: Write the failing test**

```python
# automation/transcribe/tests/test_diarize.py
import subprocess
from pathlib import Path

import pytest

from automation.transcribe.diarize import diarize, merge_adjacent

def test_merge_adjacent_collapses_same_speaker_runs():
    turns = [
        {"start": 0.0, "end": 5.0, "speaker": "SPEAKER_00"},
        {"start": 5.1, "end": 9.0, "speaker": "SPEAKER_00"},
        {"start": 9.5, "end": 12.0, "speaker": "SPEAKER_01"},
    ]
    merged = merge_adjacent(turns, gap_s=0.5)
    assert len(merged) == 2
    assert merged[0] == {"start": 0.0, "end": 9.0, "speaker": "SPEAKER_00"}

def test_merge_adjacent_keeps_distant_same_speaker_turns_separate():
    turns = [
        {"start": 0.0, "end": 5.0, "speaker": "SPEAKER_00"},
        {"start": 40.0, "end": 45.0, "speaker": "SPEAKER_00"},
    ]
    assert len(merge_adjacent(turns, gap_s=0.5)) == 2

@pytest.mark.slow
def test_diarize_finds_multiple_speakers_in_real_audio(tmp_path):
    src = next(Path("output/transcribe/audio").glob("*.wav"), None)
    if src is None:
        pytest.skip("no fetched audio available")
    clip = tmp_path / "clip.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-ss", "60", "-t", "180",
                    "-ac", "1", "-ar", "16000", str(clip), "-y"], check=True)
    turns = diarize(clip)
    assert turns, "diarization returned no turns"
    assert all(t["end"] > t["start"] for t in turns)
    assert turns == sorted(turns, key=lambda t: t["start"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_diarize.py -v -m "not slow"`
Expected: FAIL with `ModuleNotFoundError: No module named 'automation.transcribe.diarize'`

- [ ] **Step 3: Write minimal implementation**

```python
# automation/transcribe/diarize.py
"""pyannote diarization: segmentation -> embedding -> clustering over the whole file.

Whole-file clustering is deliberate. Splitting a long recording and diarizing the
pieces yields speaker labels that do not correspond across chunks, because the
clustering step is per-file. This is the exact limitation that made METIS's
chirp_3 integration refuse recordings over 60 minutes.
"""
import json
import os
from pathlib import Path

import numpy as np
from dotenv import load_dotenv

from .preflight import OUTPUT_ROOT, REPO_ROOT

WORK_DIR = OUTPUT_ROOT / "work"
PIPELINE_NAME = "pyannote/speaker-diarization-3.1"

_pipeline = None


def _load_pipeline():
    global _pipeline
    if _pipeline is None:
        from pyannote.audio import Pipeline
        load_dotenv(REPO_ROOT / ".env")
        token = os.environ.get("HF_TOKEN")
        if not token:
            raise RuntimeError("HF_TOKEN missing from .env — required for gated pyannote models")
        _pipeline = Pipeline.from_pretrained(PIPELINE_NAME, use_auth_token=token)
    return _pipeline


def merge_adjacent(turns, gap_s=0.5):
    """Collapse consecutive turns from the same speaker separated by <= gap_s."""
    merged = []
    for t in sorted(turns, key=lambda x: x["start"]):
        if merged and merged[-1]["speaker"] == t["speaker"] and t["start"] - merged[-1]["end"] <= gap_s:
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


def speaker_embeddings(audio_path, turns):
    """Mean embedding per speaker label. Feeds corpus-wide identification (Task 7)."""
    from pyannote.audio import Inference, Model

    load_dotenv(REPO_ROOT / ".env")
    model = Model.from_pretrained("pyannote/embedding", use_auth_token=os.environ["HF_TOKEN"])
    inference = Inference(model, window="whole")

    from pyannote.core import Segment

    per_speaker = {}
    for t in turns:
        if t["end"] - t["start"] < 2.0:
            continue  # too short for a stable voiceprint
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_diarize.py -v -m "not slow"`
Expected: PASS (2 passed)

- [ ] **Step 5: Run the slow integration test and record throughput**

Run: `time automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_diarize.py -v -m slow`
Expected: PASS. **Record the wall-clock time for 180 s of audio** — this is the missing number in the corpus estimate. If diarization runs slower than ~2× realtime, total corpus time exceeds 40 h and Task 9's scheduling assumptions need revising.

- [ ] **Step 6: Commit**

```bash
git add automation/transcribe/diarize.py automation/transcribe/tests/test_diarize.py
git commit -m "feat(transcribe): pyannote diarization with retained speaker embeddings"
```

---

## Task 6: Merge words with speakers and write outputs

**Files:**
- Create: `automation/transcribe/merge.py`
- Create: `automation/transcribe/tests/test_merge.py`

**Interfaces:**
- Consumes: `transcribe` output (`words`), `diarize` output (`turns`)
- Produces:
  - `assign_speakers(words: list[dict], turns: list[dict]) -> list[dict]` — each word gains `"speaker"`
  - `group_into_turns(words: list[dict]) -> list[dict]` → `[{"speaker","start","end","text"}]`
  - `to_markdown(entry: dict, turns: list[dict]) -> str`
  - writes `transcripts/<video_id>.json` and `transcripts/<video_id>.md`

- [ ] **Step 1: Write the failing test**

```python
# automation/transcribe/tests/test_merge.py
from automation.transcribe.merge import assign_speakers, group_into_turns, to_markdown

TURNS = [
    {"start": 0.0, "end": 10.0, "speaker": "SPEAKER_00"},
    {"start": 10.0, "end": 20.0, "speaker": "SPEAKER_01"},
]

def test_assign_speakers_uses_word_midpoint():
    words = [
        {"word": "hello", "start": 1.0, "end": 1.4},
        {"word": "there", "start": 9.8, "end": 10.4},   # midpoint 10.1 -> SPEAKER_01
        {"word": "yes", "start": 15.0, "end": 15.3},
    ]
    out = assign_speakers(words, TURNS)
    assert [w["speaker"] for w in out] == ["SPEAKER_00", "SPEAKER_01", "SPEAKER_01"]

def test_assign_speakers_falls_back_to_nearest_turn_for_gap_words():
    words = [{"word": "um", "start": 25.0, "end": 25.2}]  # beyond every turn
    assert assign_speakers(words, TURNS)[0]["speaker"] == "SPEAKER_01"

def test_assign_speakers_handles_empty_turns():
    words = [{"word": "solo", "start": 1.0, "end": 1.5}]
    assert assign_speakers(words, [])[0]["speaker"] == "UNKNOWN"

def test_group_into_turns_merges_consecutive_words_of_one_speaker():
    words = [
        {"word": "hello", "start": 1.0, "end": 1.4, "speaker": "SPEAKER_00"},
        {"word": "there", "start": 1.5, "end": 1.9, "speaker": "SPEAKER_00"},
        {"word": "hi", "start": 12.0, "end": 12.3, "speaker": "SPEAKER_01"},
    ]
    turns = group_into_turns(words)
    assert len(turns) == 2
    assert turns[0]["text"] == "hello there"
    assert turns[0]["start"] == 1.0 and turns[0]["end"] == 1.9

def test_to_markdown_includes_header_and_timestamped_speakers():
    entry = {"title": "Test Talk", "url": "https://youtu.be/abc", "published": "2024-01-24",
             "video_id": "abc"}
    turns = [{"speaker": "Victor", "start": 65.0, "end": 70.0, "text": "hello there"}]
    md = to_markdown(entry, turns)
    assert "# Test Talk" in md
    assert "https://youtu.be/abc" in md
    assert "**Victor**" in md
    assert "[01:05]" in md
    assert "hello there" in md
```

- [ ] **Step 2: Run test to verify it fails**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_merge.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'automation.transcribe.merge'`

- [ ] **Step 3: Write minimal implementation**

```python
# automation/transcribe/merge.py
"""Join word-level timings to speaker turns and render human-readable transcripts."""
import json
from pathlib import Path

from .preflight import OUTPUT_ROOT

TRANSCRIPT_DIR = OUTPUT_ROOT / "transcripts"


def _hhmmss(seconds):
    s = int(seconds)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 \
        else f"{s // 60:02d}:{s % 60:02d}"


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
                nearest = min(turns, key=lambda t: min(abs(mid - t["start"]), abs(mid - t["end"])))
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_merge.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Commit**

```bash
git add automation/transcribe/merge.py automation/transcribe/tests/test_merge.py
git commit -m "feat(transcribe): assign words to speakers and render transcripts"
```

---

## Task 7: Corpus-wide speaker identification

**Files:**
- Create: `automation/transcribe/enroll.py`
- Create: `automation/transcribe/tests/test_enroll.py`

**Interfaces:**
- Consumes: `work/<video_id>.diar.json` embeddings from Task 5
- Produces:
  - `cosine(a: list[float], b: list[float]) -> float`
  - `match_speaker(embedding, voiceprints: dict[str, list[float]], threshold: float = 0.65) -> tuple[str | None, float]`
  - `add_voiceprint(voiceprints: dict, name: str, embedding: list[float]) -> None` (running mean when the name exists)
  - `relabel(turns: list[dict], mapping: dict[str, str]) -> list[dict]`
  - persisted at `output/transcribe/voiceprints.json`

**Why this task exists:** diarization never identifies anyone — it returns `SPEAKER_00`. Because the same people recur across many of the 142 videos, enrolling each person once and matching by embedding names them everywhere. Without this, the corpus is only searchable by content, not by person.

- [ ] **Step 1: Write the failing test**

```python
# automation/transcribe/tests/test_enroll.py
import math

from automation.transcribe.enroll import cosine, match_speaker, add_voiceprint, relabel

def test_cosine_identical_vectors_is_one():
    assert math.isclose(cosine([1.0, 0.0, 0.0], [1.0, 0.0, 0.0]), 1.0, rel_tol=1e-6)

def test_cosine_orthogonal_vectors_is_zero():
    assert math.isclose(cosine([1.0, 0.0], [0.0, 1.0]), 0.0, abs_tol=1e-6)

def test_match_speaker_returns_best_match_above_threshold():
    prints = {"Victor": [1.0, 0.0], "Audrey": [0.0, 1.0]}
    name, score = match_speaker([0.99, 0.14], prints, threshold=0.65)
    assert name == "Victor" and score > 0.9

def test_match_speaker_returns_none_below_threshold():
    prints = {"Victor": [1.0, 0.0]}
    name, score = match_speaker([0.0, 1.0], prints, threshold=0.65)
    assert name is None

def test_add_voiceprint_averages_repeat_enrolments():
    prints = {}
    add_voiceprint(prints, "Victor", [1.0, 0.0])
    add_voiceprint(prints, "Victor", [0.0, 1.0])
    assert prints["Victor"] == [0.5, 0.5]

def test_relabel_renames_only_mapped_speakers():
    turns = [{"speaker": "SPEAKER_00", "text": "a"}, {"speaker": "SPEAKER_01", "text": "b"}]
    out = relabel(turns, {"SPEAKER_00": "Victor"})
    assert [t["speaker"] for t in out] == ["Victor", "SPEAKER_01"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_enroll.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'automation.transcribe.enroll'`

- [ ] **Step 3: Write minimal implementation**

```python
# automation/transcribe/enroll.py
"""Corpus-wide speaker identification by matching voice embeddings to a name library."""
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
    """Enrol or reinforce a voice. Repeat enrolments average, improving robustness."""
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_enroll.py -v`
Expected: PASS (6 passed)

- [ ] **Step 5: Commit**

```bash
git add automation/transcribe/enroll.py automation/transcribe/tests/test_enroll.py
git commit -m "feat(transcribe): voiceprint enrolment and cross-file speaker identification"
```

---

## Task 8: CLI orchestration

**Files:**
- Create: `automation/transcribe/transcribe_cli.py`
- Create: `automation/transcribe/tests/test_cli.py`

**Interfaces:**
- Consumes: every module above
- Produces: subcommands `manifest`, `fetch`, `asr`, `diarize`, `merge`, `run`, `report`; each accepts `--only <id,id>`, `--limit N`, `--no-retry-errors`. (Enrolment is a deliberate human-in-the-loop step performed via the Python snippet in Task 9 Step 5, not a CLI subcommand — a name can only be attached by a person who recognises the voice. `preflight` runs as its own module, `python -m automation.transcribe.preflight`.)

- [ ] **Step 1: Write the failing test**

```python
# automation/transcribe/tests/test_cli.py
from automation.transcribe.transcribe_cli import select_targets

ENTRIES = {
    "aaa": {"video_id": "aaa", "stages": {"fetch": "done", "asr": "pending"}},
    "bbb": {"video_id": "bbb", "stages": {"fetch": "pending", "asr": "pending"}},
    "ccc": {"video_id": "ccc", "stages": {"fetch": "error", "asr": "pending"}},
}

def test_select_targets_skips_completed_stage():
    assert set(select_targets(ENTRIES, "fetch")) == {"bbb", "ccc"}

def test_select_targets_honours_only_filter():
    assert set(select_targets(ENTRIES, "fetch", only=["aaa", "bbb"])) == {"bbb"}

def test_select_targets_honours_limit():
    assert len(select_targets(ENTRIES, "fetch", limit=1)) == 1

def test_select_targets_can_include_errors_or_not():
    assert set(select_targets(ENTRIES, "fetch", retry_errors=False)) == {"bbb"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_cli.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'automation.transcribe.transcribe_cli'`

- [ ] **Step 3: Write minimal implementation**

```python
# automation/transcribe/transcribe_cli.py
"""Stage-based CLI. Every stage is resumable: completed work is skipped."""
import argparse
import json
import sys
import time
from pathlib import Path

from . import asr, diarize, enroll, fetch, merge
from .manifest import load_manifest, mark, save_manifest, sync_from_sheet
from .preflight import OUTPUT_ROOT


def select_targets(entries, stage, only=None, limit=None, retry_errors=True):
    """Video IDs still needing `stage`. 'done' is always skipped."""
    done_states = {"done"} if retry_errors else {"done", "error"}
    ids = [vid for vid, e in entries.items() if e["stages"].get(stage) not in done_states]
    if only:
        ids = [v for v in ids if v in set(only)]
    return ids[:limit] if limit else ids


def _log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    log_path = OUTPUT_ROOT / "run.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a") as f:
        f.write(line + "\n")


def cmd_fetch(entries, targets):
    for i, vid in enumerate(targets, 1):
        e = entries[vid]
        try:
            duration, detail = fetch.probe_duration(e["url"])
            if duration is None:
                mark(entries, vid, "fetch", "error", error=detail)
                _log(f"[{i}/{len(targets)}] {vid} UNAVAILABLE: {detail}")
                save_manifest(entries)
                fetch.human_delay()
                continue
            path = fetch.fetch_audio(vid, e["url"])
            ok, vdetail = fetch.verify_duration(path, duration)
            if not ok:
                path.unlink(missing_ok=True)  # never leave a truncated file to be transcribed
                mark(entries, vid, "fetch", "error", error=vdetail, duration_s=duration)
            else:
                mark(entries, vid, "fetch", "done", duration_s=duration)
            _log(f"[{i}/{len(targets)}] {vid} fetch {'ok' if ok else 'FAILED'} {vdetail}")
        except Exception as exc:  # noqa: BLE001 - one bad video must not end the run
            mark(entries, vid, "fetch", "error", error=exc)
            _log(f"[{i}/{len(targets)}] {vid} fetch ERROR: {exc}")
        save_manifest(entries)
        fetch.human_delay()


def cmd_asr(entries, targets):
    for i, vid in enumerate(targets, 1):
        audio = fetch.AUDIO_DIR / f"{vid}.wav"
        if not audio.exists():
            mark(entries, vid, "asr", "error", error="audio missing; run fetch first")
            continue
        t0 = time.time()
        try:
            asr.transcribe_to_file(vid, audio)
            mark(entries, vid, "asr", "done")
            _log(f"[{i}/{len(targets)}] {vid} asr done in {time.time()-t0:.0f}s")
        except Exception as exc:  # noqa: BLE001
            mark(entries, vid, "asr", "error", error=exc)
            _log(f"[{i}/{len(targets)}] {vid} asr ERROR: {exc}")
        save_manifest(entries)


def cmd_diarize(entries, targets):
    for i, vid in enumerate(targets, 1):
        audio = fetch.AUDIO_DIR / f"{vid}.wav"
        if not audio.exists():
            mark(entries, vid, "diarize", "error", error="audio missing; run fetch first")
            continue
        t0 = time.time()
        try:
            diarize.diarize_to_file(vid, audio)
            mark(entries, vid, "diarize", "done")
            _log(f"[{i}/{len(targets)}] {vid} diarize done in {time.time()-t0:.0f}s")
        except Exception as exc:  # noqa: BLE001
            mark(entries, vid, "diarize", "error", error=exc)
            _log(f"[{i}/{len(targets)}] {vid} diarize ERROR: {exc}")
        save_manifest(entries)


def cmd_merge(entries, targets):
    for vid in targets:
        asr_path = asr.WORK_DIR / f"{vid}.asr.json"
        diar_path = diarize.WORK_DIR / f"{vid}.diar.json"
        if not (asr_path.exists() and diar_path.exists()):
            mark(entries, vid, "merge", "error", error="asr or diarize output missing")
            continue
        words = json.loads(asr_path.read_text())["words"]
        diar = json.loads(diar_path.read_text())
        mapping, scores = enroll.identify_file(diar.get("embeddings", {}))
        turns = enroll.relabel(diar["turns"], mapping)
        merge.write_outputs(entries[vid], words, turns)
        mark(entries, vid, "merge", "done", identified=mapping, match_scores=scores)
        _log(f"{vid} merged; named {len(mapping)}/{len(diar.get('embeddings', {}))} speakers")
        save_manifest(entries)


def cmd_report(entries, _targets):
    from collections import Counter
    for stage in ("fetch", "asr", "diarize", "merge"):
        counts = Counter(e["stages"].get(stage, "pending") for e in entries.values())
        print(f"{stage:<9} " + "  ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    errored = [(v, e["errors"]) for v, e in entries.items() if e["errors"]]
    print(f"\nentries with errors: {len(errored)}")
    for vid, errs in errored[:20]:
        print(f"  {vid}: {errs}")


COMMANDS = {"fetch": cmd_fetch, "asr": cmd_asr, "diarize": cmd_diarize,
            "merge": cmd_merge, "report": cmd_report}


def main(argv=None):
    p = argparse.ArgumentParser(description="Corpus transcription pipeline")
    p.add_argument("command", choices=["manifest", *COMMANDS, "run"])
    p.add_argument("--only", help="comma-separated video IDs")
    p.add_argument("--limit", type=int)
    p.add_argument("--no-retry-errors", action="store_true")
    args = p.parse_args(argv)

    if args.command == "manifest":
        entries = sync_from_sheet()
        print(f"{len(entries)} entries in manifest")
        return 0

    entries = load_manifest()
    if not entries:
        print("manifest empty — run `manifest` first", file=sys.stderr)
        return 1
    only = args.only.split(",") if args.only else None

    stages = ["fetch", "asr", "diarize", "merge"] if args.command == "run" else [args.command]
    for stage in stages:
        if stage == "report":
            cmd_report(entries, None)
            continue
        targets = select_targets(entries, stage, only, args.limit, not args.no_retry_errors)
        _log(f"stage {stage}: {len(targets)} target(s)")
        COMMANDS[stage](entries, targets)
    save_manifest(entries)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `automation/transcribe/.venv/bin/pytest automation/transcribe/tests/test_cli.py -v`
Expected: PASS (4 passed)

- [ ] **Step 5: End-to-end smoke test on one short video**

Run:
```bash
automation/transcribe/.venv/bin/python -m automation.transcribe.transcribe_cli manifest
automation/transcribe/.venv/bin/python -m automation.transcribe.transcribe_cli run --only VUa2R5uoD6w
```
Expected: `output/transcribe/transcripts/VUa2R5uoD6w.md` exists, contains speaker headings and text. `VUa2R5uoD6w` is "Luna Red Q&A (EN)", 15 minutes — the shortest useful multi-speaker item.

- [ ] **Step 6: Commit**

```bash
git add automation/transcribe/transcribe_cli.py automation/transcribe/tests/test_cli.py
git commit -m "feat(transcribe): resumable stage-based CLI orchestration"
```

---

## Task 9: Corpus run and quality review

**Files:**
- Modify: `automation/transcribe/README.md` (add the run playbook produced here)

**Interfaces:**
- Consumes: the complete CLI
- Produces: populated `output/transcribe/transcripts/`, a reviewed voiceprint library, and a recorded quality assessment

- [ ] **Step 1: Fetch all audio, paced, in one overnight pass**

Run: `automation/transcribe/.venv/bin/python -m automation.transcribe.transcribe_cli fetch`
Expected: 141 successes, 1 error (`IiPRvazELKs`, unstarted live event). At ~8 s mean spacing plus download time, budget roughly 1–2 hours. **If several consecutive videos fail with HTTP 403, stop the run** — that is throttling, not a data problem. Wait several hours and resume; the stage is resumable.

- [ ] **Step 2: Verify fetch results before spending compute**

Run: `automation/transcribe/.venv/bin/python -m automation.transcribe.transcribe_cli report`
Expected: `fetch done=141 error=1`. Investigate any other error before continuing — transcribing a truncated file wastes hours.

- [ ] **Step 3: Run ASR across the corpus**

Run: `automation/transcribe/.venv/bin/python -m automation.transcribe.transcribe_cli asr`
Expected: ~13.6 h at the measured 4.1× realtime. Run overnight. Progress is in `output/transcribe/run.log`.

- [ ] **Step 4: Run diarization across the corpus**

Run: `automation/transcribe/.venv/bin/python -m automation.transcribe.transcribe_cli diarize`
Expected: duration per the throughput recorded in Task 5 Step 5. Run separately from ASR so a failure in one does not lose the other.

- [ ] **Step 5: Enrol speakers from the highest-value recordings**

Pick 10–15 videos whose descriptions name the participants (109 of 142 rows have descriptions). For each, open the transcript, identify which `SPEAKER_xx` is whom by reading their first substantial turn, then enrol:

```python
# run inside: automation/transcribe/.venv/bin/python
import json
from automation.transcribe import enroll
from automation.transcribe.diarize import WORK_DIR

vid = "bmN7Ru0WOM0"
diar = json.loads((WORK_DIR / f"{vid}.diar.json").read_text())
prints = enroll.load_voiceprints()
enroll.add_voiceprint(prints, "Victor Vorski", diar["embeddings"]["SPEAKER_00"])
enroll.save_voiceprints(prints)
```

Enrol the same person from more than one recording where possible — `add_voiceprint` averages repeat enrolments, which makes matching materially more robust across differing microphones and room acoustics.

- [ ] **Step 6: Merge, applying identification**

Run: `automation/transcribe/.venv/bin/python -m automation.transcribe.transcribe_cli merge`
Expected: every fetched video gains `.json` and `.md` transcripts. The manifest records `identified` and `match_scores` per video.

- [ ] **Step 7: Assess quality honestly on the hardest case**

Open `output/transcribe/transcripts/bmN7Ru0WOM0.md` — "Questioning Regeneration – Ecosystem Weaving & Mapping", 80 minutes, whose description names **13 participants**. Check:

- How many speakers did diarization find versus 13 named?
- Do turn boundaries land at real speaker changes, or mid-sentence?
- Are short interjections attributed to the wrong person?

Record the answer in the README. **Expect meaningful errors here.** Diarization accuracy degrades sharply as speaker count rises and with overlapping speech; a 13-way panel with cross-talk is the worst case for any engine. A two-person interview should be near-perfect. If the large panels prove unusable, the honest options are to accept content-only search for those files, or to hand-correct them — not to assume a different engine would fix it.

- [ ] **Step 8: Commit the playbook**

```bash
git add automation/transcribe/README.md
git commit -m "docs(transcribe): corpus run playbook and measured quality assessment"
```

---

## Open Questions

1. **`HF_TOKEN` is not yet in `.env`.** Tasks 5 onward are blocked until a human completes the HuggingFace gating steps in Task 1 Step 7. Nothing in this plan can work around it.
2. **Diarization throughput is unmeasured.** ASR is measured (4.1× realtime); diarization is not. Task 5 Step 5 produces that number, and it determines whether the corpus run is one night or three.
3. **YouTube throttling is active as of 2026-08-14.** Task 3's pacing is designed to avoid a repeat, but the current block may need to expire before Task 9 Step 1 succeeds.
4. **`torchcodec` cannot load** — it links `libavutil.56` (ffmpeg 6) and the installed ffmpeg is newer. ASR falls back cleanly. If diarization fails on audio loading, `brew install ffmpeg@6` and prepend it to `PATH` for the run.
5. **Speaker naming is inherently manual at the start.** No engine identifies people. Task 7 makes one manual labelling effort scale across the corpus, but that first effort is unavoidable.
