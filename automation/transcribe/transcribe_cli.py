"""Stage-based CLI. Every stage is resumable: completed work is skipped."""
import argparse
import json
import pathlib
import sys
import time

from . import asr, diarize, enroll, export_txt, fetch, gcp_stt, merge, naming, pyannote_api
from .manifest import load_manifest, mark, save_manifest, sync_from_sheet
from .preflight import OUTPUT_ROOT

# Stages that walk every transcript on disk rather than manifest stage state.
_ALL_TRANSCRIPT_STAGES = {"evidence", "names", "export"}
_NAMES_INPUT = None
_EVIDENCE_LIMIT = None


def select_targets(entries, stage, only=None, limit=None, retry_errors=True):
    """Video IDs still needing `stage`. 'done' is always skipped."""
    done_states = {"done"} if retry_errors else {"done", "error"}
    ids = [vid for vid, e in entries.items() if e["stages"].get(stage) not in done_states]
    if only:
        wanted = set(only)
        ids = [v for v in ids if v in wanted]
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
                # Never leave a truncated file for the transcriber to consume.
                path.unlink(missing_ok=True)
                mark(entries, vid, "fetch", "error", error=vdetail, duration_s=duration)
            else:
                mark(entries, vid, "fetch", "done", duration_s=duration)
            _log(f"[{i}/{len(targets)}] {vid} fetch {'ok' if ok else 'FAILED'} {vdetail}")
        except Exception as exc:  # noqa: BLE001 - one bad video must not end the run
            mark(entries, vid, "fetch", "error", error=exc)
            _log(f"[{i}/{len(targets)}] {vid} fetch ERROR: {exc}")
        save_manifest(entries)

        # Stop on sustained throttling rather than hardening the block. Consecutive
        # 403s mean the rate limiter has us; pressing on makes it worse.
        if _consecutive_403(entries, targets[:i]) >= 5:
            _log("ABORTING: 5 consecutive HTTP 403s — throttled. Resume in a few hours.")
            return

        if fetch.is_burst_boundary(i):
            secs = fetch.burst_break()
            _log(f"burst break after {i} videos: slept {secs / 60:.1f} min")
        else:
            fetch.human_delay()


def _consecutive_403(entries, done_ids):
    """Count trailing consecutive 403 failures among the videos already attempted."""
    streak = 0
    for vid in reversed(done_ids):
        if "403" in entries[vid]["errors"].get("fetch", ""):
            streak += 1
        else:
            break
    return streak


def cmd_asr(entries, targets):
    for i, vid in enumerate(targets, 1):
        audio = fetch.AUDIO_DIR / f"{vid}.wav"
        if not audio.exists():
            mark(entries, vid, "asr", "error", error="audio missing; run fetch first")
            save_manifest(entries)
            continue
        t0 = time.time()
        try:
            asr.transcribe_to_file(vid, audio)
            mark(entries, vid, "asr", "done")
            _log(f"[{i}/{len(targets)}] {vid} asr done in {time.time() - t0:.0f}s")
        except Exception as exc:  # noqa: BLE001
            mark(entries, vid, "asr", "error", error=exc)
            _log(f"[{i}/{len(targets)}] {vid} asr ERROR: {exc}")
        save_manifest(entries)


def cmd_diarize(entries, targets):
    for i, vid in enumerate(targets, 1):
        audio = fetch.AUDIO_DIR / f"{vid}.wav"
        if not audio.exists():
            mark(entries, vid, "diarize", "error", error="audio missing; run fetch first")
            save_manifest(entries)
            continue
        t0 = time.time()
        try:
            diarize.diarize_to_file(vid, audio)
            mark(entries, vid, "diarize", "done")
            _log(f"[{i}/{len(targets)}] {vid} diarize done in {time.time() - t0:.0f}s")
        except Exception as exc:  # noqa: BLE001
            mark(entries, vid, "diarize", "error", error=exc)
            _log(f"[{i}/{len(targets)}] {vid} diarize ERROR: {exc}")
        save_manifest(entries)


def cmd_remote(entries, targets):
    """Hosted pyannoteAI path: one call replaces local asr + diarize."""
    for i, vid in enumerate(targets, 1):
        audio = fetch.AUDIO_DIR / f"{vid}.wav"
        if not audio.exists():
            mark(entries, vid, "remote", "error", error="audio missing; run fetch first")
            save_manifest(entries)
            continue
        t0 = time.time()
        try:
            pyannote_api.process_to_file(vid, audio)
            mark(entries, vid, "remote", "done")
            _log(f"[{i}/{len(targets)}] {vid} remote done in {time.time() - t0:.0f}s")
        except Exception as exc:  # noqa: BLE001
            mark(entries, vid, "remote", "error", error=exc)
            _log(f"[{i}/{len(targets)}] {vid} remote ERROR: {exc}")
        save_manifest(entries)


def cmd_gcp(entries, targets):
    """Google Cloud chirp_3 with diarization — third path, used when the hosted
    quota is spent and local diarization has no HF_TOKEN."""
    for i, vid in enumerate(targets, 1):
        audio = fetch.AUDIO_DIR / f"{vid}.wav"
        if not audio.exists():
            mark(entries, vid, "gcp", "error", error="audio missing; run fetch first")
            save_manifest(entries)
            continue
        t0 = time.time()
        try:
            gcp_stt.transcribe_to_file(vid, audio)
            mark(entries, vid, "gcp", "done")
            _log(f"[{i}/{len(targets)}] {vid} gcp done in {time.time() - t0:.0f}s")
        except Exception as exc:  # noqa: BLE001
            mark(entries, vid, "gcp", "error", error=exc)
            _log(f"[{i}/{len(targets)}] {vid} gcp ERROR: {exc}")
        save_manifest(entries)


def _load_stage_output(vid):
    """Prefer the hosted result; fall back to local asr + diarize.

    Returns (words, turns, embeddings) or None when neither is available.
    """
    papi = pyannote_api.WORK_DIR / f"{vid}.papi.json"
    if papi.exists():
        output = json.loads(papi.read_text())["output"]
        words, turns = pyannote_api.to_pipeline_shape(output)
        return words, turns, {}  # hosted path returns no embeddings
    gcp_path = gcp_stt.WORK_DIR / f"{vid}.gcp.json"
    if gcp_path.exists():
        d = json.loads(gcp_path.read_text())
        return d["words"], d["turns"], {}
    asr_path = asr.WORK_DIR / f"{vid}.asr.json"
    diar_path = diarize.WORK_DIR / f"{vid}.diar.json"
    if not asr_path.exists():
        return None
    words = json.loads(asr_path.read_text())["words"]
    if diar_path.exists():
        diar = json.loads(diar_path.read_text())
        return words, diar["turns"], diar.get("embeddings", {})
    # ASR without diarization: text is still worth having. Every word gets
    # UNKNOWN rather than a wrong name, and re-running `diarize` later upgrades
    # the transcript in place.
    return words, [], {}


def cmd_merge(entries, targets):
    for vid in targets:
        loaded = _load_stage_output(vid)
        if loaded is None:
            mark(entries, vid, "merge", "error",
                 error="no transcript source: run `remote`, or `asr` + `diarize`")
            save_manifest(entries)
            continue
        words, raw_turns, embeddings = loaded
        mapping, scores = enroll.identify_file(embeddings)
        turns = enroll.relabel(raw_turns, mapping)
        merge.write_outputs(entries[vid], words, turns)
        mark(entries, vid, "merge", "done", identified=mapping, match_scores=scores)
        _log(f"{vid} merged; {len(set(t['speaker'] for t in turns))} speakers, {len(mapping)} named")
        save_manifest(entries)


def cmd_report(entries, _targets):
    from collections import Counter
    for stage in ("fetch", "remote", "gcp", "asr", "diarize", "merge"):
        counts = Counter(e["stages"].get(stage, "pending") for e in entries.values())
        print(f"{stage:<9} " + "  ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    errored = [(v, e["errors"]) for v, e in entries.items() if e["errors"]]
    print(f"\nentries with errors: {len(errored)}")
    for vid, errs in errored[:20]:
        print(f"  {vid}: {errs}")



def cmd_evidence(entries, targets):
    """Print naming evidence packets for review by a language model.

    Speaker naming is the one stage with no deterministic implementation, so it
    runs as a human/LLM read of these packets followed by `names`. Videos whose
    speakers are already resolved are skipped so a long corpus can be worked
    through in batches.
    """
    shown = 0
    for vid in targets:
        if _EVIDENCE_LIMIT and shown >= _EVIDENCE_LIMIT:
            break
        src = merge.TRANSCRIPT_DIR / f"{vid}.json"
        # A file with no names is a deliberate 'nothing to go on' verdict, so it
        # counts as resolved and stops reappearing in every batch.
        if not src.exists() or naming.names_path(vid).exists():
            continue
        turns = json.loads(src.read_text()).get("turns", [])
        if not turns:
            continue
        print("=" * 78)
        print(naming.build_evidence(entries[vid], turns))
        print()
        shown += 1
    print(f"# {shown} packet(s)", file=sys.stderr)


def cmd_names(entries, _targets):
    """Load resolved names from a JSON file: {video_id: {label: name}}."""
    path = _NAMES_INPUT
    data = json.loads(pathlib.Path(path).read_text())
    for vid, mapping in data.items():
        if vid not in entries:
            _log(f"skipping unknown video {vid}")
            continue
        naming.save_names(vid, mapping)
    _log(f"stored names for {len(data)} video(s)")


def cmd_export(entries, targets):
    wanted = [entries[v] for v in targets if v in entries]
    written = export_txt.export_all(wanted)
    unresolved = sum(1 for e in wanted if not naming.load_names(e["video_id"]))
    _log(f"exported {len(written)} .txt file(s) to {export_txt.EXPORT_DIR}"
         f"; {unresolved} still unnamed")


COMMANDS = {"fetch": cmd_fetch, "remote": cmd_remote, "gcp": cmd_gcp, "asr": cmd_asr,
            "diarize": cmd_diarize, "merge": cmd_merge, "report": cmd_report,
            "evidence": cmd_evidence, "names": cmd_names, "export": cmd_export}


def main(argv=None):
    p = argparse.ArgumentParser(description="Corpus transcription pipeline")
    p.add_argument("command", choices=["manifest", *COMMANDS, "run"])
    p.add_argument("--only", help="comma-separated video IDs")
    p.add_argument("--limit", type=int)
    p.add_argument("--no-retry-errors", action="store_true")
    p.add_argument("--names-file", help="JSON of {video_id: {label: name}} for `names`")
    args = p.parse_args(argv)
    global _NAMES_INPUT
    _NAMES_INPUT = args.names_file
    global _EVIDENCE_LIMIT
    _EVIDENCE_LIMIT = args.limit

    if args.command == "manifest":
        entries = sync_from_sheet()
        print(f"{len(entries)} entries in manifest")
        return 0

    entries = load_manifest()
    if not entries:
        print("manifest empty — run `manifest` first", file=sys.stderr)
        return 1
    only = args.only.split(",") if args.only else None

    stages = ["fetch", "remote", "merge"] if args.command == "run" else [args.command]
    for stage in stages:
        if stage == "report":
            cmd_report(entries, None)
            continue
        if stage in _ALL_TRANSCRIPT_STAGES:
            targets = [v for v in entries if not only or v in set(only)]
            if stage != "evidence":
                targets = targets[:args.limit or None]
        else:
            targets = select_targets(entries, stage, only, args.limit,
                                     not args.no_retry_errors)
        _log(f"stage {stage}: {len(targets)} target(s)")
        COMMANDS[stage](entries, targets)
    save_manifest(entries)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
