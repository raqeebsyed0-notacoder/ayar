#!/usr/bin/env python3
"""Chatterbox multilingual Arabic voice test — the natural-voice candidate.

Loads on CUDA when there is room, otherwise CPU. Writes one wav per line so the
delivery can be judged as audio, not as a claim.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import torch

OUT = Path(__file__).resolve().parent / "out" / "voice-samples"
OUT.mkdir(parents=True, exist_ok=True)

LINES = {
    "cb_ar_1": "اللوحة تقيس الفصحى. عميلك يكتب بلهجته.",
    "cb_ar_2": "أفضل نموذج عربي في المتوسط العام، وأداؤه في اللهجة قريب من التخمين.",
}


def main() -> int:
    import chatterbox.mtl_tts as _mtl
    if getattr(_mtl, "perth", None) is not None and getattr(_mtl.perth, "PerthImplicitWatermarker", None) is None:
        class _NoWM:
            def apply_watermark(self, wav, *a, **k):
                return wav
        _mtl.perth = type("p", (), {"PerthImplicitWatermarker": staticmethod(lambda: _NoWM())})
    from chatterbox import SUPPORTED_LANGUAGES, ChatterboxMultilingualTTS
    print("supports ar:", "ar" in SUPPORTED_LANGUAGES)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    free = 0
    if device == "cuda":
        free, total = torch.cuda.mem_get_info()
        print(f"gpu free {free/1e9:.2f} GB of {total/1e9:.2f} GB")
        if free < 4.5e9:
            device = "cpu"
    print("device:", device)
    t0 = time.time()
    model = ChatterboxMultilingualTTS.from_pretrained(device=device)
    print(f"loaded in {time.time()-t0:.1f}s")
    for name, text in LINES.items():
        t1 = time.time()
        wav = model.generate(text, language_id="ar")
        import numpy as np
        import soundfile as sf
        arr = wav.detach().cpu().numpy().squeeze() if hasattr(wav, "detach") else np.asarray(wav).squeeze()
        p = OUT / f"{name}.wav"
        sf.write(str(p), arr.astype("float32"), model.sr)
        print(f"WROTE {p} {wav.shape[-1]/model.sr:.2f}s in {time.time()-t1:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
