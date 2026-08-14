import subprocess
from pathlib import Path

import pytest

from automation.transcribe.asr import transcribe


@pytest.fixture(scope="module")
def short_wav(tmp_path_factory):
    """30 seconds of real speech, taken from any already-fetched corpus audio."""
    src = next(Path("output/transcribe/audio").glob("*.wav"), None)
    if src is None:
        pytest.skip("no fetched audio available; run the fetch stage first")
    out = tmp_path_factory.mktemp("asr") / "short.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-ss", "60", "-t", "30",
                    "-ac", "1", "-ar", "16000", str(out), "-y"], check=True)
    return out


@pytest.mark.slow
def test_transcribe_returns_word_level_timestamps(short_wav):
    result = transcribe(short_wav)
    assert result["language"] == "en"
    words = result["words"]
    assert len(words) > 10, "30s of speech should yield more than 10 words"
    first = words[0]
    assert set(first) >= {"word", "start", "end"}
    assert 0 <= first["start"] < first["end"] <= 31
    starts = [w["start"] for w in words]
    assert starts == sorted(starts), "word timestamps must be monotonic"
