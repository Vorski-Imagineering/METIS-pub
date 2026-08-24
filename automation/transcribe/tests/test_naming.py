import json

from automation.transcribe import naming


def _turns():
    return [
        {"speaker": "SPEAKER_00", "start": 0.0, "end": 10.0,
         "text": "welcome everyone i'm audrey and i will hand over to victor now"},
        {"speaker": "SPEAKER_01", "start": 10.0, "end": 40.0,
         "text": "thanks audrey the gathering of tribes is about connection"},
        {"speaker": "SPEAKER_00", "start": 40.0, "end": 45.0, "text": "great"},
    ]


def test_speaker_stats_orders_by_speaking_time():
    stats = naming.speaker_stats(_turns())
    assert [s["speaker"] for s in stats] == ["SPEAKER_01", "SPEAKER_00"]
    assert stats[0]["seconds"] == 30.0
    assert stats[1]["turns"] == 2


def test_cue_lines_record_who_speaks_next():
    cues = naming.cue_lines(_turns())
    handover = next(c for c in cues if "hand over" in c["text"])
    assert handover["next"] == "SPEAKER_01"


def test_cue_lines_respect_the_cap():
    turns = [{"speaker": "S", "start": i, "end": i + 1, "text": "i'm someone"}
             for i in range(50)]
    assert len(naming.cue_lines(turns, max_cues=5)) == 5


def test_build_evidence_includes_description_and_first_words():
    entry = {"video_id": "abc", "title": "Ep 1", "published": "2024-01-24",
             "description": "Panel with Nicole Reese and Steve Melville."}
    text = naming.build_evidence(entry, _turns())
    assert "Nicole Reese" in text
    assert "SPEAKER_01: thanks audrey" in text
    assert "-> next: SPEAKER_01" in text


def test_build_evidence_survives_a_missing_description():
    entry = {"video_id": "abc", "title": "Ep 1", "published": "2024-01-24"}
    assert "DESCRIPTION" not in naming.build_evidence(entry, _turns())


def test_save_and_load_round_trip_and_drop_blanks(tmp_path, monkeypatch):
    monkeypatch.setattr(naming, "NAMES_DIR", tmp_path)
    monkeypatch.setattr(naming, "names_path", lambda v: tmp_path / f"{v}.json")
    naming.save_names("abc", {"SPEAKER_00": "Audrey", "SPEAKER_01": ""})
    assert naming.load_names("abc") == {"SPEAKER_00": "Audrey"}
    assert json.loads((tmp_path / "abc.json").read_text())["video_id"] == "abc"


def test_load_names_is_empty_when_never_resolved(tmp_path, monkeypatch):
    monkeypatch.setattr(naming, "names_path", lambda v: tmp_path / f"{v}.json")
    assert naming.load_names("nope") == {}


def test_apply_names_falls_back_to_the_raw_label():
    named = naming.apply_names(_turns(), {"SPEAKER_00": "Audrey"})
    assert named[0]["speaker_name"] == "Audrey"
    assert named[1]["speaker_name"] == "SPEAKER_01"
    assert named[0]["text"] == _turns()[0]["text"]


def test_candidate_names_pulls_from_description_and_intros():
    entry = {"description": "A conversation with Barbara Lima and The Weave."}
    turns = [{"speaker": "S0", "start": 0, "end": 1, "text": "my name is Audrey"}]
    names = naming.candidate_names(entry, turns)
    assert {"Barbara", "Lima", "Audrey"} <= names
    assert "The" not in names and "Weave" in names


def test_name_mentions_counts_per_speaker_case_insensitively():
    turns = [{"speaker": "S0", "start": 0, "end": 1, "text": "thank you victor"},
             {"speaker": "S1", "start": 1, "end": 2, "text": "Victor here, hi Victor"}]
    counts = naming.name_mentions(turns, {"Victor"})
    assert counts["Victor"] == {"S1": 2, "S0": 1}


def test_name_mentions_skips_names_nobody_says():
    turns = [{"speaker": "S0", "start": 0, "end": 1, "text": "hello"}]
    assert naming.name_mentions(turns, {"Nobody"}) == {}


def test_build_evidence_shows_the_mention_table():
    entry = {"video_id": "a", "title": "t", "published": "2024-01-01",
             "description": "With Victor Vorski."}
    turns = [{"speaker": "S0", "start": 0, "end": 1, "text": "thank you Victor"},
             {"speaker": "S1", "start": 1, "end": 2, "text": "hello all"}]
    text = naming.build_evidence(entry, turns)
    assert "WHO SAYS EACH NAME" in text
    assert "Victor: S0x1" in text
