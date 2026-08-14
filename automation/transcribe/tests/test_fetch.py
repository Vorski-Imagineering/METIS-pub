import random
import statistics
from pathlib import Path

from automation.transcribe.fetch import (
    human_delay, verify_duration, is_burst_boundary, DEFAULT_MEAN_S, BURST_SIZE,
)


def test_default_pacing_is_slow_enough_for_bulk():
    """8s mean triggered YouTube 403s after ~15 videos on 2026-08-14. Keep it well above that."""
    assert DEFAULT_MEAN_S >= 40


def test_is_burst_boundary_fires_every_burst_size():
    assert not is_burst_boundary(1)
    assert is_burst_boundary(BURST_SIZE)
    assert is_burst_boundary(BURST_SIZE * 2)
    assert not is_burst_boundary(BURST_SIZE + 1)
    assert not is_burst_boundary(0), "no break before any work is done"


def test_human_delay_respects_minimum_and_is_exponential(monkeypatch):
    slept = []
    monkeypatch.setattr("automation.transcribe.fetch.time.sleep", slept.append)
    random.seed(1234)
    delays = [human_delay(mean_seconds=8.0, minimum=2.0) for _ in range(400)]
    assert min(delays) >= 2.0, "minimum floor violated"
    assert 6.0 < statistics.mean(delays) < 14.0, "mean far from target"
    assert len({round(d, 3) for d in delays}) > 300, "delays not random enough"
    assert slept == delays


def test_verify_duration_accepts_within_tolerance(monkeypatch):
    monkeypatch.setattr("automation.transcribe.fetch._ffprobe_duration", lambda p: 4368.4)
    ok, detail = verify_duration(Path("x.mp3"), 4368, tolerance_s=30)
    assert ok and "4368" in detail


def test_verify_duration_rejects_truncated_file(monkeypatch):
    monkeypatch.setattr("automation.transcribe.fetch._ffprobe_duration", lambda p: 1200.0)
    ok, detail = verify_duration(Path("x.mp3"), 4368, tolerance_s=30)
    assert not ok and "mismatch" in detail
