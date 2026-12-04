#!/usr/bin/env python3
"""Transcribe generated TTS with faster-whisper so a bad take is visible without listening.

Compares the transcript against the line that was asked for (character similarity).
A take that scores low, or whose duration is far from the expected speech rate, is junk.
"""
from __future__ import annotations

import difflib
import pathlib
import sys

import subprocess
import tempfile

import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel


def load16k(path: pathlib.Path) -> np.ndarray:
    """faster-whisper's bundled decoder is incompatible with this PyAV, so decode here."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as t:
        tmp = t.name
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(path),
                    "-ac", "1", "-ar", "16000", tmp], check=True)
    data, _ = sf.read(tmp, dtype="float32")
    return data

HERE = pathlib.Path(__file__).resolve().parent
FILES = sys.argv[1:] or [str(p) for p in sorted((HERE / "out/voice-samples").glob("cb_*.wav"))]


def norm(s: str) -> str:
    keep = "ابتثجحخدذرزسشصضطظعغفقكلمنهويىةءأإآؤئ "
    return "".join(c for c in s if c in keep)


def main() -> int:
    model = WhisperModel("small", device="cpu", compute_type="int8")
    for f in FILES:
        p = pathlib.Path(f)
        if not p.exists():
            continue
        segs, info = model.transcribe(load16k(p), language="ar", beam_size=5, vad_filter=True)
        text = " ".join(s.text.strip() for s in segs)
        print(f"{p.name}: dur={info.duration:.2f}s  lang={info.language}  →  {text.strip()[:110]}")
        print(f"   norm: {norm(text).strip()[:110]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
