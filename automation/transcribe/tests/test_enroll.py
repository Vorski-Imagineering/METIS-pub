import math

from automation.transcribe.enroll import cosine, match_speaker, add_voiceprint, relabel


def test_cosine_identical_vectors_is_one():
    assert math.isclose(cosine([1.0, 0.0, 0.0], [1.0, 0.0, 0.0]), 1.0, rel_tol=1e-6)


def test_cosine_orthogonal_vectors_is_zero():
    assert math.isclose(cosine([1.0, 0.0], [0.0, 1.0]), 0.0, abs_tol=1e-6)


def test_match_speaker_returns_best_match_above_threshold():
    prints = {"Victor": [1.0, 0.0], "Audrey": [0.0, 1.0]}
    name, score = match_speaker([0.99, 0.14], prints, threshold=0.65)
    assert name == "Victor" and score > 0.9


def test_match_speaker_returns_none_below_threshold():
    prints = {"Victor": [1.0, 0.0]}
    name, _score = match_speaker([0.0, 1.0], prints, threshold=0.65)
    assert name is None


def test_add_voiceprint_averages_repeat_enrolments():
    prints = {}
    add_voiceprint(prints, "Victor", [1.0, 0.0])
    add_voiceprint(prints, "Victor", [0.0, 1.0])
    assert prints["Victor"] == [0.5, 0.5]


def test_relabel_renames_only_mapped_speakers():
    turns = [{"speaker": "SPEAKER_00", "text": "a"}, {"speaker": "SPEAKER_01", "text": "b"}]
    out = relabel(turns, {"SPEAKER_00": "Victor"})
    assert [t["speaker"] for t in out] == ["Victor", "SPEAKER_01"]
