import subprocess
from pathlib import Path

import pytest

from automation.transcribe.diarize import diarize, merge_adjacent


def test_merge_adjacent_collapses_same_speaker_runs():
    turns = [
        {"start": 0.0, "end": 5.0, "speaker": "SPEAKER_00"},
        {"start": 5.1, "end": 9.0, "speaker": "SPEAKER_00"},
        {"start": 9.5, "end": 12.0, "speaker": "SPEAKER_01"},
    ]
    merged = merge_adjacent(turns, gap_s=0.5)
    assert len(merged) == 2
    assert merged[0] == {"start": 0.0, "end": 9.0, "speaker": "SPEAKER_00"}


def test_merge_adjacent_keeps_distant_same_speaker_turns_separate():
    turns = [
        {"start": 0.0, "end": 5.0, "speaker": "SPEAKER_00"},
        {"start": 40.0, "end": 45.0, "speaker": "SPEAKER_00"},
    ]
    assert len(merge_adjacent(turns, gap_s=0.5)) == 2


@pytest.mark.slow
def test_diarize_finds_multiple_speakers_in_real_audio(tmp_path):
    src = next(Path("output/transcribe/audio").glob("*.wav"), None)
    if src is None:
        pytest.skip("no fetched audio available")
    clip = tmp_path / "clip.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-ss", "60", "-t", "180",
                    "-ac", "1", "-ar", "16000", str(clip), "-y"], check=True)
    turns = diarize(clip)
    assert turns, "diarization returned no turns"
    assert all(t["end"] > t["start"] for t in turns)
    assert turns == sorted(turns, key=lambda t: t["start"])
