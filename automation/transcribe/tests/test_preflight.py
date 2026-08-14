from automation.transcribe.preflight import check_environment, OUTPUT_ROOT


def test_output_root_is_under_output_dir():
    assert OUTPUT_ROOT.as_posix().endswith("output/transcribe")


def test_check_environment_returns_named_checks():
    results = check_environment()
    names = {name for name, _ok, _detail in results}
    assert {"python", "ffmpeg", "yt-dlp", "hf_token", "whisperx"} <= names
    for name, ok, detail in results:
        assert isinstance(ok, bool)
        assert isinstance(detail, str) and detail
