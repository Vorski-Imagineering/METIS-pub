"""WhisperX transcription plus wav2vec2 forced alignment for word-level timing.

Whisper's own segment timestamps drift; alignment is what makes speaker
assignment possible, because a word must land inside the right speaker's turn.
"""
import json

from .preflight import OUTPUT_ROOT

WORK_DIR = OUTPUT_ROOT / "work"
MODEL_NAME = "large-v3-turbo"
DEVICE = "cpu"
COMPUTE_TYPE = "int8"
THREADS = 10
BATCH_SIZE = 16
LANGUAGE = "en"

_model = None
_align = None


def _load_model():
    """Load once per process — model load costs ~28 s."""
    global _model
    if _model is None:
        import whisperx
        _model = whisperx.load_model(MODEL_NAME, device=DEVICE, compute_type=COMPUTE_TYPE,
                                     threads=THREADS, language=LANGUAGE)
    return _model


def _load_aligner():
    global _align
    if _align is None:
        import whisperx
        _align = whisperx.load_align_model(language_code=LANGUAGE, device=DEVICE)
    return _align


def transcribe(audio_path):
    """Transcribe and align. Returns {"language", "words": [{word,start,end,score}]}."""
    import whisperx

    audio = whisperx.load_audio(str(audio_path))
    result = _load_model().transcribe(audio, batch_size=BATCH_SIZE)
    align_model, metadata = _load_aligner()
    aligned = whisperx.align(result["segments"], align_model, metadata, audio, DEVICE,
                            return_char_alignments=False)
    words = []
    for seg in aligned["segments"]:
        for w in seg.get("words", []):
            # Alignment can fail on a token (music, cross-talk); such words carry no timing.
            if w.get("start") is None or w.get("end") is None:
                continue
            words.append({"word": w["word"], "start": float(w["start"]),
                          "end": float(w["end"]), "score": float(w.get("score", 0.0))})
    return {"language": result.get("language", LANGUAGE), "words": words}


def transcribe_to_file(video_id, audio_path):
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    out = WORK_DIR / f"{video_id}.asr.json"
    if out.exists():
        return out
    payload = transcribe(audio_path)
    out.write_text(json.dumps(payload, ensure_ascii=False))
    return out
