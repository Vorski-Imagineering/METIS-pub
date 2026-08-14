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
