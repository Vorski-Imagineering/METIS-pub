from automation.transcribe.gcp_stt import segments_to_pipeline_shape, Segment


def test_segments_become_turns_with_speaker_labels():
    segs = [
        Segment(text="hello there", offset_ms=0, speaker_tag=1),
        Segment(text="hi back", offset_ms=10_000, speaker_tag=2),
    ]
    words, turns = segments_to_pipeline_shape(segs, duration_s=20.0)
    assert [t["speaker"] for t in turns] == ["SPEAKER_01", "SPEAKER_02"]
    assert turns[0]["start"] == 0.0 and turns[0]["end"] == 10.0
    assert turns[1]["start"] == 10.0 and turns[1]["end"] == 20.0


def test_words_are_distributed_across_each_segment():
    segs = [Segment(text="one two three four", offset_ms=0, speaker_tag=1)]
    words, _turns = segments_to_pipeline_shape(segs, duration_s=4.0)
    assert [w["word"] for w in words] == ["one", "two", "three", "four"]
    assert words[0]["start"] == 0.0
    assert words[-1]["end"] == 4.0
    starts = [w["start"] for w in words]
    assert starts == sorted(starts), "word times must be monotonic"


def test_words_land_inside_their_own_turn():
    """merge.assign_speakers matches a word to a turn by midpoint, so every word
    must fall within the turn it came from or attribution silently shifts."""
    segs = [
        Segment(text="alpha beta", offset_ms=0, speaker_tag=1),
        Segment(text="gamma delta", offset_ms=6_000, speaker_tag=2),
    ]
    words, turns = segments_to_pipeline_shape(segs, duration_s=12.0)
    for w in words:
        mid = (w["start"] + w["end"]) / 2
        owner = next(t for t in turns if t["start"] <= mid <= t["end"])
        expected = "SPEAKER_01" if w["word"] in ("alpha", "beta") else "SPEAKER_02"
        assert owner["speaker"] == expected


def test_empty_segments_yield_empty_output():
    assert segments_to_pipeline_shape([], duration_s=10.0) == ([], [])


def test_segment_with_blank_text_is_skipped():
    segs = [Segment(text="   ", offset_ms=0, speaker_tag=1),
            Segment(text="real words", offset_ms=5_000, speaker_tag=2)]
    words, turns = segments_to_pipeline_shape(segs, duration_s=10.0)
    assert [w["word"] for w in words] == ["real", "words"]
    assert len(turns) == 1 and turns[0]["speaker"] == "SPEAKER_02"
