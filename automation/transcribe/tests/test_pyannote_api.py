import pytest

from automation.transcribe.pyannote_api import (
    media_key, to_pipeline_shape, poll_job, JobFailed,
)


def test_media_key_is_namespaced_and_stable():
    assert media_key("bmN7Ru0WOM0") == "media://metis/bmN7Ru0WOM0.mp3"


def test_to_pipeline_shape_converts_diarization_and_words():
    output = {
        "diarization": [
            {"start": 0.0, "end": 5.0, "speaker": "SPEAKER_00"},
            {"start": 5.0, "end": 9.0, "speaker": "SPEAKER_01"},
        ],
        "wordLevelTranscription": [
            {"text": "hello", "start": 1.0, "end": 1.4, "speaker": "SPEAKER_00"},
            {"text": "there", "start": 6.0, "end": 6.4, "speaker": "SPEAKER_01"},
        ],
    }
    words, turns = to_pipeline_shape(output)
    assert turns == [
        {"start": 0.0, "end": 5.0, "speaker": "SPEAKER_00"},
        {"start": 5.0, "end": 9.0, "speaker": "SPEAKER_01"},
    ]
    assert words[0] == {"word": "hello", "start": 1.0, "end": 1.4, "score": 1.0}
    assert len(words) == 2


def test_to_pipeline_shape_drops_words_without_timing():
    output = {
        "diarization": [],
        "wordLevelTranscription": [
            {"text": "ok", "start": 1.0, "end": 1.2},
            {"text": "bad", "start": None, "end": None},
        ],
    }
    words, _turns = to_pipeline_shape(output)
    assert [w["word"] for w in words] == ["ok"]


def test_to_pipeline_shape_handles_missing_transcription():
    """Diarization-only jobs have no transcript; that must not crash the stage."""
    words, turns = to_pipeline_shape({"diarization": [{"start": 0, "end": 1, "speaker": "S"}]})
    assert words == []
    assert len(turns) == 1


def test_poll_job_returns_output_on_success():
    responses = iter([
        {"status": "running"},
        {"status": "running"},
        {"status": "succeeded", "output": {"diarization": []}},
    ])
    out = poll_job("job-1", getter=lambda _j: next(responses), interval=0, timeout=60)
    assert out == {"diarization": []}


def test_poll_job_raises_on_failed_status():
    with pytest.raises(JobFailed) as exc:
        poll_job("job-1", getter=lambda _j: {"status": "failed"}, interval=0, timeout=60)
    assert "failed" in str(exc.value)


def test_poll_job_raises_on_timeout():
    with pytest.raises(JobFailed) as exc:
        poll_job("job-1", getter=lambda _j: {"status": "running"}, interval=0, timeout=0)
    assert "timed out" in str(exc.value).lower()
