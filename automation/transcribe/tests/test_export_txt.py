import json

from automation.transcribe import export_txt


def test_safe_title_strips_path_separators():
    assert "/" not in export_txt.safe_title("Weaving / Mapping")
    assert export_txt.safe_title("A: B") == "A- B"


def test_safe_title_truncates_on_a_word_boundary():
    out = export_txt.safe_title("word " * 60)
    assert len(out) <= export_txt.MAX_TITLE + 3
    assert out.endswith("...")


def test_safe_title_never_returns_empty():
    assert export_txt.safe_title("...") == "untitled"
    assert export_txt.safe_title(None) == "untitled"


def test_base_name_leads_with_the_date():
    assert export_txt.base_name(
        {"published": "2024-01-24", "title": "Ep 1"}) == "2024-01-24 Ep 1"


def test_assign_filenames_only_disambiguates_real_clashes():
    entries = [
        {"video_id": "a", "published": "2024-01-24", "title": "Same"},
        {"video_id": "b", "published": "2024-01-24", "title": "Same"},
        {"video_id": "c", "published": "2024-02-01", "title": "Unique"},
    ]
    names = export_txt.assign_filenames(entries)
    assert names["c"] == "2024-02-01 Unique.txt"
    assert names["a"] == "2024-01-24 Same [a].txt"
    assert len(set(names.values())) == 3


def test_to_text_uses_resolved_names(tmp_path, monkeypatch):
    monkeypatch.setattr(export_txt, "load_names", lambda v: {"SPEAKER_00": "Audrey"})
    entry = {"video_id": "abc", "title": "Ep 1", "published": "2024-01-24",
             "url": "https://y/abc"}
    turns = [{"speaker": "SPEAKER_00", "start": 2.0, "end": 5.0, "text": "hello"},
             {"speaker": "SPEAKER_01", "start": 5.0, "end": 9.0, "text": "hi"}]
    text = export_txt.to_text(entry, turns)
    assert "Speakers:  Audrey, SPEAKER_01" in text
    assert "[00:02] Audrey" in text
    assert text.endswith("\n")


def test_export_all_skips_videos_with_no_transcript(tmp_path, monkeypatch):
    monkeypatch.setattr(export_txt, "TRANSCRIPT_DIR", tmp_path / "src")
    monkeypatch.setattr(export_txt, "EXPORT_DIR", tmp_path / "out")
    monkeypatch.setattr(export_txt, "load_names", lambda v: {})
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.json").write_text(json.dumps(
        {"turns": [{"speaker": "S0", "start": 0, "end": 1, "text": "hi"}]}))
    entries = [{"video_id": "a", "published": "2024-01-24", "title": "Ep 1",
                "url": "u"},
               {"video_id": "missing", "published": "2024-01-25", "title": "Ep 2",
                "url": "u"}]
    written = export_txt.export_all(entries)
    assert [p.name for p in written] == ["2024-01-24 Ep 1.txt"]
