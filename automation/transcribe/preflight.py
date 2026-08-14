"""Environment checks. Run before any long job so failures surface in seconds, not hours."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = REPO_ROOT / "output" / "transcribe"


def _python_ok():
    v = sys.version_info
    ok = (v.major, v.minor) == (3, 12)
    return ok, f"{v.major}.{v.minor}.{v.micro} (need 3.12; 3.14 breaks torch/CTranslate2)"


def _binary_ok(name):
    path = shutil.which(name)
    if not path:
        return False, f"{name} not on PATH"
    try:
        out = subprocess.run(
            [name, "-version" if name == "ffmpeg" else "--version"],
            capture_output=True, text=True, timeout=30)
        first = (out.stdout or out.stderr).splitlines()[0]
    except Exception as exc:  # noqa: BLE001 - report, never raise, during preflight
        return False, f"{name} failed to run: {exc}"
    return True, first


def _hf_token_ok():
    load_dotenv(REPO_ROOT / ".env")
    token = os.environ.get("HF_TOKEN", "")
    if not token:
        return False, "HF_TOKEN missing from .env (needed for gated pyannote models)"
    return True, f"present ({len(token)} chars)"


def _whisperx_ok():
    try:
        import whisperx  # noqa: F401
        import torch
    except Exception as exc:  # noqa: BLE001
        return False, f"import failed: {exc}"
    return True, f"whisperx importable, torch {torch.__version__}"


def check_environment():
    """Return [(check_name, ok, detail)] for every precondition of the pipeline."""
    return [
        ("python", *_python_ok()),
        ("ffmpeg", *_binary_ok("ffmpeg")),
        ("yt-dlp", *_binary_ok("yt-dlp")),
        ("hf_token", *_hf_token_ok()),
        ("whisperx", *_whisperx_ok()),
    ]


def main():
    ok_all = True
    for name, ok, detail in check_environment():
        print(f"[{'OK ' if ok else 'FAIL'}] {name:<10} {detail}")
        ok_all &= ok
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    print(f"\noutput root: {OUTPUT_ROOT}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
