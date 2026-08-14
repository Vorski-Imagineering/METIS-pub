# Corpus Transcription & Diarization

Speaker-attributed transcripts for the `For Corpus` tab of the
`TheGatheringEarth_YouTube_Videos` sheet (142 videos, ~55.9 hours).

Pipeline: **fetch → ASR → align → diarize → merge → identify**. Every stage is
resumable and keyed by YouTube video ID in `output/transcribe/manifest.json`.

Plan and rationale: `specs/transcribe-diarize.md`.

## One-time setup

1. Create the venv and install dependencies:

   ```bash
   /opt/homebrew/bin/python3.12 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

   Python 3.12 specifically — the system default (3.14) is not supported by the
   torch/CTranslate2 stack.

2. Create a free HuggingFace account.

3. While logged in, open each model page and click **Accept**:
   - https://huggingface.co/pyannote/speaker-diarization-3.1
   - https://huggingface.co/pyannote/segmentation-3.0

   These are gated — the authors collect name, company and intended use.
   Acceptance is free and instant. Both are required: the pipeline loads
   `speaker-diarization-3.1`, which internally pulls `segmentation-3.0`, so
   accepting only one still fails at runtime.

4. Create a **Read** token at https://huggingface.co/settings/tokens

5. Add it to the repo `.env`:

   ```
   HF_TOKEN=hf_...
   ```

6. Verify — all checks should read OK:

   ```bash
   .venv/bin/python -m automation.transcribe.preflight
   ```

The token authorises a one-time weight download (~100 MB, cached in
`~/.cache/huggingface`). No audio is ever uploaded; all inference is local.

## Usage

Run from the repository root:

```bash
PY=automation/transcribe/.venv/bin/python

$PY -m automation.transcribe.transcribe_cli manifest          # sync from the sheet
$PY -m automation.transcribe.transcribe_cli fetch             # paced audio download
$PY -m automation.transcribe.transcribe_cli asr               # transcription + alignment
$PY -m automation.transcribe.transcribe_cli diarize           # speaker segmentation
$PY -m automation.transcribe.transcribe_cli merge             # write transcripts
$PY -m automation.transcribe.transcribe_cli report            # per-stage status

$PY -m automation.transcribe.transcribe_cli run --only VUa2R5uoD6w   # one video, all stages
```

Flags: `--only <id,id>`, `--limit N`, `--no-retry-errors`.

Outputs land in `output/transcribe/` (gitignored):

| Path | Contents |
|---|---|
| `manifest.json` | Per-video metadata and stage status |
| `audio/<id>.wav` | 16 kHz mono source audio |
| `work/<id>.asr.json` | Word-level transcript with timings |
| `work/<id>.diar.json` | Speaker turns and voice embeddings |
| `transcripts/<id>.{json,md}` | Final speaker-attributed transcript |
| `voiceprints.json` | Enrolled speaker name → embedding |
| `run.log` | Append-only progress log |

## Tests

```bash
automation/transcribe/.venv/bin/pytest              # fast unit tests
automation/transcribe/.venv/bin/pytest -m slow      # model-loading integration tests
```

## Operational notes

**Pace YouTube requests.** On 2026-08-14 a burst of 142 back-to-back metadata
probes got this IP throttled — media requests returned HTTP 403 and the web
client reported "only images are available". The fetch stage inserts an
exponentially-distributed delay between videos and must never be parallelised.
If several consecutive fetches fail with 403, stop and resume hours later.

**An empty result is a failure, not a success.** A truncated download or a
skipped video can otherwise look like it worked. `fetch` verifies each file's
duration against the source and deletes mismatches rather than passing a
partial file downstream.

**Throughput** (measured on M4, 10 cores, CPU int8):

| Model | Speed | Full corpus |
|---|---|---|
| `large-v3` | 2.1x realtime | ~27 h |
| `large-v3-turbo` (in use) | 4.1x realtime | ~13.6 h |

**`torchcodec` cannot load** — it links `libavutil.56` (ffmpeg 6) and the
installed ffmpeg is 8.x. WhisperX falls back cleanly and ASR is unaffected. If
diarization fails while loading audio, install `ffmpeg@6` and put it first on
`PATH` for the run.

**Speaker names require human enrolment.** Diarization returns `SPEAKER_00`,
never a name — no engine identifies people. See Task 7 and Task 9 Step 5 of the
plan for enrolling voiceprints once and matching them across the corpus.

**Never run two stages at once.** Each stage loads the manifest, mutates its own
copy, and writes the whole file back. Two concurrent stages will silently
discard each other's progress. Run them in sequence.

**The hosted path returns no speaker embeddings**, so `enroll.py` cannot match
voices across files from hosted results. Naming those requires pyannoteAI's
`POST /v1/voiceprint` and `POST /v1/identify` (max 50 voiceprints per request,
EUR 0.015 each). Note `/v1/identify` does diarization + names but *not*
transcription, so it runs alongside the diarize result and is matched by time
overlap — it does not replace it.
