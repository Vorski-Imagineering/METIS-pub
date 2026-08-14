#!/usr/bin/env python3
"""Fetch Coherence conversation audio from YouTube and upload it to METIS.

Replaces the Apify `streamers/youtube-video-downloader` step of the original
July pipeline with a local yt-dlp call. Same METIS upload contract as before:
POST multipart to /api/coherence/conversations/{id}/audio, expecting 201.

Why the change: the Apify actor's cost-guard began failing every run with
"Failed to get the file size ... skipping download" while returning SUCCEEDED
and an empty dataset. Locally this is one command, costs nothing, and has no
3-day storage expiry.

Auth:
  METIS_TOKEN        bearer token, or
  METIS_LOGIN_JSON   path to a JSON file with a "token" key

Usage:
  python3 coherence_audio_to_metis.py --dry-run      # fetch audio only, no upload
  python3 coherence_audio_to_metis.py                # fetch + upload
  python3 coherence_audio_to_metis.py --only 89,90   # restrict to some conversations
"""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

METIS_URL = os.environ.get("METIS_URL", "https://app.the-gathering.earth")
WORK = Path(os.environ.get("AUDIO_WORK_DIR", Path(__file__).parent / "audio_work"))
LOG = WORK / "pipeline_log.jsonl"

# conversation id -> YouTube URL
CONV_URLS = {
    "89": "https://www.youtube.com/watch?v=51QKWNyCM_g",
    "90": "https://www.youtube.com/watch?v=gW2TmlGscQ4",
    "91": "https://www.youtube.com/watch?v=X8f7lGMCn6o",
    "92": "https://www.youtube.com/watch?v=J8RC5gfGJYQ",
    "93": "https://www.youtube.com/watch?v=EdvtmdEP_PQ",
    "94": "https://www.youtube.com/watch?v=APdKtnmy-5s",
    "95": "https://www.youtube.com/watch?v=_COO_o5TSyE",
    "96": "https://www.youtube.com/watch?v=9jGGh8kMmCM",
    "97": "https://www.youtube.com/watch?v=E89tbdZgb0o",
    "98": "https://www.youtube.com/watch?v=bPWjko-GTSk",
}


def log(event, **fields):
    record = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **fields}
    WORK.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps(record) + "\n")
    print(f"{record['t']} {event} {fields}", flush=True)


def already_uploaded():
    """Conversation ids that a previous run uploaded successfully — makes this resumable."""
    if not LOG.exists():
        return set()
    done = set()
    with LOG.open() as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("event") == "uploaded" and r.get("conv_id"):
                done.add(str(r["conv_id"]))
    return done


def metis_token():
    token = os.environ.get("METIS_TOKEN")
    if token:
        return token
    path = os.environ.get("METIS_LOGIN_JSON")
    if path and Path(path).exists():
        with open(path) as f:
            return json.load(f)["token"]
    sys.exit("No METIS credentials: set METIS_TOKEN or METIS_LOGIN_JSON")


def probe(url):
    """Return (duration_seconds, title) without downloading. Cheap availability check."""
    r = subprocess.run(
        ["yt-dlp", "--skip-download", "--print", "%(duration)s\t%(title)s", "--no-playlist", url],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        return None, r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "probe failed"
    duration, _, title = r.stdout.strip().partition("\t")
    return int(float(duration)), title


def fetch_audio(conv_id, url):
    """Download audio as mp3. Returns the path, or None on failure."""
    out_template = str(WORK / f"audio_{conv_id}.%(ext)s")
    r = subprocess.run(
        ["yt-dlp", "-x", "--audio-format", "mp3", "--no-playlist",
         "--no-progress", "-o", out_template, url],
        capture_output=True, text=True,
    )
    path = WORK / f"audio_{conv_id}.mp3"
    if r.returncode != 0 or not path.exists():
        log("fetch_failed", conv_id=conv_id, error=(r.stderr or "")[-400:])
        return None
    log("fetched", conv_id=conv_id, bytes=path.stat().st_size, path=str(path))
    return path


def verify(path, expected_duration):
    """Guard against truncated audio: ffprobe duration must match the source."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        return False, "ffprobe failed"
    actual = float(r.stdout.strip())
    if expected_duration and abs(actual - expected_duration) > 30:
        return False, f"duration mismatch: got {actual:.0f}s, expected {expected_duration}s"
    return True, f"{actual:.0f}s"


def upload(conv_id, path, token):
    """POST the mp3 to METIS. Returns True on 201."""
    result_path = WORK / f"metis_upload_{conv_id}.json"
    r = subprocess.run([
        "curl", "-s", "-o", str(result_path), "-w", "%{http_code}",
        "-X", "POST", f"{METIS_URL}/api/coherence/conversations/{conv_id}/audio",
        "-H", f"Authorization: Bearer {token}",
        "-F", f"audio=@{path};type=audio/mpeg",
    ], capture_output=True, text=True)
    code = r.stdout.strip()
    if code == "201":
        log("uploaded", conv_id=conv_id, status=code)
        return True
    body = result_path.read_text()[:500] if result_path.exists() else ""
    log("upload_failed", conv_id=conv_id, status=code, body=body)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="fetch audio but do not upload to METIS")
    ap.add_argument("--only", help="comma-separated conversation ids to process")
    ap.add_argument("--keep", action="store_true", help="keep local mp3 after a successful upload")
    args = ap.parse_args()

    WORK.mkdir(parents=True, exist_ok=True)
    targets = dict(CONV_URLS)
    if args.only:
        wanted = {c.strip() for c in args.only.split(",")}
        targets = {k: v for k, v in targets.items() if k in wanted}

    done_already = already_uploaded()
    if done_already and not args.dry_run:
        skipped = sorted(set(targets) & done_already)
        if skipped:
            log("skipping_already_uploaded", conv_ids=skipped)
            targets = {k: v for k, v in targets.items() if k not in done_already}

    token = None if args.dry_run else metis_token()
    done, failed = [], {}

    for conv_id, url in sorted(targets.items(), key=lambda kv: int(kv[0])):
        duration, title = probe(url)
        if duration is None:
            log("unavailable", conv_id=conv_id, url=url, error=title)
            failed[conv_id] = "unavailable"
            continue
        log("probed", conv_id=conv_id, duration_s=duration, title=title)

        path = fetch_audio(conv_id, url)
        if not path:
            failed[conv_id] = "fetch_failed"
            continue

        ok, detail = verify(path, duration)
        if not ok:
            log("verify_failed", conv_id=conv_id, detail=detail)
            failed[conv_id] = "verify_failed"
            continue

        if args.dry_run:
            log("dry_run_ok", conv_id=conv_id, detail=detail, path=str(path))
            done.append(conv_id)
            continue

        if upload(conv_id, path, token):
            done.append(conv_id)
            if not args.keep:
                path.unlink()
        else:
            failed[conv_id] = "upload_failed"

    log("finished", done=done, failed=failed)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
