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
    entry = {"title": "Test Talk", "url": "https://youtu.be/abc",
             "published": "2024-01-24", "video_id": "abc"}
    turns = [{"speaker": "Victor", "start": 65.0, "end": 70.0, "text": "hello there"}]
    md = to_markdown(entry, turns)
    assert "# Test Talk" in md
    assert "https://youtu.be/abc" in md
    assert "**Victor**" in md
    assert "[01:05]" in md
    assert "hello there" in md
