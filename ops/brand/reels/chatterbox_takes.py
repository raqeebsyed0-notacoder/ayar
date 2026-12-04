#!/usr/bin/env python3
"""Chatterbox Arabic takes: default voice, plus female and male timbre prompts."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import soundfile as sf

OUT = pathlib.Path(__file__).resolve().parent / "out" / "voice-samples"
OUT.mkdir(parents=True, exist_ok=True)

LINE = "اللوحة تقيس الفصحى. عميلك يكتب بلهجته."

TAKES = [
    ("cb_default", None, 0.5, 0.5),
    ("cb_female", str(OUT / "ar-SA-ZariyahNeural.mp3"), 0.6, 0.4),
    ("cb_male", str(pathlib.Path(__file__).resolve().parent / "vo" / "s1.mp3"), 0.5, 0.5),
]


def main() -> int:
    import chatterbox.mtl_tts as _mtl
    if getattr(_mtl, "perth", None) is not None and getattr(_mtl.perth, "PerthImplicitWatermarker", None) is None:
        class _NoWM:
            def apply_watermark(self, wav, *a, **k):
                return wav
        _mtl.perth = type("p", (), {"PerthImplicitWatermarker": staticmethod(lambda: _NoWM())})
    from chatterbox import ChatterboxMultilingualTTS

    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    for name, prompt, exag, cfg in TAKES:
        if prompt and not pathlib.Path(prompt).exists():
            print(f"SKIP {name}: no prompt {prompt}")
            continue
        kw = {"language_id": "ar", "exaggeration": exag, "cfg_weight": cfg}
        if prompt:
            kw["audio_prompt_path"] = prompt
        wav = model.generate(LINE, **kw)
        arr = wav.detach().cpu().numpy().squeeze() if hasattr(wav, "detach") else np.asarray(wav).squeeze()
        p = OUT / f"{name}.wav"
        sf.write(str(p), arr.astype("float32"), model.sr)
        print(f"WROTE {p} {len(arr)/model.sr:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
