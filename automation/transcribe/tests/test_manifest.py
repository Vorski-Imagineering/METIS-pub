from automation.transcribe.manifest import parse_video_id, build_entries, mark


def test_parse_video_id_handles_all_url_forms():
    assert parse_video_id("https://www.youtube.com/watch?v=D2LfQm6vblE") == "D2LfQm6vblE"
    assert parse_video_id("https://youtu.be/D2LfQm6vblE") == "D2LfQm6vblE"
    assert parse_video_id("https://www.youtube.com/live/D2LfQm6vblE") == "D2LfQm6vblE"
    assert parse_video_id("https://www.youtube.com/watch?v=D2LfQm6vblE&t=42s") == "D2LfQm6vblE"
    assert parse_video_id("not a url") is None


def test_build_entries_keys_by_video_id_and_keeps_metadata():
    rows = [
        ["7", "", "Questioning Regeneration",
         "https://www.youtube.com/watch?v=bmN7Ru0WOM0", "2024-01-24", "desc"],
        ["8", "", "Info Session",
         "https://www.youtube.com/watch?v=MLiJqIhH4S8", "2024-01-26", ""],
    ]
    entries = build_entries(rows)
    assert set(entries) == {"bmN7Ru0WOM0", "MLiJqIhH4S8"}
    e = entries["bmN7Ru0WOM0"]
    assert e["title"] == "Questioning Regeneration"
    assert e["published"] == "2024-01-24"
    assert e["stages"] == {"fetch": "pending", "asr": "pending",
                           "diarize": "pending", "merge": "pending"}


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
