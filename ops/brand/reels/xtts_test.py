#!/usr/bin/env python3
"""XTTS-v2 Arabic takes — female and male timbre from a reference clip.

XTTS clones timbre and prosody from a short reference. We synthesise fresh speech here
(not cloning a recording), then ASR-check it before it can go into a reel.
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "out" / "voice-samples"
REF = HERE / "out" / "refs"
REF.mkdir(parents=True, exist_ok=True)

LINE = "اللوحة تقيس الفصحى. عميلك يكتب بلهجته. أفضل نموذج عربي في المتوسط العام، وأداؤه في اللهجة قريب من التخمين."

REFS = {
    "female": OUT / "ar-SA-ZariyahNeural.mp3",
    "male": HERE / "vo" / "s1.mp3",
}


def to_wav(src: pathlib.Path) -> pathlib.Path:
    dst = REF / (src.stem + ".wav")
    if not dst.exists():
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
                        "-ac", "1", "-ar", "24000", str(dst)], check=True)
    return dst


def main() -> int:
    import torch
    from TTS.api import TTS

    device = "cuda" if torch.cuda.is_available() and torch.cuda.mem_get_info()[0] > 5e9 else "cpu"
    print("device:", device)
    tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
    for name, src in REFS.items():
        if not src.exists():
            print("SKIP", name, "no reference")
            continue
        ref = to_wav(src)
        p = OUT / f"xtts_{name}.wav"
        tts.tts_to_file(text=LINE, speaker_wav=str(ref), language="ar", file_path=str(p))
        print("WROTE", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
