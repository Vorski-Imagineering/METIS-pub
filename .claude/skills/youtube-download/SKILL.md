---
name: youtube-download
description: >
  Use when getting audio, video, or transcript text out of a YouTube URL — including
  bulk-fetching Coherence conversation recordings and uploading them to METIS. Trigger on:
  "download this video", "get the audio/mp3", "grab the transcript of this YouTube video",
  "upload conversation audio to METIS", "backfill audio for conversations ...", or any
  request naming a youtube.com / youtu.be URL and asking for its media or text.
---

# YouTube Download

Getting media or text out of YouTube. The default tool is local `yt-dlp`; the Apify
`streamers/youtube-video-downloader` actor is a paid fallback that has failed repeatedly.

## Pick the source first

The wrong source costs money or produces worse data. Check in this order:

| You want | Use | Cost |
|---|---|---|
| Transcript of a **Coherence conversation** | METIS `GET /api/coherence/conversations/{id}/transcript` | free |
| Captions of any other video | `yt-dlp --write-auto-subs` | free |
| Audio / video file | `yt-dlp` (below) | free |
| Speech-to-text where no captions exist | Apify actor with `transcriptionAndSubtitle` | $0.048/min |

METIS transcripts carry speaker attribution and timestamps that a YouTube caption track
does not. For a Coherence video, always check METIS before transcribing anything — read
the `coherence` skill.

## Requirements

`yt-dlp` and `ffmpeg` (`brew install yt-dlp ffmpeg`). `ffmpeg` is required for `-x`
audio extraction. `mkdir` is shadowed in this user's shell — use `/bin/mkdir`.

## Commands

```bash
# Probe first — free, and confirms the video exists before any download
yt-dlp --skip-download --print "%(id)s | %(duration)s s | %(title)s" "$URL"

# Audio as mp3
yt-dlp -x --audio-format mp3 --no-playlist -o "%(id)s_%(title)s.%(ext)s" "$URL"

# Existing captions, no audio download, as SRT
yt-dlp --skip-download --write-auto-subs --sub-lang en --convert-subs srt "$URL"
```

Auto-captions come back as a **rolling** transcript: each line repeats the previous one,
often on a 10ms cue, so a 73-minute video yields ~273KB of heavily duplicated text.
Deduplicate consecutive identical lines before using it, and expect no speaker labels.

## Always verify duration after download

A truncated download looks like a complete one. Compare against the probe:

```bash
ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 file.mp3
```

More than ~30s of drift means an incomplete file. Do not upload it anywhere.

## Bulk: conversations to METIS

`coherence_audio_to_metis.py` in this directory fetches audio per conversation and POSTs
it to `/api/coherence/conversations/{id}/audio` (multipart, expects 201). It probes,
verifies duration, logs to JSONL, and skips conversations its log already records as
uploaded, so an interrupted run resumes safely.

```bash
METIS_TOKEN=... python3 coherence_audio_to_metis.py --dry-run --only 89
METIS_TOKEN=... python3 coherence_audio_to_metis.py
```

Edit `CONV_URLS` for a different batch. **Read METIS's current state before running it** —
re-posting audio to a conversation that already has some is a write you cannot preview.

## Apify fallback

Only when local `yt-dlp` is blocked (IP-level throttling) and rotating proxies would help.
Actor `streamers/youtube-video-downloader`, ~$0.006/MB. Working input:

```json
{"videos":[{"url":"..."}],"preferredQuality":"360p","preferredFormat":"mp3",
 "storeInKVStore":false,"filenameTemplateParts":["title"]}
```

`storeInKVStore:false` is correct — with no cloud creds the actor logs "No upload
destination configured" and writes to the key-value store anyway. **Files there expire in
~3 days**; download immediately.

**The actor reports `SUCCEEDED` when it has failed.** Empty dataset, exit code 0, no
error status. Treat an empty dataset as failure and read the log to learn why:

```
GET http://api.apify.internal:3333/v2/actor-runs/{runId}/log
```

Observed failure modes: `Video unavailable` (bad ID) and `Failed to get the file size and
determine if it would exceed the run's maximum cost, skipping download` (a cost-guard
added after build 0.0.66; broken across 0.0.71 and 0.0.72). Old builds are pruned, so
pinning a known-good build is not available.

## Common mistakes

| Mistake | Consequence |
|---|---|
| Reading a video ID off a screenshot | `I` and `l` are identical in most UI fonts — a wrong ID fails as "Video unavailable". Ask for the URL as text |
| Trusting `SUCCEEDED` from Apify | Silent empty output. Check dataset item count |
| Transcribing a Coherence video via Apify | Pays $3/hour for worse data than METIS gives free |
| Skipping the duration check | Truncated audio uploaded as if complete |
| Leaving a download in Apify storage | Gone in ~3 days |
