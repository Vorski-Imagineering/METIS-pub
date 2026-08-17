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


def test_consecutive_403_counts_only_trailing_failures():
    from automation.transcribe.transcribe_cli import _consecutive_403
    entries = {
        "a": {"errors": {"fetch": "HTTP Error 403: Forbidden"}},
        "b": {"errors": {}},
        "c": {"errors": {"fetch": "HTTP Error 403: Forbidden"}},
        "d": {"errors": {"fetch": "HTTP Error 403: Forbidden"}},
    }
    assert _consecutive_403(entries, ["a", "b", "c", "d"]) == 2
    assert _consecutive_403(entries, ["a", "b"]) == 0
    assert _consecutive_403(entries, ["a"]) == 1


def test_load_stage_output_accepts_asr_without_diarization(tmp_path, monkeypatch):
    """When the hosted path is unaffordable and no HF_TOKEN exists for local
    diarization, plain ASR still yields usable text — unlabelled, not missing."""
    import json
    from automation.transcribe import transcribe_cli as C

    monkeypatch.setattr(C.pyannote_api, "WORK_DIR", tmp_path)
    monkeypatch.setattr(C.asr, "WORK_DIR", tmp_path)
    monkeypatch.setattr(C.diarize, "WORK_DIR", tmp_path)
    (tmp_path / "vid.asr.json").write_text(json.dumps(
        {"words": [{"word": "hi", "start": 0.0, "end": 0.4, "score": 1.0}]}))

    loaded = C._load_stage_output("vid")
    assert loaded is not None, "ASR-only output must be usable"
    words, turns, embeddings = loaded
    assert len(words) == 1
    assert turns == [], "no diarization means no speaker turns"
    assert embeddings == {}


def test_load_stage_output_returns_none_when_nothing_exists(tmp_path, monkeypatch):
    from automation.transcribe import transcribe_cli as C
    monkeypatch.setattr(C.pyannote_api, "WORK_DIR", tmp_path)
    monkeypatch.setattr(C.asr, "WORK_DIR", tmp_path)
    monkeypatch.setattr(C.diarize, "WORK_DIR", tmp_path)
    assert C._load_stage_output("nothing") is None
